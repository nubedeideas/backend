"""
Configuración de la app Notifications.
"""

from django.apps import AppConfig


class NotificationsConfig(AppConfig):
    """
    Configuración de la aplicación Notifications.
    """
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.notifications'
    verbose_name = 'Notificaciones'

    def ready(self):
        """
        Importar signals cuando la app esté lista.
        """
        # import apps.notifications.signals  # noqa
        pass
