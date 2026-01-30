"""
URLs para el módulo de Configuración de Giras.
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    UserPreferenceViewSet,
    AppSettingViewSet,
    TourSettingViewSet,
    NotificationPreferenceViewSet,
    IntegrationSettingViewSet,
    FeatureFlagViewSet,
)

app_name = 'settings'

# Router para ViewSets
router = DefaultRouter()

# Preferencias de usuario
router.register(
    r'preferences',
    UserPreferenceViewSet,
    basename='user-preferences'
)

# Configuraciones de aplicación
router.register(
    r'app',
    AppSettingViewSet,
    basename='app-settings'
)

# Configuraciones de tour
router.register(
    r'tour',
    TourSettingViewSet,
    basename='tour-settings'
)

# Preferencias de notificaciones
router.register(
    r'notification-preferences',
    NotificationPreferenceViewSet,
    basename='notification-preferences'
)

# Integraciones
router.register(
    r'integrations',
    IntegrationSettingViewSet,
    basename='integrations'
)

# Feature flags
router.register(
    r'features',
    FeatureFlagViewSet,
    basename='features'
)

urlpatterns = [
    path('', include(router.urls)),
]
