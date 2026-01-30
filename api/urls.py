"""
URLs principales de la API para Giras.

Patrón de URLs: /api/{module}/
Ejemplos:
    - /api/tours/
    - /api/events/
    - /api/contacts/
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter

# Import admin URLs from subscriptions
from apps.subscriptions.urls import admin_urlpatterns as subscriptions_admin_urls

app_name = 'api'

# Router principal de la API
router = DefaultRouter()

# Aquí se registrarán los ViewSets de cada app si se necesita el router global
# Generalmente cada app tendrá su propio router en su urls.py

urlpatterns = [
    # Tours module
    path('tours/', include('apps.tours.urls')),

    # Events module
    path('events/', include('apps.events.urls')),

    # Contacts module
    path('contacts/', include('apps.contacts.urls')),

    # Notifications module
    path('notifications/', include('apps.notifications.urls')),

    # Wallet Passes module
    path('wallet-passes/', include('apps.wallet_passes.urls')),

    # Reports module
    path('reports/', include('apps.reports.urls')),

    # Messaging module
    path('messaging/', include('apps.messaging.urls')),

    # Settings module
    path('settings/', include('apps.settings.urls')),

    # Subscriptions module
    path('subscriptions/', include('apps.subscriptions.urls')),

    # Integrations module (Google Calendar, Contacts)
    path('integrations/', include('apps.integrations.urls')),

    # Admin API endpoints
    path('admin/', include(subscriptions_admin_urls)),

    # DRF Auth URLs (browsable API)
    path('auth/', include('rest_framework.urls')),
]
