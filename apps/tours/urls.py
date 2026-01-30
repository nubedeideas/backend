"""
URLs para la app tours.

Patrón base: /api/tours/

Endpoints resultantes:
    - /api/tours/                    - TourViewSet (list, create)
    - /api/tours/{uuid}/             - TourViewSet (retrieve, update, delete)
    - /api/tours/{uuid}/activate/    - Acciones custom
    - /api/tours/members/            - TourMemberViewSet (list, create)
    - /api/tours/members/{uuid}/     - TourMemberViewSet (retrieve, update, delete)
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import TourViewSet, TourMemberViewSet

app_name = 'tours'

router = DefaultRouter()
# Registrar en raíz ('') para que quede /api/tours/
router.register(r'', TourViewSet, basename='tours')
# Registrar members para que quede /api/tours/members/
router.register(r'members', TourMemberViewSet, basename='tour-members')

urlpatterns = [
    path('', include(router.urls)),
]
