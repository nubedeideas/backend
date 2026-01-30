"""
Configuración de la app Settings.
"""

from django.apps import AppConfig


class SettingsConfig(AppConfig):
    """
    Configuración de la aplicación Settings.
    """
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.settings'
    verbose_name = 'Configuración'

    def ready(self):
        """
        Importar signals cuando la app esté lista.
        """
        # import apps.settings.signals  # noqa
        pass
