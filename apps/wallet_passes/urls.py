"""
URLs para el módulo de Wallet Passes de Giras.
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    WalletPassTemplateViewSet,
    WalletPassViewSet,
    WalletPassUpdateViewSet,
)

app_name = 'wallet_passes'

# Router para ViewSets
router = DefaultRouter()

# Templates de pases (como sub-recurso)
router.register(
    r'templates',
    WalletPassTemplateViewSet,
    basename='wallet-pass-templates'
)

# Pases digitales (recurso principal en raíz)
router.register(
    r'',
    WalletPassViewSet,
    basename='wallet-passes'
)

# Actualizaciones de pases (como sub-recurso)
router.register(
    r'updates',
    WalletPassUpdateViewSet,
    basename='wallet-pass-updates'
)

urlpatterns = [
    path('', include(router.urls)),
]
