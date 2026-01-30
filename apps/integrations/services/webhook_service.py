"""
Servicio de gestión de webhooks de Google Calendar.

Gestiona el registro, renovación y cancelación de webhooks
para recibir notificaciones push de cambios en calendarios.
"""

import logging
import uuid
from datetime import timedelta
from typing import Optional

from django.utils import timezone
from django.conf import settings
from googleapiclient.errors import HttpError

from apps.integrations.models import CalendarSubscription
from apps.integrations.services.google_auth import GoogleAuthService, GoogleAuthError

logger = logging.getLogger(__name__)


class WebhookError(Exception):
    """Error en operaciones de webhook."""
    pass


class WebhookService:
    """
    Gestiona webhooks (push notifications) de Google Calendar.

    Google Calendar API permite registrar webhooks que notifican
    cambios en el calendario en tiempo real, evitando la necesidad
    de polling constante.

    Limitaciones:
    - Los webhooks expiran en máximo 7 días
    - Requieren un endpoint HTTPS público verificado
    - Solo notifican que hubo cambios, no qué cambió
    """

    # Duración máxima del webhook (7 días en segundos)
    WEBHOOK_TTL_SECONDS = 7 * 24 * 60 * 60

    def __init__(self, subscription: CalendarSubscription):
        """
        Inicializa el servicio.

        Args:
            subscription: Suscripción de calendario
        """
        self.subscription = subscription
        self.auth_service = GoogleAuthService(subscription.user)

    def register_webhook(self) -> bool:
        """
        Registra un nuevo webhook para este calendario.

        Returns:
            True si se registró exitosamente

        Raises:
            WebhookError: Si falla el registro
        """
        service = self.auth_service.get_calendar_service()

        channel_id = str(uuid.uuid4())

        # URL del webhook (debe ser HTTPS público)
        webhook_base_url = getattr(
            settings,
            'WEBHOOK_BASE_URL',
            'https://api.giras.app'
        )
        webhook_url = f"{webhook_base_url}/api/integrations/webhooks/google-calendar/"

        # Token para identificar la suscripción en el callback
        token = f"sub_{self.subscription.id}"

        # Calcular expiración
        expiration_ms = int(
            (timezone.now() + timedelta(seconds=self.WEBHOOK_TTL_SECONDS))
            .timestamp() * 1000
        )

        body = {
            'id': channel_id,
            'type': 'web_hook',
            'address': webhook_url,
            'token': token,
            'expiration': expiration_ms
        }

        try:
            response = service.events().watch(
                calendarId=self.subscription.calendar_id,
                body=body
            ).execute()

            # Guardar datos del webhook
            self.subscription.webhook_channel_id = response['id']
            self.subscription.webhook_resource_id = response['resourceId']
            self.subscription.webhook_expiration = timezone.now() + timedelta(
                seconds=self.WEBHOOK_TTL_SECONDS
            )
            self.subscription.save(update_fields=[
                'webhook_channel_id',
                'webhook_resource_id',
                'webhook_expiration',
                'updated_at'
            ])

            logger.info(
                f"Webhook registrado para subscription {self.subscription.id}, "
                f"channel_id={channel_id}"
            )
            return True

        except HttpError as e:
            logger.error(f"Error registrando webhook: {e}")
            raise WebhookError(f"Error registrando webhook: {e}") from e

        except GoogleAuthError as e:
            logger.error(f"Error de autenticación al registrar webhook: {e}")
            raise WebhookError(f"Error de autenticación: {e}") from e

    def stop_webhook(self) -> bool:
        """
        Detiene el webhook actual.

        Returns:
            True si se detuvo exitosamente
        """
        if not self.subscription.webhook_channel_id:
            logger.debug("No hay webhook activo para detener")
            return True

        try:
            service = self.auth_service.get_calendar_service()

            service.channels().stop(body={
                'id': self.subscription.webhook_channel_id,
                'resourceId': self.subscription.webhook_resource_id
            }).execute()

            logger.info(
                f"Webhook detenido para subscription {self.subscription.id}"
            )

        except HttpError as e:
            # Si el canal ya no existe (404), considerarlo exitoso
            if e.resp.status != 404:
                logger.error(f"Error deteniendo webhook: {e}")
                return False

        except GoogleAuthError as e:
            logger.error(f"Error de autenticación al detener webhook: {e}")
            return False

        # Limpiar datos del webhook
        self.subscription.webhook_channel_id = ''
        self.subscription.webhook_resource_id = ''
        self.subscription.webhook_expiration = None
        self.subscription.save(update_fields=[
            'webhook_channel_id',
            'webhook_resource_id',
            'webhook_expiration',
            'updated_at'
        ])

        return True

    def refresh_webhook(self) -> bool:
        """
        Renueva el webhook (detiene el actual y registra uno nuevo).

        Returns:
            True si se renovó exitosamente
        """
        self.stop_webhook()
        return self.register_webhook()

    def is_webhook_active(self) -> bool:
        """
        Verifica si el webhook está activo y no ha expirado.

        Returns:
            True si hay un webhook válido
        """
        return self.subscription.has_valid_webhook()

    def get_webhook_status(self) -> dict:
        """
        Obtiene el estado del webhook.

        Returns:
            Dict con información del webhook
        """
        return {
            'is_active': self.is_webhook_active(),
            'channel_id': self.subscription.webhook_channel_id,
            'resource_id': self.subscription.webhook_resource_id,
            'expiration': self.subscription.webhook_expiration,
            'expires_in_hours': self._get_hours_until_expiration(),
        }

    def _get_hours_until_expiration(self) -> Optional[float]:
        """
        Calcula horas hasta expiración del webhook.

        Returns:
            Horas hasta expiración o None si no hay webhook
        """
        if not self.subscription.webhook_expiration:
            return None

        delta = self.subscription.webhook_expiration - timezone.now()
        return max(0, delta.total_seconds() / 3600)
