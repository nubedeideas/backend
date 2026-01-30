"""
URLs para la app de integraciones.
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter

from apps.integrations import views
from apps.integrations import webhooks

app_name = 'integrations'

# Router para ViewSets
router = DefaultRouter()
router.register(r'calendars', views.CalendarSubscriptionViewSet, basename='calendar')
router.register(r'events', views.ImportedEventViewSet, basename='imported-event')
router.register(r'contacts', views.ContactSubscriptionViewSet, basename='contact')

urlpatterns = [
    # API endpoints via router
    path('', include(router.urls)),

    # Webhook endpoints
    path(
        'webhooks/google-calendar/',
        webhooks.google_calendar_webhook,
        name='google-calendar-webhook'
    ),
]
