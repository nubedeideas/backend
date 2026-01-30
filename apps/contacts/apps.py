"""
Configuración de la app Contacts.
"""

from django.apps import AppConfig


class ContactsConfig(AppConfig):
    """
    Configuración de la aplicación Contacts.
    """
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.contacts'
    verbose_name = 'Contactos'

    def ready(self):
        """
        Importar signals cuando la app esté lista.
        """
        # import apps.contacts.signals  # noqa
        pass
