"""
URLs para el módulo de Notificaciones.

Patrón: /api/notifications/

Endpoints:
    - /api/notifications/              → NotificationViewSet
    - /api/notifications/templates/    → NotificationTemplateViewSet
    - /api/notifications/rules/        → NotificationRuleViewSet
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    NotificationViewSet,
    NotificationTemplateViewSet,
    NotificationRuleViewSet,
)

# Crear router
router = DefaultRouter()

# Registrar ViewSets
router.register(r'templates', NotificationTemplateViewSet, basename='notification-templates')
router.register(r'rules', NotificationRuleViewSet, basename='notification-rules')
router.register(r'', NotificationViewSet, basename='notifications')
# URLs del módulo
urlpatterns = [
    path('', include(router.urls)),
]
