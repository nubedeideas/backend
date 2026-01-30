"""
URLs para el módulo de Suscripciones de Giras.
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    PlanViewSet,
    SubscriptionViewSet,
    PaymentWebhookView,
    RefundWebhookView,
    AdminSubscriptionViewSet,
    AdminPaymentViewSet,
    AdminNotificationUsageViewSet,
)

app_name = 'subscriptions'

# Router público
router = DefaultRouter()
router.register(r'plans', PlanViewSet, basename='plans')
router.register(r'', SubscriptionViewSet, basename='subscriptions')

# Router admin
admin_router = DefaultRouter()
admin_router.register(r'subscriptions', AdminSubscriptionViewSet, basename='admin-subscriptions')
admin_router.register(r'payments', AdminPaymentViewSet, basename='admin-payments')
admin_router.register(r'notification-usage', AdminNotificationUsageViewSet, basename='admin-notification-usage')

urlpatterns = [
    # API pública de suscripciones
    path('', include(router.urls)),

    # Webhooks de pagos
    path('webhooks/payment/', PaymentWebhookView.as_view(), name='payment-webhook'),
    path('webhooks/refund/', RefundWebhookView.as_view(), name='refund-webhook'),
]

# URLs admin (se incluyen en config/urls.py bajo /api/admin/)
admin_urlpatterns = [
    path('', include(admin_router.urls)),
]
