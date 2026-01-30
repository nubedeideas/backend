"""
Configuración de la app Events.
"""

from django.apps import AppConfig


class EventsConfig(AppConfig):
    """
    Configuración de la aplicación Events.
    """
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.events'
    verbose_name = 'Eventos'

    def ready(self):
        """
        Importar signals cuando la app esté lista.
        """
        try:
            import apps.events.signals  # noqa: F401
        except ImportError:
            pass
