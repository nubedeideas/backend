"""
Servicio para controlar límites de notificaciones.

Valida si un usuario puede enviar notificaciones y registra el uso.
"""

from django.db import transaction
from django.utils import timezone
import logging

from apps.subscriptions.models import Subscription, NotificationUsageLog

logger = logging.getLogger(__name__)


class NotificationLimiterService:
    """
    Servicio para controlar límites de notificaciones.

    Proporciona métodos para verificar si un usuario puede enviar
    notificaciones y registrar el uso.
    """

    def check_can_send(self, user, recipients_count=1):
        """
        Verifica si el usuario puede enviar notificaciones.

        Args:
            user: Usuario que desea enviar
            recipients_count: Número de destinatarios

        Returns:
            dict: {
                'allowed': bool,
                'reason': str,
                'remaining': int (-1 para ilimitado),
                'limit': int,
                'used': int
            }
        """
        try:
            subscription = user.subscription
        except (Subscription.DoesNotExist, AttributeError):
            return {
                'allowed': False,
                'reason': 'Usuario sin suscripción',
                'remaining': 0,
                'limit': 0,
                'used': 0
            }

        # Verificar si está eliminada
        if subscription.is_deleted:
            return {
                'allowed': False,
                'reason': 'Suscripción no encontrada',
                'remaining': 0,
                'limit': 0,
                'used': 0
            }

        # Verificar estado de la suscripción
        if not subscription.is_active():
            return {
                'allowed': False,
                'reason': 'Suscripción no activa o expirada',
                'remaining': 0,
                'limit': subscription.plan.monthly_notification_limit,
                'used': subscription.notifications_used
            }

        # Verificar límite
        can_send, reason = subscription.can_send_notification()

        if not can_send:
            return {
                'allowed': False,
                'reason': reason,
                'remaining': 0,
                'limit': subscription.plan.monthly_notification_limit,
                'used': subscription.notifications_used
            }

        # Verificar si tiene suficientes notificaciones
        remaining = subscription.get_remaining_notifications()

        if remaining != float('inf') and recipients_count > remaining:
            return {
                'allowed': False,
                'reason': f'Solo quedan {int(remaining)} notificaciones, necesitas {recipients_count}',
                'remaining': int(remaining),
                'limit': subscription.plan.monthly_notification_limit,
                'used': subscription.notifications_used
            }

        return {
            'allowed': True,
            'reason': 'OK',
            'remaining': -1 if remaining == float('inf') else int(remaining),
            'limit': subscription.plan.monthly_notification_limit,
            'used': subscription.notifications_used
        }

    @transaction.atomic
    def record_usage(self, user, notification, recipients_count=1):
        """
        Registra el uso de notificaciones.

        Incrementa el contador y crea registro de auditoría.

        Args:
            user: Usuario que envió
            notification: Notificación enviada
            recipients_count: Número de destinatarios

        Returns:
            NotificationUsageLog: Registro de uso creado
        """
        try:
            subscription = user.subscription
        except (Subscription.DoesNotExist, AttributeError):
            logger.warning(
                f"Cannot record usage: user {user.email} has no subscription"
            )
            return None

        # Guardar estado antes
        used_before = subscription.notifications_used

        # Incrementar contador
        subscription.increment_notification_count(recipients_count)

        # Obtener tour y canal de la notificación
        tour = notification.tour if notification else None
        channel = notification.channel if notification else ''

        # Crear registro de auditoría
        usage_log = NotificationUsageLog.objects.create(
            subscription=subscription,
            notification=notification,
            tour=tour,
            recipients_count=recipients_count,
            plan_code=subscription.plan.code,
            notifications_used_before=used_before,
            notifications_used_after=subscription.notifications_used,
            monthly_limit=subscription.plan.monthly_notification_limit,
            period_start=subscription.current_period_start,
            period_end=subscription.current_period_end,
            channel=channel
        )

        logger.info(
            f"Notification usage recorded for user {user.email}",
            extra={
                'user_id': user.id,
                'tour_id': tour.id if tour else None,
                'recipients_count': recipients_count,
                'used_after': subscription.notifications_used,
                'limit': subscription.plan.monthly_notification_limit
            }
        )

        # Verificar si está cerca del límite para alertar
        self._check_limit_warning(subscription)

        return usage_log

    def _check_limit_warning(self, subscription):
        """
        Verifica si el usuario está cerca del límite y envía alertas.

        Thresholds: 80%, 90%, 100%
        """
        if subscription.plan.has_unlimited_notifications():
            return

        limit = subscription.plan.monthly_notification_limit
        used = subscription.notifications_used

        if limit == 0:
            return

        percentage = (used / limit) * 100

        # Obtener última alerta enviada
        last_warning = subscription.metadata.get('last_limit_warning_percentage', 0)

        # Enviar alertas según porcentaje
        if percentage >= 100 and last_warning < 100:
            self._send_limit_alert(subscription, 100)
            subscription.metadata['last_limit_warning_percentage'] = 100
            subscription.save(update_fields=['metadata'])
        elif percentage >= 90 and last_warning < 90:
            self._send_limit_alert(subscription, 90)
            subscription.metadata['last_limit_warning_percentage'] = 90
            subscription.save(update_fields=['metadata'])
        elif percentage >= 80 and last_warning < 80:
            self._send_limit_alert(subscription, 80)
            subscription.metadata['last_limit_warning_percentage'] = 80
            subscription.save(update_fields=['metadata'])

    def _send_limit_alert(self, subscription, percentage):
        """
        Envía alerta de límite al usuario.

        Args:
            subscription: Suscripción del usuario
            percentage: Porcentaje alcanzado
        """
        from apps.notifications.models import Notification, NotificationRecipient

        logger.warning(
            f"Notification limit alert: {percentage}% for user {subscription.user.email}",
            extra={
                'user_id': subscription.user.id,
                'percentage': percentage,
                'used': subscription.notifications_used,
                'limit': subscription.plan.monthly_notification_limit
            }
        )

        # Crear notificación in-app
        if percentage >= 100:
            title = 'Has alcanzado el límite de notificaciones'
            message = (
                f'Has usado todas las {subscription.plan.monthly_notification_limit} '
                f'notificaciones de tu plan {subscription.plan.name}. '
                f'Actualiza tu plan para continuar enviando notificaciones.'
            )
        else:
            title = f'Has usado el {percentage}% de tus notificaciones'
            message = (
                f'Has usado {subscription.notifications_used} de '
                f'{subscription.plan.monthly_notification_limit} notificaciones este mes. '
                f'Considera actualizar tu plan para tener más capacidad.'
            )

        try:
            notification = Notification.objects.create(
                title=title,
                message=message,
                notification_type='alert',
                channel='in_app',
                priority='high' if percentage >= 100 else 'normal',
                status='sent',
                sent_at=timezone.now()
            )

            NotificationRecipient.objects.create(
                notification=notification,
                user=subscription.user,
                status='sent',
                sent_at=timezone.now()
            )
        except Exception as e:
            logger.error(
                f"Failed to create limit alert notification: {str(e)}",
                extra={'user_id': subscription.user.id}
            )

    def get_usage_summary(self, user):
        """
        Obtiene un resumen del uso de notificaciones del usuario.

        Args:
            user: Usuario

        Returns:
            dict: Resumen del uso
        """
        try:
            subscription = user.subscription
        except (Subscription.DoesNotExist, AttributeError):
            return None

        remaining = subscription.get_remaining_notifications()

        return {
            'plan_code': subscription.plan.code,
            'plan_name': subscription.plan.name,
            'notifications_used': subscription.notifications_used,
            'monthly_limit': subscription.plan.monthly_notification_limit,
            'remaining': -1 if remaining == float('inf') else int(remaining),
            'usage_percentage': subscription.get_usage_percentage(),
            'period_start': subscription.current_period_start,
            'period_end': subscription.current_period_end,
            'is_unlimited': subscription.plan.has_unlimited_notifications(),
            'is_active': subscription.is_active()
        }
