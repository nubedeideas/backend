"""
Configuración de la app Subscriptions.
"""

from django.apps import AppConfig


class SubscriptionsConfig(AppConfig):
    """Configuración de la aplicación de suscripciones."""

    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.subscriptions'
    verbose_name = 'Suscripciones'

    def ready(self):
        """Importar signals cuando la app esté lista."""
        try:
            import apps.subscriptions.signals  # noqa: F401
        except ImportError:
            pass
