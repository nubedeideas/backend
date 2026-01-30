"""
Servicio para gestión de suscripciones.

Maneja la lógica de creación, activación, renovación y cancelación
de suscripciones.
"""

from django.db import transaction
from django.utils import timezone
from dateutil.relativedelta import relativedelta
import logging

from apps.subscriptions.models import Plan, Subscription

logger = logging.getLogger(__name__)


class SubscriptionService:
    """
    Servicio para gestión de suscripciones.

    Proporciona métodos para crear, modificar, renovar y cancelar
    suscripciones de usuarios.
    """

    @transaction.atomic
    def create_subscription(self, user, plan_code='free', billing_period='monthly'):
        """
        Crea una nueva suscripción para un usuario.

        Args:
            user: Usuario a suscribir
            plan_code: Código del plan (free, starter, pro, enterprise)
            billing_period: Período de facturación (monthly, yearly)

        Returns:
            Subscription: Suscripción creada

        Raises:
            ValueError: Si el plan no existe o ya tiene suscripción
        """
        # Verificar si ya tiene suscripción
        if hasattr(user, 'subscription'):
            try:
                existing = user.subscription
                if existing and not existing.is_deleted:
                    raise ValueError('El usuario ya tiene una suscripción activa')
            except Subscription.DoesNotExist:
                pass

        # Obtener plan
        try:
            plan = Plan.objects.get(code=plan_code, is_active=True)
        except Plan.DoesNotExist:
            raise ValueError(f'Plan {plan_code} no encontrado o no activo')

        # Calcular fechas del período
        now = timezone.now()
        if billing_period == 'yearly':
            period_end = now + relativedelta(years=1)
        else:
            period_end = now + relativedelta(months=1)

        # Determinar estado inicial
        initial_status = 'active' if plan.code == 'free' else 'active'

        # Crear suscripción
        subscription = Subscription.objects.create(
            user=user,
            plan=plan,
            status=initial_status,
            billing_period=billing_period,
            current_period_start=now,
            current_period_end=period_end,
            notifications_used=0
        )

        logger.info(
            f"Subscription created for user {user.email}",
            extra={
                'user_id': user.id,
                'plan_code': plan_code,
                'subscription_uuid': str(subscription.uuid)
            }
        )

        return subscription

    @transaction.atomic
    def change_plan(self, subscription, new_plan_code):
        """
        Cambia el plan de una suscripción existente.

        Args:
            subscription: Suscripción a modificar
            new_plan_code: Código del nuevo plan

        Returns:
            Subscription: Suscripción actualizada

        Raises:
            ValueError: Si el plan no existe
        """
        try:
            new_plan = Plan.objects.get(code=new_plan_code, is_active=True)
        except Plan.DoesNotExist:
            raise ValueError(f'Plan {new_plan_code} no encontrado')

        old_plan = subscription.plan
        subscription.plan = new_plan
        subscription.save(update_fields=['plan', 'updated_at'])

        logger.info(
            f"Plan changed for user {subscription.user.email}",
            extra={
                'user_id': subscription.user.id,
                'old_plan': old_plan.code,
                'new_plan': new_plan.code
            }
        )

        return subscription

    @transaction.atomic
    def renew_subscription(self, subscription, payment=None):
        """
        Renueva una suscripción al inicio de un nuevo período.

        Reinicia el contador de notificaciones y actualiza las fechas.

        Args:
            subscription: Suscripción a renovar
            payment: Pago asociado (opcional)

        Returns:
            Subscription: Suscripción renovada
        """
        now = timezone.now()

        # Calcular nuevo período
        if subscription.billing_period == 'yearly':
            new_period_end = now + relativedelta(years=1)
        else:
            new_period_end = now + relativedelta(months=1)

        # Actualizar suscripción
        subscription.current_period_start = now
        subscription.current_period_end = new_period_end
        subscription.notifications_used = 0  # Reiniciar contador
        subscription.status = 'active'

        # Limpiar alerta de límite si existe
        if 'last_limit_warning_percentage' in subscription.metadata:
            subscription.metadata['last_limit_warning_percentage'] = 0

        subscription.save(update_fields=[
            'current_period_start',
            'current_period_end',
            'notifications_used',
            'status',
            'metadata',
            'updated_at'
        ])

        logger.info(
            f"Subscription renewed for user {subscription.user.email}",
            extra={
                'user_id': subscription.user.id,
                'new_period_end': new_period_end.isoformat(),
                'payment_id': payment.id if payment else None
            }
        )

        return subscription

    @transaction.atomic
    def cancel_subscription(self, subscription, reason=''):
        """
        Cancela una suscripción.

        La suscripción permanece activa hasta el fin del período actual.

        Args:
            subscription: Suscripción a cancelar
            reason: Razón de la cancelación

        Returns:
            Subscription: Suscripción cancelada
        """
        subscription.status = 'cancelled'
        subscription.cancelled_at = timezone.now()
        subscription.metadata['cancellation_reason'] = reason
        subscription.save(update_fields=['status', 'cancelled_at', 'metadata', 'updated_at'])

        logger.info(
            f"Subscription cancelled for user {subscription.user.email}",
            extra={
                'user_id': subscription.user.id,
                'reason': reason
            }
        )

        return subscription

    @transaction.atomic
    def expire_subscription(self, subscription):
        """
        Marca una suscripción como expirada.

        Args:
            subscription: Suscripción a expirar

        Returns:
            Subscription: Suscripción expirada
        """
        subscription.status = 'expired'
        subscription.save(update_fields=['status', 'updated_at'])

        logger.info(
            f"Subscription expired for user {subscription.user.email}",
            extra={
                'user_id': subscription.user.id
            }
        )

        return subscription

    def get_or_create_default_subscription(self, user):
        """
        Obtiene la suscripción del usuario o crea una gratuita.

        Args:
            user: Usuario

        Returns:
            Subscription: Suscripción del usuario
        """
        try:
            subscription = user.subscription
            if subscription.is_deleted:
                raise Subscription.DoesNotExist()
            return subscription
        except Subscription.DoesNotExist:
            return self.create_subscription(user, plan_code='free')

    def get_subscription_stats(self, subscription):
        """
        Obtiene estadísticas de la suscripción.

        Args:
            subscription: Suscripción

        Returns:
            dict: Estadísticas de la suscripción
        """
        from django.db.models import Sum
        from apps.subscriptions.models import Payment

        # Total pagado
        total_paid = Payment.objects.filter(
            subscription=subscription,
            status='completed'
        ).aggregate(total=Sum('amount'))['total'] or 0

        # Pagos completados
        payments_count = Payment.objects.filter(
            subscription=subscription,
            status='completed'
        ).count()

        remaining = subscription.get_remaining_notifications()

        return {
            'plan_code': subscription.plan.code,
            'plan_name': subscription.plan.name,
            'status': subscription.status,
            'is_active': subscription.is_active(),
            'notifications_used': subscription.notifications_used,
            'monthly_limit': subscription.plan.monthly_notification_limit,
            'remaining': -1 if remaining == float('inf') else int(remaining),
            'usage_percentage': subscription.get_usage_percentage(),
            'is_unlimited': subscription.plan.has_unlimited_notifications(),
            'current_period_start': subscription.current_period_start,
            'current_period_end': subscription.current_period_end,
            'billing_period': subscription.billing_period,
            'total_paid': float(total_paid),
            'payments_count': payments_count,
        }
