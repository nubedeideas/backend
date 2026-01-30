"""
Configuración de la app Wallet Passes.
"""

from django.apps import AppConfig


class WalletPassesConfig(AppConfig):
    """
    Configuración de la aplicación Wallet Passes.
    """
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.wallet_passes'
    verbose_name = 'Pases Digitales'

    def ready(self):
        """
        Importar signals cuando la app esté lista.
        """
        # import apps.wallet_passes.signals  # noqa
        pass
