"""
Configuración de la app Tours.
"""

from django.apps import AppConfig


class ToursConfig(AppConfig):
    """
    Configuración de la aplicación Tours.

    Maneja la gestión de tours/giras musicales incluyendo:
    - CRUD completo de tours
    - Gestión de miembros del tour
    - Integración con Spotify API
    - Sincronización con Google Sheets
    """

    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.tours'
    verbose_name = 'Tours'

    def ready(self):
        """
        Método ejecutado cuando la app está lista.

        Aquí se importan los signals.
        """
        try:
            import apps.tours.signals  # noqa
        except ImportError:
            pass
