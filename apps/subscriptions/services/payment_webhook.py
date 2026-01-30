"""
Servicio para procesar webhooks de pagos externos.

Valida la autenticidad del webhook, procesa el pago y
activa/renueva la suscripción correspondiente.
"""

from django.db import transaction
from django.utils import timezone
from django.conf import settings
import hashlib
import hmac
import logging

from apps.subscriptions.models import Payment, Subscription
from apps.subscriptions.services.subscription_service import SubscriptionService

logger = logging.getLogger(__name__)


class PaymentWebhookService:
    """
    Servicio para procesar webhooks de pagos externos.

    Valida la autenticidad del webhook, procesa el pago y
    activa/renueva la suscripción correspondiente.
    """

    def __init__(self):
        self.subscription_service = SubscriptionService()

    def verify_signature(self, payload, signature, secret=None):
        """
        Verifica la firma del webhook.

        Args:
            payload: Cuerpo del webhook (bytes o string)
            signature: Firma recibida en headers
            secret: Secret para verificar (default: settings.PAYMENT_WEBHOOK_SECRET)

        Returns:
            bool: True si la firma es válida
        """
        secret = secret or getattr(settings, 'PAYMENT_WEBHOOK_SECRET', '')

        if not secret:
            logger.warning("PAYMENT_WEBHOOK_SECRET not configured")
            return False

        if isinstance(payload, str):
            payload = payload.encode('utf-8')

        expected_signature = hmac.new(
            secret.encode('utf-8'),
            payload,
            hashlib.sha256
        ).hexdigest()

        return hmac.compare_digest(signature, expected_signature)

    @transaction.atomic
    def process_payment_webhook(self, payload):
        """
        Procesa un webhook de pago.

        Args:
            payload: Diccionario con datos del pago
                {
                    "payment_id": "ext_123456",
                    "user_email": "user@example.com",
                    "amount": 29.99,
                    "currency": "USD",
                    "payment_date": "2024-01-15T10:30:00Z",
                    "authorization_code": "AUTH123",
                    "plan_code": "pro",
                    "billing_period": "monthly",
                    "subscription_id": "sub_external_123"
                }

        Returns:
            dict: {
                'success': bool,
                'message': str,
                'payment': Payment or None,
                'subscription': Subscription or None
            }
        """
        from django.contrib.auth import get_user_model
        User = get_user_model()

        try:
            # Validar datos requeridos
            required_fields = ['payment_id', 'user_email', 'amount', 'payment_date', 'authorization_code']
            for field in required_fields:
                if field not in payload:
                    raise ValueError(f'Campo requerido faltante: {field}')

            # Verificar que no sea un pago duplicado
            if Payment.objects.filter(external_payment_id=payload['payment_id']).exists():
                logger.warning(f"Duplicate payment webhook: {payload['payment_id']}")
                return {
                    'success': False,
                    'message': 'Pago duplicado',
                    'payment': None,
                    'subscription': None
                }

            # Buscar usuario
            try:
                user = User.objects.get(email=payload['user_email'])
            except User.DoesNotExist:
                raise ValueError(f"Usuario no encontrado: {payload['user_email']}")

            # Obtener o crear suscripción
            try:
                subscription = user.subscription
                if subscription.is_deleted:
                    raise Subscription.DoesNotExist()
            except Subscription.DoesNotExist:
                # Crear suscripción nueva
                plan_code = payload.get('plan_code', 'starter')
                billing_period = payload.get('billing_period', 'monthly')
                subscription = self.subscription_service.create_subscription(
                    user=user,
                    plan_code=plan_code,
                    billing_period=billing_period
                )

            # Parsear fecha de pago
            payment_date_str = payload['payment_date']
            if payment_date_str.endswith('Z'):
                payment_date_str = payment_date_str.replace('Z', '+00:00')
            payment_date = timezone.datetime.fromisoformat(payment_date_str)

            # Crear registro de pago
            payment = Payment.objects.create(
                subscription=subscription,
                user=user,
                amount=payload['amount'],
                currency=payload.get('currency', 'USD'),
                status='completed',
                external_payment_id=payload['payment_id'],
                authorization_code=payload['authorization_code'],
                payment_date=payment_date,
                processed_at=timezone.now(),
                webhook_payload=payload
            )

            # Actualizar referencia externa si se proporciona
            if payload.get('subscription_id'):
                subscription.external_subscription_id = payload['subscription_id']
                subscription.save(update_fields=['external_subscription_id'])

            # Cambiar plan si es diferente
            if payload.get('plan_code') and payload['plan_code'] != subscription.plan.code:
                self.subscription_service.change_plan(subscription, payload['plan_code'])
                # Recargar subscription después del cambio
                subscription.refresh_from_db()

            # Actualizar billing_period si se proporciona
            if payload.get('billing_period') and payload['billing_period'] != subscription.billing_period:
                subscription.billing_period = payload['billing_period']
                subscription.save(update_fields=['billing_period'])

            # Renovar suscripción (reinicia contador de notificaciones)
            self.subscription_service.renew_subscription(subscription, payment)

            logger.info(
                f"Payment processed successfully: {payment.external_payment_id}",
                extra={
                    'payment_id': payment.id,
                    'payment_uuid': str(payment.uuid),
                    'user_id': user.id,
                    'amount': str(payment.amount),
                    'plan_code': subscription.plan.code
                }
            )

            return {
                'success': True,
                'message': 'Pago procesado exitosamente',
                'payment': payment,
                'subscription': subscription
            }

        except ValueError as e:
            logger.error(f"Payment webhook validation error: {str(e)}")
            return {
                'success': False,
                'message': str(e),
                'payment': None,
                'subscription': None
            }
        except Exception as e:
            logger.exception(f"Payment webhook processing error: {str(e)}")
            return {
                'success': False,
                'message': 'Error interno procesando el pago',
                'payment': None,
                'subscription': None
            }

    def process_refund_webhook(self, payload):
        """
        Procesa un webhook de reembolso.

        Args:
            payload: Diccionario con datos del reembolso
                {
                    "payment_id": "ext_123456",
                    "refund_reason": "customer_request"
                }

        Returns:
            dict: Resultado del procesamiento
        """
        try:
            payment_id = payload.get('payment_id')
            if not payment_id:
                raise ValueError('Campo requerido faltante: payment_id')

            try:
                payment = Payment.objects.get(external_payment_id=payment_id)
            except Payment.DoesNotExist:
                raise ValueError(f'Pago no encontrado: {payment_id}')

            # Marcar como reembolsado
            payment.status = 'refunded'
            payment.notes = f"Reembolsado: {payload.get('refund_reason', 'No especificado')}"
            payment.save(update_fields=['status', 'notes', 'updated_at'])

            logger.info(
                f"Payment refunded: {payment.external_payment_id}",
                extra={
                    'payment_id': payment.id,
                    'user_id': payment.user.id
                }
            )

            return {
                'success': True,
                'message': 'Reembolso procesado',
                'payment': payment
            }

        except ValueError as e:
            logger.error(f"Refund webhook validation error: {str(e)}")
            return {
                'success': False,
                'message': str(e),
                'payment': None
            }
        except Exception as e:
            logger.exception(f"Refund webhook processing error: {str(e)}")
            return {
                'success': False,
                'message': 'Error interno procesando el reembolso',
                'payment': None
            }
