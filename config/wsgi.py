"""
Configuración WSGI para Giras.

Este módulo expone el callable WSGI como una variable llamada ``application``.

Para más información sobre este archivo, ver:
https://docs.djangoproject.com/en/4.2/howto/deployment/wsgi/
"""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.production')

application = get_wsgi_application()
