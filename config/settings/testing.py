"""
Configuración de Django para entorno de TESTING.

Hereda de base.py y optimiza configuraciones para ejecución de tests.
"""

from .base import *

# Debug debe estar en False para tests más realistas
DEBUG = False

# Test database (SQLite para velocidad)
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': ':memory:',
        'ATOMIC_REQUESTS': True,
    }
}

# Password hashers rápidos para tests
PASSWORD_HASHERS = [
    'django.contrib.auth.hashers.MD5PasswordHasher',
]

# Email backend mock para tests
EMAIL_BACKEND = 'django.core.mail.backends.locmem.EmailBackend'

# Celery ejecuta tasks síncronamente en tests
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True

# Cache en memoria para tests
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
        'LOCATION': 'test-cache',
    }
}

# Logging minimalista en tests
LOGGING = {
    'version': 1,
    'disable_existing_loggers': True,
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
        },
    },
    'root': {
        'handlers': ['console'],
        'level': 'ERROR',
    },
}

# Deshabilitar migración de archivos en tests
DEFAULT_FILE_STORAGE = 'django.core.files.storage.InMemoryStorage'

# Media files en memoria
MEDIA_ROOT = '/tmp/giras-test-media'

# APIs mock en tests (no llamadas reales)
GOOGLE_CLIENT_ID = 'test-google-client-id'
GOOGLE_CLIENT_SECRET = 'test-google-secret'
SPOTIFY_CLIENT_ID = 'test-spotify-id'
SPOTIFY_CLIENT_SECRET = 'test-spotify-secret'
TWILIO_ACCOUNT_SID = 'test-twilio-sid'
TWILIO_AUTH_TOKEN = 'test-twilio-token'
TELEGRAM_BOT_TOKEN = 'test-telegram-token'
CIRIUM_APP_ID = 'test-cirium-id'
CIRIUM_APP_KEY = 'test-cirium-key'

# JWT con tiempos cortos para tests
SIMPLE_JWT['ACCESS_TOKEN_LIFETIME'] = timedelta(minutes=5)
SIMPLE_JWT['REFRESH_TOKEN_LIFETIME'] = timedelta(hours=1)

# Deshabilitar throttling en tests
REST_FRAMEWORK['DEFAULT_THROTTLE_CLASSES'] = []

print("🧪 Giras Backend - Modo TESTING")
print(f"🗄️  Database: In-Memory SQLite")
print(f"⚡ Celery: Eager Mode")
