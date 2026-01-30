"""
Views para el módulo de Suscripciones de Giras.

Proporciona endpoints para gestión de planes, suscripciones, pagos
y webhook de pagos externos.
"""

from django.db.models import Sum, Count
from django.utils import timezone
from django.conf import settings
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.views import APIView

from apps.core.views import BaseViewSet, ReadOnlyBaseViewSet
from apps.core.permissions import IsSuperUser
from .models import Plan, Subscription, Payment, NotificationUsageLog
from .serializers import (
    PlanSerializer,
    PlanListSerializer,
    SubscriptionSerializer,
    SubscriptionUsageSerializer,
    PaymentSerializer,
    PaymentListSerializer,
    NotificationUsageLogSerializer,
    AdminSubscriptionSerializer,
    AdminUserSubscriptionStatsSerializer,
    AdminPaymentSerializer,
    ChangePlanSerializer,
    CancelSubscriptionSerializer,
    AdminChangePlanSerializer,
)
from .services.subscription_service import SubscriptionService
from .services.notification_limiter import NotificationLimiterService
from .services.payment_webhook import PaymentWebhookService


class PlanViewSet(ReadOnlyBaseViewSet):
    """
    ViewSet para consultar planes disponibles.

    Endpoints:
        - GET /api/subscriptions/plans/ - Listar planes activos
        - GET /api/subscriptions/plans/{uuid}/ - Detalle de plan
    """

    queryset = Plan.objects.filter(is_active=True, is_deleted=False)
    permission_classes = [AllowAny]
    lookup_field = 'uuid'

    def get_serializer_class(self):
        if self.action == 'list':
            return PlanListSerializer
        return PlanSerializer


