"""
Configuración de la app Core.
"""

from django.apps import AppConfig


class CoreConfig(AppConfig):
    """
    Configuración de la aplicación Core.

    Contiene modelos base, serializers, validators y utilidades
    compartidas por todas las apps del proyecto.
    """

    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.core'
    verbose_name = 'Core'

    def ready(self):
        """
        Método ejecutado cuando la app está lista.

        Aquí se pueden importar signals o configuraciones necesarias.
        """
        pass
