"""
Configuración de Django para entorno de DESARROLLO.

Hereda de base.py y sobrescribe valores específicos para desarrollo local.
"""

from .base import *

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = True

ALLOWED_HOSTS = ['localhost', '127.0.0.1', '0.0.0.0']

# Database con configuración más permisiva para desarrollo
DATABASES['default'].update({
    'ATOMIC_REQUESTS': True,
    'CONN_MAX_AGE': 0,
})

# Email backend para desarrollo (console output)
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'

# Django Debug Toolbar
INSTALLED_APPS += [
    'debug_toolbar',
]

MIDDLEWARE += [
    'debug_toolbar.middleware.DebugToolbarMiddleware',
]

INTERNAL_IPS = [
    '127.0.0.1',
    'localhost',
]

# Logging más verboso en desarrollo
LOGGING['root']['level'] = 'DEBUG'
LOGGING['loggers']['apps']['level'] = 'DEBUG'
LOGGING['loggers']['django']['level'] = 'DEBUG'

# CORS más permisivo en desarrollo
CORS_ALLOW_ALL_ORIGINS = True

# DRF - Habilitar browsable API en desarrollo
REST_FRAMEWORK['DEFAULT_RENDERER_CLASSES'] = [
    'rest_framework.renderers.JSONRenderer',
    'rest_framework.renderers.BrowsableAPIRenderer',
]

# Celery en modo eager para desarrollo (ejecuta tasks síncronamente)
CELERY_TASK_ALWAYS_EAGER = config('CELERY_TASK_ALWAYS_EAGER', default=False, cast=bool)
CELERY_TASK_EAGER_PROPAGATES = True

# Deshabilitar HTTPS redirect en desarrollo
SECURE_SSL_REDIRECT = False

# Static files
STATICFILES_DIRS = [BASE_DIR / 'static']

# Debug info
print(f"🚀 Giras Backend - Modo DESARROLLO")
print(f"📁 BASE_DIR: {BASE_DIR}")
print(f"🗄️  Database: {DATABASES['default']['NAME']}")
print(f"🔧 Debug Toolbar: ENABLED")