class SubscriptionViewSet(viewsets.GenericViewSet):
    """
    ViewSet para gestión de suscripción del usuario.

    Endpoints:
        - GET /api/subscriptions/me/ - Mi suscripción actual
        - GET /api/subscriptions/me/usage/ - Mi uso de notificaciones
        - GET /api/subscriptions/me/history/ - Historial de uso
        - POST /api/subscriptions/me/change-plan/ - Cambiar plan
        - POST /api/subscriptions/me/cancel/ - Cancelar suscripción
    """

    permission_classes = [IsAuthenticated]
    serializer_class = SubscriptionSerializer

    def get_subscription(self):
        """Obtiene la suscripción del usuario actual."""
        service = SubscriptionService()
        return service.get_or_create_default_subscription(self.request.user)

    @action(detail=False, methods=['get'], url_path='me')
    def my_subscription(self, request):
        """
        Obtiene la suscripción del usuario autenticado.
        """
        subscription = self.get_subscription()
        serializer = SubscriptionSerializer(subscription)
        return Response(serializer.data)

    @action(detail=False, methods=['get'], url_path='me/usage')
    def my_usage(self, request):
        """
        Obtiene información detallada del uso de notificaciones.
        """
        subscription = self.get_subscription()
        limiter = NotificationLimiterService()
        usage_data = limiter.get_usage_summary(request.user)

        if usage_data:
            serializer = SubscriptionUsageSerializer(usage_data)
            return Response(serializer.data)

        return Response(
            {'error': 'No se pudo obtener información de uso'},
            status=status.HTTP_404_NOT_FOUND
        )

    @action(detail=False, methods=['get'], url_path='me/history')
    def my_usage_history(self, request):
        """
        Obtiene el historial de uso de notificaciones.
        """
        subscription = self.get_subscription()
        logs = NotificationUsageLog.objects.filter(
            subscription=subscription,
            is_deleted=False
        ).order_by('-created_at')[:50]

        serializer = NotificationUsageLogSerializer(logs, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'], url_path='me/payments')
    def my_payments(self, request):
        """
        Obtiene el historial de pagos del usuario.
        """
        subscription = self.get_subscription()
        payments = Payment.objects.filter(
            subscription=subscription,
            is_deleted=False
        ).order_by('-payment_date')[:20]

        serializer = PaymentListSerializer(payments, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['post'], url_path='me/change-plan')
    def change_plan(self, request):
        """
        Solicita cambio de plan.

        Body:
            {
                "plan_code": "pro"
            }

        Note: El cambio efectivo de planes de pago se realiza cuando
        el sistema de pagos confirma la transacción via webhook.
        """
        serializer = ChangePlanSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        plan_code = serializer.validated_data['plan_code']
        subscription = self.get_subscription()

        try:
            plan = Plan.objects.get(code=plan_code, is_active=True)
        except Plan.DoesNotExist:
            return Response(
                {'error': 'Plan no encontrado'},
                status=status.HTTP_404_NOT_FOUND
            )

        # Si es upgrade a plan de pago, retornar info para redirigir a pago
        if plan.price_monthly > 0 and plan.code != subscription.plan.code:
            return Response({
                'status': 'payment_required',
                'message': 'Se requiere pago para activar este plan',
                'plan': PlanListSerializer(plan).data,
                'current_plan': PlanListSerializer(subscription.plan).data
            })

        # Si es downgrade a free o mismo plan, procesar inmediatamente
        if plan.code == 'free' or plan.code == subscription.plan.code:
            if plan.code == subscription.plan.code:
                return Response({
                    'status': 'no_change',
                    'message': 'Ya tienes este plan activo',
                    'subscription': SubscriptionSerializer(subscription).data
                })

            service = SubscriptionService()
            subscription = service.change_plan(subscription, plan_code)

            return Response({
                'status': 'success',
                'message': 'Plan cambiado exitosamente',
                'subscription': SubscriptionSerializer(subscription).data
            })

        return Response({
            'error': 'Operación no permitida'
        }, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['post'], url_path='me/cancel')
    def cancel_subscription(self, request):
        """
        Cancela la suscripción actual.

        Body:
            {
                "reason": "Razón de cancelación (opcional)"
            }
        """
        subscription = self.get_subscription()

        if subscription.plan.code == 'free':
            return Response(
                {'error': 'No puedes cancelar el plan gratuito'},
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = CancelSubscriptionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        reason = serializer.validated_data.get('reason', '')

        service = SubscriptionService()
        subscription = service.cancel_subscription(subscription, reason)

        return Response({
            'message': 'Suscripción cancelada. Permanecerá activa hasta el fin del período actual.',
            'subscription': SubscriptionSerializer(subscription).data
        })

    @action(detail=False, methods=['get'], url_path='me/check-limit')
    def check_limit(self, request):
        """
        Verifica si el usuario puede enviar notificaciones.

        Query params:
            - count: Número de destinatarios (default: 1)
        """
        recipients_count = int(request.query_params.get('count', 1))
        limiter = NotificationLimiterService()
        result = limiter.check_can_send(request.user, recipients_count)
        return Response(result)


class PaymentWebhookView(APIView):
    """
    Endpoint para recibir webhooks de pagos externos.

    Endpoint:
        POST /api/subscriptions/webhooks/payment/

    Headers:
        - X-Webhook-Signature: Firma HMAC del payload

    Body (ejemplo):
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
    """

    permission_classes = [AllowAny]  # Se valida con firma

    def post(self, request):
        # Verificar firma
        signature = request.headers.get('X-Webhook-Signature', '')

        webhook_service = PaymentWebhookService()

        # Verificar autenticidad (en producción)
        debug_mode = getattr(settings, 'DEBUG', False)
        if not debug_mode:
            if not webhook_service.verify_signature(request.body, signature):
                return Response(
                    {'error': 'Firma inválida'},
                    status=status.HTTP_401_UNAUTHORIZED
                )

        # Procesar webhook
        result = webhook_service.process_payment_webhook(request.data)

        if result['success']:
            return Response({
                'status': 'success',
                'message': result['message'],
                'payment_id': str(result['payment'].uuid) if result['payment'] else None
            })
        else:
            return Response({
                'status': 'error',
                'message': result['message']
            }, status=status.HTTP_400_BAD_REQUEST)


class RefundWebhookView(APIView):
    """
    Endpoint para recibir webhooks de reembolsos.

    Endpoint:
        POST /api/subscriptions/webhooks/refund/
    """

    permission_classes = [AllowAny]

    def post(self, request):
        signature = request.headers.get('X-Webhook-Signature', '')

        webhook_service = PaymentWebhookService()

        debug_mode = getattr(settings, 'DEBUG', False)
        if not debug_mode:
            if not webhook_service.verify_signature(request.body, signature):
                return Response(
                    {'error': 'Firma inválida'},
                    status=status.HTTP_401_UNAUTHORIZED
                )

        result = webhook_service.process_refund_webhook(request.data)

        if result['success']:
            return Response({
                'status': 'success',
                'message': result['message']
            })
        else:
            return Response({
                'status': 'error',
                'message': result['message']
            }, status=status.HTTP_400_BAD_REQUEST)


# ===================== VISTAS DE ADMINISTRACIÓN =====================


class AdminSubscriptionViewSet(BaseViewSet):
    """
    ViewSet administrativo para gestionar suscripciones.

    Solo accesible por superusuarios.

    Endpoints:
        - GET /api/admin/subscriptions/ - Listar todas las suscripciones
        - GET /api/admin/subscriptions/{uuid}/ - Detalle de suscripción
        - GET /api/admin/subscriptions/stats/ - Estadísticas generales
        - POST /api/admin/subscriptions/{uuid}/change-plan/ - Cambiar plan (admin)
        - POST /api/admin/subscriptions/{uuid}/renew/ - Renovar suscripción
        - POST /api/admin/subscriptions/{uuid}/reset-usage/ - Reiniciar contador
    """

    queryset = Subscription.objects.select_related('user', 'plan').filter(is_deleted=False)
    serializer_class = AdminSubscriptionSerializer
    permission_classes = [IsAuthenticated, IsSuperUser]
    lookup_field = 'uuid'
    filterset_fields = ['status', 'plan__code', 'billing_period']
    search_fields = ['user__email', 'user__first_name', 'user__last_name']

    @action(detail=False, methods=['get'])
    def stats(self, request):
        """
        Obtiene estadísticas generales de suscripciones.
        """
        from django.contrib.auth import get_user_model
        User = get_user_model()

        total_users = User.objects.filter(is_active=True).count()

        # Suscripciones activas
        active_subscriptions = Subscription.objects.filter(
            status='active',
            current_period_end__gt=timezone.now(),
            is_deleted=False
        ).count()

        # Por plan
        subscriptions_by_plan = {}
        for plan in Plan.objects.filter(is_active=True):
            count = Subscription.objects.filter(
                plan=plan,
                status='active',
                is_deleted=False
            ).count()
            subscriptions_by_plan[plan.code] = count

        # Por estado
        subscriptions_by_status = {}
        for status_choice in Subscription.STATUS_CHOICES:
            count = Subscription.objects.filter(
                status=status_choice[0],
                is_deleted=False
            ).count()
            subscriptions_by_status[status_choice[1]] = count

        # Total notificaciones enviadas este mes
        current_month_start = timezone.now().replace(
            day=1, hour=0, minute=0, second=0, microsecond=0
        )
        total_notifications = NotificationUsageLog.objects.filter(
            created_at__gte=current_month_start,
            is_deleted=False
        ).aggregate(total=Sum('recipients_count'))['total'] or 0

        # Ingresos totales
        total_revenue = Payment.objects.filter(
            status='completed',
            is_deleted=False
        ).aggregate(total=Sum('amount'))['total'] or 0

        data = {
            'total_users': total_users,
            'active_subscriptions': active_subscriptions,
            'subscriptions_by_plan': subscriptions_by_plan,
            'subscriptions_by_status': subscriptions_by_status,
            'total_notifications_sent': total_notifications,
            'total_revenue': total_revenue
        }

        serializer = AdminUserSubscriptionStatsSerializer(data)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], url_path='change-plan')
    def admin_change_plan(self, request, uuid=None):
        """
        Cambia el plan de una suscripción (admin).

        Body:
            {
                "plan_code": "enterprise",
                "reset_usage": true  // Opcional: reiniciar contador
            }
        """
        subscription = self.get_object()

        serializer = AdminChangePlanSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        plan_code = serializer.validated_data['plan_code']
        reset_usage = serializer.validated_data.get('reset_usage', False)

        service = SubscriptionService()

        try:
            subscription = service.change_plan(subscription, plan_code)

            if reset_usage:
                subscription.reset_notification_count()

            return Response({
                'message': 'Plan actualizado exitosamente',
                'subscription': AdminSubscriptionSerializer(subscription).data
            })
        except ValueError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=True, methods=['post'])
    def renew(self, request, uuid=None):
        """
        Renueva manualmente una suscripción (admin).
        """
        subscription = self.get_object()
        service = SubscriptionService()
        subscription = service.renew_subscription(subscription)

        return Response({
            'message': 'Suscripción renovada exitosamente',
            'subscription': AdminSubscriptionSerializer(subscription).data
        })

    @action(detail=True, methods=['post'], url_path='reset-usage')
    def reset_usage(self, request, uuid=None):
        """
        Reinicia el contador de notificaciones (admin).
        """
        subscription = self.get_object()
        subscription.reset_notification_count()

        return Response({
            'message': 'Contador reiniciado exitosamente',
            'subscription': AdminSubscriptionSerializer(subscription).data
        })

    @action(detail=True, methods=['post'])
    def activate(self, request, uuid=None):
        """
        Activa una suscripción (admin).
        """
        subscription = self.get_object()
        subscription.status = 'active'
        subscription.save(update_fields=['status', 'updated_at'])

        return Response({
            'message': 'Suscripción activada exitosamente',
            'subscription': AdminSubscriptionSerializer(subscription).data
        })

    @action(detail=True, methods=['post'])
    def expire(self, request, uuid=None):
        """
        Marca una suscripción como expirada (admin).
        """
        subscription = self.get_object()
        service = SubscriptionService()
        subscription = service.expire_subscription(subscription)

        return Response({
            'message': 'Suscripción marcada como expirada',
            'subscription': AdminSubscriptionSerializer(subscription).data
        })


