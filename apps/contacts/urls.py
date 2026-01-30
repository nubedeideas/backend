"""
URLs para el módulo de Contactos.

Patrón: /api/contacts/

Endpoints:
    - /api/contacts/              → ContactViewSet
    - /api/contacts/roles/        → ContactRoleViewSet
    - /api/contacts/groups/       → ContactGroupViewSet
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    ContactViewSet,
    ContactRoleViewSet,
    ContactGroupViewSet,
)

# Crear router
router = DefaultRouter()

# Registrar ViewSets
# IMPORTANTE: Registrar rutas específicas ANTES de la ruta vacía
# para evitar que el router capture 'roles' o 'groups' como UUIDs
router.register(r'roles', ContactRoleViewSet, basename='contact-roles')
router.register(r'groups', ContactGroupViewSet, basename='contact-groups')
router.register(r'', ContactViewSet, basename='contacts')

# URLs del módulo
urlpatterns = [
    path('', include(router.urls)),
]
