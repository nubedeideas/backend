"""
Configuración de la app Authentication.
"""

from django.apps import AppConfig


class AuthenticationConfig(AppConfig):
    """
    Configuración de la aplicación Authentication.

    Maneja autenticación multi-método:
    - Magic Link (sin contraseña)
    - Google OAuth 2.0
    - Telegram ID
    """

    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.authentication'
    verbose_name = 'Authentication'

    def ready(self):
        """
        Método ejecutado cuando la app está lista.

        Aquí se importan los signals.
        """
        try:
            import apps.authentication.signals  # noqa
        except ImportError:
            pass