class AdminPaymentViewSet(ReadOnlyBaseViewSet):
    """
    ViewSet administrativo para ver pagos.

    Endpoints:
        - GET /api/admin/payments/ - Listar pagos
        - GET /api/admin/payments/{uuid}/ - Detalle de pago
    """

    queryset = Payment.objects.select_related('user', 'subscription', 'subscription__plan').filter(is_deleted=False)
    permission_classes = [IsAuthenticated, IsSuperUser]
    lookup_field = 'uuid'
    filterset_fields = ['status', 'currency']
    search_fields = ['user__email', 'authorization_code', 'external_payment_id']

    def get_serializer_class(self):
        if self.action == 'list':
            return PaymentListSerializer
        return AdminPaymentSerializer


class AdminNotificationUsageViewSet(ReadOnlyBaseViewSet):
    """
    ViewSet administrativo para ver logs de uso de notificaciones.

    Endpoints:
        - GET /api/admin/notification-usage/ - Listar logs de uso
    """

    queryset = NotificationUsageLog.objects.select_related(
        'subscription', 'subscription__user', 'notification'
    ).filter(is_deleted=False)
    serializer_class = NotificationUsageLogSerializer
    permission_classes = [IsAuthenticated, IsSuperUser]
    lookup_field = 'uuid'
    filterset_fields = ['plan_code']
    search_fields = ['subscription__user__email']
