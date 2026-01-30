"""
Tareas Celery para el módulo de Suscripciones.

Incluye tareas programadas para mantenimiento de suscripciones,
reinicio de contadores y alertas de límites.
"""

from celery import shared_task
from django.utils import timezone
from django.db.models import F, Sum
import logging

logger = logging.getLogger(__name__)


@shared_task
def check_expired_subscriptions():
    """
    Tarea programada para verificar suscripciones expiradas.

    Ejecutar diariamente.
    Marca como expiradas las suscripciones cuyo período ha terminado.

    Returns:
        str: Mensaje con el número de suscripciones procesadas
    """
    from apps.subscriptions.models import Subscription

    now = timezone.now()

    # Buscar suscripciones activas cuyo período ya terminó
    expired_count = Subscription.objects.filter(
        status='active',
        current_period_end__lt=now,
        is_deleted=False
    ).update(status='expired')

    logger.info(f"Marked {expired_count} subscriptions as expired")

    return f"Processed {expired_count} expired subscriptions"


@shared_task
def reset_monthly_counters():
    """
    Tarea de respaldo para reiniciar contadores.

    Nota: El reinicio principal ocurre cuando se procesa el pago via webhook.
    Esta tarea es de respaldo para planes gratuitos o casos especiales.

    Ejecutar diariamente.

    Returns:
        str: Mensaje con el número de contadores reiniciados
    """
    from apps.subscriptions.models import Subscription

    now = timezone.now()

    # Buscar suscripciones cuyo período inicio es hoy (con tolerancia de 1 día)
    # y que aún no han sido reiniciadas
    subscriptions = Subscription.objects.filter(
        status='active',
        current_period_start__date=now.date(),
        notifications_used__gt=0,
        is_deleted=False
    )

    count = 0
    for sub in subscriptions:
        sub.notifications_used = 0
        sub.save(update_fields=['notifications_used', 'updated_at'])
        count += 1

    logger.info(f"Reset counters for {count} subscriptions")

    return f"Reset {count} subscription counters"


@shared_task
def send_limit_warning_notifications():
    """
    Tarea para enviar alertas de límite a usuarios.

    Ejecutar cada hora.
    Envía notificaciones a usuarios que han alcanzado 80%, 90% del límite.

    Returns:
        str: Mensaje con el número de alertas enviadas
    """
    from apps.subscriptions.models import Subscription
    from apps.subscriptions.services.notification_limiter import NotificationLimiterService

    limiter = NotificationLimiterService()

    # Buscar usuarios cerca del límite (80-99%)
    subscriptions = Subscription.objects.filter(
        status='active',
        plan__monthly_notification_limit__gt=0,
        is_deleted=False
    ).select_related('user', 'plan')

    warnings_sent = 0

    for sub in subscriptions:
        limit = sub.plan.monthly_notification_limit
        used = sub.notifications_used

        if limit == 0:
            continue

        percentage = (used / limit) * 100

        # Verificar si ya se envió alerta (usar metadata)
        last_warning = sub.metadata.get('last_limit_warning_percentage', 0)

        if percentage >= 80 and last_warning < 80:
            limiter._send_limit_alert(sub, 80)
            sub.metadata['last_limit_warning_percentage'] = 80
            sub.save(update_fields=['metadata'])
            warnings_sent += 1
        elif percentage >= 90 and last_warning < 90:
            limiter._send_limit_alert(sub, 90)
            sub.metadata['last_limit_warning_percentage'] = 90
            sub.save(update_fields=['metadata'])
            warnings_sent += 1
        elif percentage >= 100 and last_warning < 100:
            limiter._send_limit_alert(sub, 100)
            sub.metadata['last_limit_warning_percentage'] = 100
            sub.save(update_fields=['metadata'])
            warnings_sent += 1

    logger.info(f"Sent {warnings_sent} limit warning notifications")

    return f"Sent {warnings_sent} warnings"


@shared_task
def generate_subscription_report():
    """
    Tarea para generar reporte diario de suscripciones.

    Ejecutar diariamente.

    Returns:
        dict: Reporte de suscripciones
    """
    from apps.subscriptions.models import Subscription, Payment, NotificationUsageLog, Plan

    now = timezone.now()
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)

    # Estadísticas generales
    total_subscriptions = Subscription.objects.filter(is_deleted=False).count()
    active_subscriptions = Subscription.objects.filter(status='active', is_deleted=False).count()

    # Suscripciones por plan
    subscriptions_by_plan = {}
    for plan in Plan.objects.filter(is_active=True):
        count = Subscription.objects.filter(
            plan=plan,
            status='active',
            is_deleted=False
        ).count()
        subscriptions_by_plan[plan.code] = count

    # Pagos de hoy
    payments_today = Payment.objects.filter(
        payment_date__gte=today_start,
        status='completed',
        is_deleted=False
    ).aggregate(
        total=Sum('amount'),
        count=Sum('id')
    )

    # Notificaciones enviadas hoy
    notifications_today = NotificationUsageLog.objects.filter(
        created_at__gte=today_start,
        is_deleted=False
    ).aggregate(total=Sum('recipients_count'))['total'] or 0

    report = {
        'date': now.isoformat(),
        'total_subscriptions': total_subscriptions,
        'active_subscriptions': active_subscriptions,
        'subscriptions_by_plan': subscriptions_by_plan,
        'payments_today_amount': float(payments_today['total'] or 0),
        'payments_today_count': payments_today['count'] or 0,
        'notifications_today': notifications_today,
    }

    logger.info(f"Generated subscription report: {report}")

    return report


@shared_task
def cleanup_old_usage_logs(days=90):
    """
    Tarea para limpiar logs de uso antiguos.

    Ejecutar semanalmente.

    Args:
        days: Número de días a mantener (default: 90)

    Returns:
        str: Mensaje con el número de registros eliminados
    """
    from apps.subscriptions.models import NotificationUsageLog
    from datetime import timedelta

    cutoff_date = timezone.now() - timedelta(days=days)

    # Soft delete de logs antiguos
    deleted_count = NotificationUsageLog.objects.filter(
        created_at__lt=cutoff_date,
        is_deleted=False
    ).update(
        is_deleted=True,
        deleted_at=timezone.now()
    )

    logger.info(f"Cleaned up {deleted_count} old usage logs")

    return f"Deleted {deleted_count} old usage logs"


@shared_task
def process_expired_trials():
    """
    Tarea para procesar suscripciones de prueba expiradas.

    Ejecutar diariamente.

    Returns:
        str: Mensaje con el número de trials procesados
    """
    from apps.subscriptions.models import Subscription, Plan

    now = timezone.now()

    # Buscar trials expirados
    expired_trials = Subscription.objects.filter(
        status='trial',
        trial_end__lt=now,
        is_deleted=False
    )

    # Obtener plan free
    free_plan = Plan.get_free_plan()

    count = 0
    for sub in expired_trials:
        if free_plan:
            sub.plan = free_plan
            sub.status = 'active'
        else:
            sub.status = 'expired'
        sub.save(update_fields=['plan', 'status', 'updated_at'])
        count += 1

    logger.info(f"Processed {count} expired trials")

    return f"Processed {count} expired trials"
