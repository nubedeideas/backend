"""
Configuración de la app Reports.
"""

from django.apps import AppConfig


class ReportsConfig(AppConfig):
    """
    Configuración de la aplicación Reports.
    """
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.reports'
    verbose_name = 'Reportes'

    def ready(self):
        """
        Importar signals cuando la app esté lista.
        """
        # import apps.reports.signals  # noqa
        pass
