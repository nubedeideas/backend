"""
Tareas de Celery para sincronización con Google APIs.

Incluye tareas para:
- Sincronización de calendarios (individual y masiva)
- Sincronización de contactos
- Renovación de webhooks
"""

import logging
from celery import shared_task
from django.db import transaction

logger = logging.getLogger(__name__)


# =============================================================================
# TAREAS DE CALENDAR
# =============================================================================

@shared_task(
    bind=True,
    max_retries=3,
    default_retry_delay=60,
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_backoff_max=300,
)
def task_sync_user_calendar(self, subscription_id: int):
    """
    Sincroniza un calendario específico de un usuario.

    Esta tarea se ejecuta:
    - Cuando se recibe un webhook de Google
    - Periódicamente como fallback
    - Manualmente desde la API

    Args:
        subscription_id: ID de CalendarSubscription

    Returns:
        Dict con estadísticas de sincronización o None si falla
    """
    from apps.integrations.models import CalendarSubscription
    from apps.integrations.services.calendar_service import CalendarService

    try:
        subscription = CalendarSubscription.objects.select_related(
            'user'
        ).get(
            id=subscription_id,
            is_active=True,
            sync_enabled=True
        )

        logger.info(
            f"Iniciando sync de calendario {subscription.calendar_id} "
            f"para usuario {subscription.user_id}"
        )

        service = CalendarService(subscription)
        stats = service.sync()

        logger.info(
            f"Sync completado para subscription {subscription_id}: {stats}"
        )
        return stats

    except CalendarSubscription.DoesNotExist:
        logger.warning(
            f"CalendarSubscription {subscription_id} no encontrada o inactiva"
        )
        return None

    except Exception as e:
        logger.error(f"Error en sync de calendario {subscription_id}: {e}")
        raise


@shared_task
def task_sync_all_calendars():
    """
    Sincroniza todos los calendarios activos.

    Se ejecuta periódicamente como fallback del webhook.
    Útil cuando los webhooks fallan o expiran.
    """
    from apps.integrations.models import CalendarSubscription

    active_subs = CalendarSubscription.objects.filter(
        is_active=True,
        sync_enabled=True
    ).values_list('id', flat=True)

    count = 0
    for sub_id in active_subs:
        task_sync_user_calendar.delay(sub_id)
        count += 1

    logger.info(f"Encoladas {count} sincronizaciones de calendario")
    return {'enqueued': count}


@shared_task
def task_refresh_calendar_webhooks():
    """
    Renueva webhooks de calendarios que están por expirar.

    Se ejecuta diariamente. Renueva webhooks que expiran
    en las próximas 24 horas.
    """
    from datetime import timedelta
    from django.utils import timezone
    from apps.integrations.models import CalendarSubscription
    from apps.integrations.services.webhook_service import WebhookService

    # Webhooks que expiran en las próximas 24 horas
    expiring_soon = CalendarSubscription.objects.filter(
        is_active=True,
        sync_enabled=True,
        webhook_expiration__lte=timezone.now() + timedelta(hours=24)
    ).select_related('user')

    renewed = 0
    failed = 0

    for subscription in expiring_soon:
        try:
            webhook_service = WebhookService(subscription)
            if webhook_service.refresh_webhook():
                renewed += 1
                logger.info(
                    f"Webhook renovado para subscription {subscription.id}"
                )
            else:
                failed += 1
        except Exception as e:
            failed += 1
            logger.error(
                f"Error renovando webhook para subscription {subscription.id}: {e}"
            )

    logger.info(f"Webhooks renovados: {renewed}, fallidos: {failed}")
    return {'renewed': renewed, 'failed': failed}


@shared_task
def task_register_webhook(subscription_id: int):
    """
    Registra un webhook para una suscripción de calendario.

    Args:
        subscription_id: ID de CalendarSubscription
    """
    from apps.integrations.models import CalendarSubscription
    from apps.integrations.services.webhook_service import WebhookService

    try:
        subscription = CalendarSubscription.objects.get(
            id=subscription_id,
            is_active=True
        )

        webhook_service = WebhookService(subscription)
        success = webhook_service.register_webhook()

        if success:
            logger.info(f"Webhook registrado para subscription {subscription_id}")
        else:
            logger.warning(
                f"No se pudo registrar webhook para subscription {subscription_id}"
            )

        return success

    except CalendarSubscription.DoesNotExist:
        logger.warning(f"CalendarSubscription {subscription_id} no encontrada")
        return False


