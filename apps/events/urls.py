"""
URLs para el módulo de Eventos.

Patrón: /api/events/

Endpoints:
    - /api/events/                    → EventViewSet
    - /api/events/categories/         → EventCategoryViewSet
    - /api/events/venues/             → VenueViewSet
    - /api/events/activities/         → ActivityViewSet
    - /api/events/activity-types/     → ActivityTypeViewSet
    - /api/events/setlists/           → SetlistViewSet
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    EventViewSet,
    EventCategoryViewSet,
    VenueViewSet,
    SetlistViewSet,
    ActivityViewSet,
    ActivityTypeViewSet,
)

# Crear router
router = DefaultRouter()

# Registrar ViewSets
# El primero sin prefijo para que quede /api/events/
router.register(r'categories', EventCategoryViewSet, basename='event-categories')
router.register(r'venues', VenueViewSet, basename='venues')
router.register(r'activities', ActivityViewSet, basename='activities')
router.register(r'activity-types', ActivityTypeViewSet, basename='activity-types')
router.register(r'setlists', SetlistViewSet, basename='setlists')
router.register(r'', EventViewSet, basename='events')
# URLs del módulo
urlpatterns = [
    path('', include(router.urls)),
]
