"""
URLs para el módulo de Mensajería de Giras.
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    ConversationViewSet,
    MessageViewSet,
    TypingIndicatorViewSet,
)

app_name = 'messaging'

# Router para ViewSets
router = DefaultRouter()

# Conversaciones (como sub-recurso)
router.register(
    r'conversations',
    ConversationViewSet,
    basename='conversations'
)

# Mensajes (como sub-recurso)
router.register(
    r'messages',
    MessageViewSet,
    basename='messages'
)

# Indicadores de escritura
router.register(
    r'typing',
    TypingIndicatorViewSet,
    basename='typing'
)

urlpatterns = [
    path('', include(router.urls)),
]
