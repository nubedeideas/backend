"""
Servicios para el módulo de Notificaciones.
"""

from .recipient_service import (
    NotificationRecipientService,
    notification_recipient_service,
)

__all__ = [
    'NotificationRecipientService',
    'notification_recipient_service',
]