# =============================================================================
# TAREAS DE CONTACTS
# =============================================================================

@shared_task(
    bind=True,
    max_retries=3,
    default_retry_delay=60,
    autoretry_for=(Exception,),
)
def task_sync_user_contacts(self, subscription_id: int):
    """
    Sincroniza los contactos de Google de un usuario.

    Args:
        subscription_id: ID de ContactSubscription

    Returns:
        Dict con estadísticas de sincronización
    """
    from apps.integrations.models import ContactSubscription
    from apps.integrations.services.contacts_service import ContactsService

    try:
        subscription = ContactSubscription.objects.select_related(
            'user'
        ).get(
            id=subscription_id,
            is_active=True,
            sync_enabled=True
        )

        logger.info(
            f"Iniciando sync de contactos para usuario {subscription.user_id}"
        )

        service = ContactsService(subscription)
        stats = service.sync()

        logger.info(f"Sync de contactos completado: {stats}")
        return stats

    except ContactSubscription.DoesNotExist:
        logger.warning(
            f"ContactSubscription {subscription_id} no encontrada o inactiva"
        )
        return None

    except Exception as e:
        logger.error(f"Error en sync de contactos {subscription_id}: {e}")
        raise


@shared_task
def task_sync_all_contacts():
    """
    Sincroniza contactos de todos los usuarios con sync habilitado.

    Se ejecuta diariamente.
    """
    from apps.integrations.models import ContactSubscription

    active_subs = ContactSubscription.objects.filter(
        is_active=True,
        sync_enabled=True
    ).values_list('id', flat=True)

    count = 0
    for sub_id in active_subs:
        task_sync_user_contacts.delay(sub_id)
        count += 1

    logger.info(f"Encoladas {count} sincronizaciones de contactos")
    return {'enqueued': count}


# =============================================================================
# TAREAS DE MANTENIMIENTO
# =============================================================================

@shared_task
def task_cleanup_old_imported_events(days: int = 90):
    """
    Limpia eventos importados antiguos que ya fueron procesados.

    Args:
        days: Días de antigüedad para limpiar (default 90)
    """
    from datetime import timedelta
    from django.utils import timezone
    from apps.integrations.models import ImportedEvent

    cutoff_date = timezone.now() - timedelta(days=days)

    # Solo limpiar eventos ya importados o ignorados
    deleted_count, _ = ImportedEvent.objects.filter(
        import_status__in=['imported', 'ignored', 'no_match'],
        updated_at__lt=cutoff_date
    ).delete()

    logger.info(f"Limpiados {deleted_count} eventos importados antiguos")
    return {'deleted': deleted_count}


@shared_task
def task_check_stale_subscriptions():
    """
    Verifica suscripciones que no se han sincronizado recientemente.

    Útil para detectar problemas de sincronización.
    """
    from datetime import timedelta
    from django.utils import timezone
    from apps.integrations.models import CalendarSubscription, ContactSubscription

    stale_threshold = timezone.now() - timedelta(hours=24)

    stale_calendars = CalendarSubscription.objects.filter(
        is_active=True,
        sync_enabled=True,
        last_synced_at__lt=stale_threshold
    ).count()

    stale_contacts = ContactSubscription.objects.filter(
        is_active=True,
        sync_enabled=True,
        last_synced_at__lt=stale_threshold
    ).count()

    if stale_calendars > 0 or stale_contacts > 0:
        logger.warning(
            f"Suscripciones sin sincronizar en 24h: "
            f"{stale_calendars} calendarios, {stale_contacts} contactos"
        )

    return {
        'stale_calendars': stale_calendars,
        'stale_contacts': stale_contacts
    }
