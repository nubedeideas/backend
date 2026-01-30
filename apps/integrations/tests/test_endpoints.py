"""
Tests integrales para los endpoints de la app integrations.
"""

import json
from datetime import datetime, timedelta
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework import status

from apps.authentication.models import User
from apps.integrations.models import (
    CalendarSubscription,
    ImportedEvent,
    ContactSubscription,
)
from apps.tours.models import Tour
from apps.events.models import EventCategory, ActivityType


class IntegrationsBaseTestCase(TestCase):
    """Base test case con setup común."""

    def setUp(self):
        """Setup común para todos los tests."""
        # Crear usuario de prueba
        self.user = User.objects.create_user(
            email='test@example.com',
            password='testpass123',
            first_name='Test',
            last_name='User',
            google_id='google_123',
            google_access_token='fake_access_token',
            google_refresh_token='fake_refresh_token',
        )

        # Cliente API autenticado
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

        # Crear categoría de evento
        self.category = EventCategory.objects.create(
            name='Concierto',
            slug='concierto',
            is_active=True
        )

        # Obtener o crear tipo de actividad
        self.activity_type, _ = ActivityType.objects.get_or_create(
            user=self.user,
            code='soundcheck',
            defaults={'name': 'Soundcheck'}
        )


class CalendarSubscriptionEndpointsTest(IntegrationsBaseTestCase):
    """Tests para endpoints de CalendarSubscription."""

    def test_list_calendars_empty(self):
        """GET /api/integrations/calendars/ - Lista vacía."""
        response = self.client.get('/api/integrations/calendars/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['results'], [])

    def test_create_calendar_subscription(self):
        """POST /api/integrations/calendars/ - Crear suscripción."""
        data = {
            'calendar_id': 'primary',
            'calendar_name': 'Mi Calendario Principal'
        }
        response = self.client.post('/api/integrations/calendars/', data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['calendar_id'], 'primary')
        self.assertEqual(response.data['calendar_name'], 'Mi Calendario Principal')
        self.assertTrue(response.data['is_active'])
        self.assertTrue(response.data['sync_enabled'])

    def test_list_calendars_with_data(self):
        """GET /api/integrations/calendars/ - Lista con datos."""
        CalendarSubscription.objects.create(
            user=self.user,
            calendar_id='primary',
            calendar_name='Mi Calendario'
        )
        response = self.client.get('/api/integrations/calendars/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)

    def test_retrieve_calendar(self):
        """GET /api/integrations/calendars/{id}/ - Detalle."""
        sub = CalendarSubscription.objects.create(
            user=self.user,
            calendar_id='primary',
            calendar_name='Mi Calendario'
        )
        response = self.client.get(f'/api/integrations/calendars/{sub.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['calendar_id'], 'primary')

    def test_update_calendar(self):
        """PATCH /api/integrations/calendars/{id}/ - Actualizar."""
        sub = CalendarSubscription.objects.create(
            user=self.user,
            calendar_id='primary',
            calendar_name='Mi Calendario'
        )
        response = self.client.patch(
            f'/api/integrations/calendars/{sub.id}/',
            {'sync_enabled': False}
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(response.data['sync_enabled'])

    def test_delete_calendar(self):
        """DELETE /api/integrations/calendars/{id}/ - Eliminar (soft delete)."""
        sub = CalendarSubscription.objects.create(
            user=self.user,
            calendar_id='primary',
            calendar_name='Mi Calendario'
        )
        response = self.client.delete(f'/api/integrations/calendars/{sub.id}/')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        # Soft delete - el registro existe pero is_deleted=True
        sub.refresh_from_db()
        self.assertTrue(sub.is_deleted)

    def test_webhook_status(self):
        """GET /api/integrations/calendars/{id}/webhook_status/ - Estado webhook."""
        sub = CalendarSubscription.objects.create(
            user=self.user,
            calendar_id='primary',
            calendar_name='Mi Calendario'
        )
        response = self.client.get(f'/api/integrations/calendars/{sub.id}/webhook_status/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('is_active', response.data)
        self.assertFalse(response.data['is_active'])

    def test_sync_disabled_calendar(self):
        """POST /api/integrations/calendars/{id}/sync/ - Sync deshabilitada."""
        sub = CalendarSubscription.objects.create(
            user=self.user,
            calendar_id='primary',
            calendar_name='Mi Calendario',
            sync_enabled=False
        )
        response = self.client.post(f'/api/integrations/calendars/{sub.id}/sync/')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class ImportedEventEndpointsTest(IntegrationsBaseTestCase):
    """Tests para endpoints de ImportedEvent."""

    def setUp(self):
        super().setUp()
        # Crear suscripción de calendario
        self.subscription = CalendarSubscription.objects.create(
            user=self.user,
            calendar_id='primary',
            calendar_name='Mi Calendario'
        )
        # Crear tour
        self.tour = Tour.objects.create(
            name='Tour de Prueba',
            artist_name='Artista Test',
            owner=self.user,
            start_date=timezone.now().date(),
            end_date=(timezone.now() + timedelta(days=30)).date()
        )

    def test_list_events_empty(self):
        """GET /api/integrations/events/ - Lista vacía."""
        response = self.client.get('/api/integrations/events/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['results'], [])

    def test_list_events_with_data(self):
        """GET /api/integrations/events/ - Lista con datos."""
        ImportedEvent.objects.create(
            subscription=self.subscription,
            google_event_id='event_123',
            google_calendar_id='primary',
            summary='Evento de prueba',
            start_datetime=timezone.now(),
            import_status='pending'
        )
        response = self.client.get('/api/integrations/events/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)

    def test_retrieve_event(self):
        """GET /api/integrations/events/{id}/ - Detalle."""
        event = ImportedEvent.objects.create(
            subscription=self.subscription,
            google_event_id='event_123',
            google_calendar_id='primary',
            summary='Evento de prueba',
            description='Descripción del evento',
            start_datetime=timezone.now(),
            import_status='pending'
        )
        response = self.client.get(f'/api/integrations/events/{event.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['summary'], 'Evento de prueba')
        self.assertEqual(response.data['description'], 'Descripción del evento')

    def test_events_pending(self):
        """GET /api/integrations/events/pending/ - Eventos pendientes."""
        ImportedEvent.objects.create(
            subscription=self.subscription,
            google_event_id='event_1',
            google_calendar_id='primary',
            summary='Evento pendiente',
            start_datetime=timezone.now(),
            import_status='pending'
        )
        ImportedEvent.objects.create(
            subscription=self.subscription,
            google_event_id='event_2',
            google_calendar_id='primary',
            summary='Evento importado',
            start_datetime=timezone.now(),
            import_status='imported'
        )
        response = self.client.get('/api/integrations/events/pending/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['summary'], 'Evento pendiente')

    def test_events_assigned(self):
        """GET /api/integrations/events/assigned/ - Eventos asignados."""
        ImportedEvent.objects.create(
            subscription=self.subscription,
            google_event_id='event_1',
            google_calendar_id='primary',
            summary='Evento asignado',
            start_datetime=timezone.now(),
            import_status='assigned',
            tour=self.tour
        )
        response = self.client.get('/api/integrations/events/assigned/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

    def test_events_stats(self):
        """GET /api/integrations/events/stats/ - Estadísticas."""
        ImportedEvent.objects.create(
            subscription=self.subscription,
            google_event_id='event_1',
            google_calendar_id='primary',
            summary='Evento 1',
            start_datetime=timezone.now(),
            import_status='pending'
        )
        ImportedEvent.objects.create(
            subscription=self.subscription,
            google_event_id='event_2',
            google_calendar_id='primary',
            summary='Evento 2',
            start_datetime=timezone.now(),
            import_status='imported'
        )
        response = self.client.get('/api/integrations/events/stats/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['pending'], 1)
        self.assertEqual(response.data['imported'], 1)

    def test_assign_tour(self):
        """POST /api/integrations/events/{id}/assign_tour/ - Asignar tour."""
        event = ImportedEvent.objects.create(
            subscription=self.subscription,
            google_event_id='event_123',
            google_calendar_id='primary',
            summary='Evento de prueba',
            start_datetime=timezone.now(),
            import_status='pending'
        )
        response = self.client.post(
            f'/api/integrations/events/{event.id}/assign_tour/',
            {'tour_id': self.tour.id}
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['tour_id'], self.tour.id)

        event.refresh_from_db()
        self.assertEqual(event.tour, self.tour)
        self.assertEqual(event.import_status, 'assigned')

    def test_ignore_event(self):
        """POST /api/integrations/events/{id}/ignore/ - Ignorar evento."""
        event = ImportedEvent.objects.create(
            subscription=self.subscription,
            google_event_id='event_123',
            google_calendar_id='primary',
            summary='Evento de prueba',
            start_datetime=timezone.now(),
            import_status='pending'
        )
        response = self.client.post(f'/api/integrations/events/{event.id}/ignore/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        event.refresh_from_db()
        self.assertEqual(event.import_status, 'ignored')

    def test_import_as_event_not_assigned(self):
        """POST /api/integrations/events/{id}/import_as_event/ - Error sin tour."""
        event = ImportedEvent.objects.create(
            subscription=self.subscription,
            google_event_id='event_123',
            google_calendar_id='primary',
            summary='Evento de prueba',
            start_datetime=timezone.now(),
            import_status='pending'
        )
        response = self.client.post(
            f'/api/integrations/events/{event.id}/import_as_event/',
            {'category_id': self.category.id}
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_import_as_event_success(self):
        """POST /api/integrations/events/{id}/import_as_event/ - Éxito."""
        event = ImportedEvent.objects.create(
            subscription=self.subscription,
            google_event_id='event_123',
            google_calendar_id='primary',
            summary='Evento de prueba',
            start_datetime=timezone.now(),
            import_status='assigned',
            tour=self.tour
        )
        response = self.client.post(
            f'/api/integrations/events/{event.id}/import_as_event/',
            {'category_id': self.category.id}
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('event_id', response.data)

        event.refresh_from_db()
        self.assertEqual(event.import_status, 'imported')
        self.assertEqual(event.imported_as_type, 'event')

    def test_import_as_activity_success(self):
        """POST /api/integrations/events/{id}/import_as_activity/ - Éxito."""
        event = ImportedEvent.objects.create(
            subscription=self.subscription,
            google_event_id='event_123',
            google_calendar_id='primary',
            summary='Soundcheck prueba',
            start_datetime=timezone.now(),
            import_status='assigned',
            tour=self.tour
        )
        response = self.client.post(
            f'/api/integrations/events/{event.id}/import_as_activity/',
            {'activity_type_id': self.activity_type.id}
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('activity_id', response.data)

        event.refresh_from_db()
        self.assertEqual(event.import_status, 'imported')
        self.assertEqual(event.imported_as_type, 'activity')


class ContactSubscriptionEndpointsTest(IntegrationsBaseTestCase):
    """Tests para endpoints de ContactSubscription."""

    def test_list_contacts_empty(self):
        """GET /api/integrations/contacts/ - Lista vacía."""
        response = self.client.get('/api/integrations/contacts/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['results'], [])

    def test_create_contact_subscription(self):
        """POST /api/integrations/contacts/ - Crear suscripción."""
        data = {
            'sync_enabled': True
        }
        response = self.client.post('/api/integrations/contacts/', data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(response.data['is_active'])
        self.assertTrue(response.data['sync_enabled'])

    def test_create_duplicate_contact_subscription(self):
        """POST /api/integrations/contacts/ - Error duplicado."""
        ContactSubscription.objects.create(user=self.user)
        response = self.client.post('/api/integrations/contacts/', {})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_retrieve_contact_subscription(self):
        """GET /api/integrations/contacts/{id}/ - Detalle."""
        sub = ContactSubscription.objects.create(user=self.user)
        response = self.client.get(f'/api/integrations/contacts/{sub.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['is_active'])

    def test_update_contact_subscription(self):
        """PATCH /api/integrations/contacts/{id}/ - Actualizar."""
        sub = ContactSubscription.objects.create(user=self.user)
        response = self.client.patch(
            f'/api/integrations/contacts/{sub.id}/',
            {'sync_enabled': False}
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(response.data['sync_enabled'])

    def test_stats_contact_subscription(self):
        """GET /api/integrations/contacts/{id}/stats/ - Estadísticas."""
        sub = ContactSubscription.objects.create(user=self.user)
        response = self.client.get(f'/api/integrations/contacts/{sub.id}/stats/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('total_google_contacts', response.data)
        self.assertIn('last_synced_at', response.data)


class WebhookEndpointsTest(IntegrationsBaseTestCase):
    """Tests para endpoint de webhook."""

    def test_webhook_missing_headers(self):
        """POST webhook sin headers - Error."""
        response = self.client.post('/api/integrations/webhooks/google-calendar/')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_webhook_invalid_token(self):
        """POST webhook con token inválido."""
        response = self.client.post(
            '/api/integrations/webhooks/google-calendar/',
            HTTP_X_GOOG_CHANNEL_ID='channel-123',
            HTTP_X_GOOG_RESOURCE_STATE='exists',
            HTTP_X_GOOG_CHANNEL_TOKEN='invalid_token'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_webhook_subscription_not_found(self):
        """POST webhook con subscription inexistente."""
        response = self.client.post(
            '/api/integrations/webhooks/google-calendar/',
            HTTP_X_GOOG_CHANNEL_ID='channel-123',
            HTTP_X_GOOG_RESOURCE_STATE='exists',
            HTTP_X_GOOG_CHANNEL_TOKEN='sub_99999'
        )
        # Retorna 200 para que Google no reintente
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_webhook_sync_confirmation(self):
        """POST webhook sync confirmation."""
        sub = CalendarSubscription.objects.create(
            user=self.user,
            calendar_id='primary',
            calendar_name='Mi Calendario',
            webhook_channel_id='channel-123'
        )
        response = self.client.post(
            '/api/integrations/webhooks/google-calendar/',
            HTTP_X_GOOG_CHANNEL_ID='channel-123',
            HTTP_X_GOOG_RESOURCE_STATE='sync',
            HTTP_X_GOOG_CHANNEL_TOKEN=f'sub_{sub.id}'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)


class FilterAndSearchTest(IntegrationsBaseTestCase):
    """Tests para filtros y búsqueda."""

    def setUp(self):
        super().setUp()
        self.subscription = CalendarSubscription.objects.create(
            user=self.user,
            calendar_id='primary',
            calendar_name='Mi Calendario'
        )
        self.tour = Tour.objects.create(
            name='Tour 2024',
            artist_name='Artista Test',
            owner=self.user,
            start_date=timezone.now().date(),
            end_date=(timezone.now() + timedelta(days=30)).date()
        )

    def test_filter_events_by_status(self):
        """Filtrar eventos por import_status."""
        ImportedEvent.objects.create(
            subscription=self.subscription,
            google_event_id='event_1',
            google_calendar_id='primary',
            summary='Pending Event',
            start_datetime=timezone.now(),
            import_status='pending'
        )
        ImportedEvent.objects.create(
            subscription=self.subscription,
            google_event_id='event_2',
            google_calendar_id='primary',
            summary='Imported Event',
            start_datetime=timezone.now(),
            import_status='imported'
        )

        response = self.client.get('/api/integrations/events/?import_status=pending')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)
        self.assertEqual(response.data['results'][0]['import_status'], 'pending')

    def test_search_events(self):
        """Buscar eventos por summary."""
        ImportedEvent.objects.create(
            subscription=self.subscription,
            google_event_id='event_1',
            google_calendar_id='primary',
            summary='Concierto en Madrid',
            start_datetime=timezone.now(),
            import_status='pending'
        )
        ImportedEvent.objects.create(
            subscription=self.subscription,
            google_event_id='event_2',
            google_calendar_id='primary',
            summary='Reunión de producción',
            start_datetime=timezone.now(),
            import_status='pending'
        )

        response = self.client.get('/api/integrations/events/?search=Madrid')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)
        self.assertIn('Madrid', response.data['results'][0]['summary'])

    def test_order_events(self):
        """Ordenar eventos por fecha."""
        ImportedEvent.objects.create(
            subscription=self.subscription,
            google_event_id='event_1',
            google_calendar_id='primary',
            summary='Evento Futuro',
            start_datetime=timezone.now() + timedelta(days=10),
            import_status='pending'
        )
        ImportedEvent.objects.create(
            subscription=self.subscription,
            google_event_id='event_2',
            google_calendar_id='primary',
            summary='Evento Cercano',
            start_datetime=timezone.now() + timedelta(days=1),
            import_status='pending'
        )

        response = self.client.get('/api/integrations/events/?ordering=start_datetime')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['results'][0]['summary'], 'Evento Cercano')


class AuthenticationTest(TestCase):
    """Tests de autenticación."""

    def test_unauthenticated_access(self):
        """Acceso sin autenticación - Error 401."""
        client = APIClient()
        response = client.get('/api/integrations/calendars/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_user_isolation(self):
        """Los usuarios solo ven sus propios datos."""
        user1 = User.objects.create_user(
            email='user1@example.com',
            password='pass123'
        )
        user2 = User.objects.create_user(
            email='user2@example.com',
            password='pass123'
        )

        CalendarSubscription.objects.create(
            user=user1,
            calendar_id='cal1',
            calendar_name='Calendario User1'
        )
        CalendarSubscription.objects.create(
            user=user2,
            calendar_id='cal2',
            calendar_name='Calendario User2'
        )

        client = APIClient()
        client.force_authenticate(user=user1)
        response = client.get('/api/integrations/calendars/')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)
        self.assertEqual(response.data['results'][0]['calendar_name'], 'Calendario User1')
