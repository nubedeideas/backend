"""
Handlers para webhooks de Google.

Procesa notificaciones push de Google Calendar y ejecuta
sincronización incremental.
"""

import logging
from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from apps.integrations.models import CalendarSubscription
from apps.integrations.tasks import task_sync_user_calendar

logger = logging.getLogger(__name__)


@csrf_exempt
@require_POST
def google_calendar_webhook(request):
    """
    Endpoint para recibir notificaciones push de Google Calendar.

    Google envía headers especiales:
    - X-Goog-Channel-ID: ID del canal que registramos
    - X-Goog-Resource-ID: ID del recurso (calendario)
    - X-Goog-Resource-State: Estado ('sync', 'exists', 'not_exists')
    - X-Goog-Channel-Token: Token que enviamos al registrar (sub_{id})

    Cuando recibimos una notificación, encolamos una tarea de sincronización
    en lugar de sincronizar directamente (para responder rápido a Google).
    """
    # Extraer headers de Google
    channel_id = request.headers.get('X-Goog-Channel-ID', '')
    resource_id = request.headers.get('X-Goog-Resource-ID', '')
    resource_state = request.headers.get('X-Goog-Resource-State', '')
    channel_token = request.headers.get('X-Goog-Channel-Token', '')

    logger.info(
        f"Webhook recibido: channel_id={channel_id}, "
        f"resource_state={resource_state}, token={channel_token}"
    )

    # Validar que tenemos los datos necesarios
    if not channel_id or not channel_token:
        logger.warning("Webhook sin channel_id o token")
        return HttpResponse(status=400)

    # Extraer subscription_id del token (formato: sub_{id})
    if not channel_token.startswith('sub_'):
        logger.warning(f"Token inválido: {channel_token}")
        return HttpResponse(status=400)

    try:
        subscription_id = int(channel_token.replace('sub_', ''))
    except ValueError:
        logger.warning(f"No se pudo parsear subscription_id de token: {channel_token}")
        return HttpResponse(status=400)

    # Verificar que la suscripción existe y está activa
    try:
        subscription = CalendarSubscription.objects.get(
            id=subscription_id,
            is_active=True,
            webhook_channel_id=channel_id
        )
    except CalendarSubscription.DoesNotExist:
        logger.warning(
            f"Subscription no encontrada o inactiva: {subscription_id}, "
            f"channel_id={channel_id}"
        )
        # Retornar 200 para que Google no reintente
        return HttpResponse(status=200)

    # Manejar según el estado del recurso
    if resource_state == 'sync':
        # Notificación inicial de sincronización - solo confirmar
        logger.info(f"Webhook sync confirmation para subscription {subscription_id}")
        return HttpResponse(status=200)

    elif resource_state in ('exists', 'not_exists'):
        # Hay cambios en el calendario - encolar sincronización
        if subscription.sync_enabled:
            task_sync_user_calendar.delay(subscription_id)
            logger.info(
                f"Sincronización encolada para subscription {subscription_id} "
                f"(estado: {resource_state})"
            )
        else:
            logger.debug(
                f"Sync deshabilitada para subscription {subscription_id}, "
                "ignorando webhook"
            )

    else:
        logger.warning(f"Estado de recurso desconocido: {resource_state}")

    # Siempre retornar 200 para confirmar recepción
    return HttpResponse(status=200)
