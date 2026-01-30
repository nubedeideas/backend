"""
Views y ViewSets para la app de integraciones.
"""

import logging
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter

from apps.integrations.models import (
    CalendarSubscription,
    ImportedEvent,
    ContactSubscription,
)
from apps.integrations.serializers import (
    CalendarSubscriptionSerializer,
    CalendarSubscriptionCreateSerializer,
    ImportedEventListSerializer,
    ImportedEventDetailSerializer,
    AssignTourSerializer,
    ImportAsEventSerializer,
    ImportAsActivitySerializer,
    ContactSubscriptionSerializer,
    SyncStatsSerializer,
    ImportStatsSerializer,
)
from apps.integrations.services.calendar_service import CalendarService
from apps.integrations.services.contacts_service import ContactsService
from apps.integrations.services.webhook_service import WebhookService
from apps.integrations.services.import_service import ImportService, ImportError
from apps.integrations.tasks import (
    task_sync_user_calendar,
    task_sync_user_contacts,
    task_register_webhook,
)

logger = logging.getLogger(__name__)


class CalendarSubscriptionViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestionar suscripciones de calendario.

    list: Lista calendarios suscritos del usuario
    create: Suscribe un nuevo calendario
    retrieve: Detalle de una suscripción
    update: Actualiza configuración de suscripción
    destroy: Elimina suscripción (y webhook)

    Acciones adicionales:
    - sync: Ejecuta sincronización manual
    - register_webhook: Registra webhook de Google
    - stop_webhook: Detiene webhook activo
    - calendar_info: Obtiene info del calendario de Google
    """

    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_fields = ['is_active', 'sync_enabled']
    ordering_fields = ['created_at', 'last_synced_at']
    ordering = ['-created_at']

    def get_queryset(self):
        return CalendarSubscription.objects.filter(
            user=self.request.user
        ).select_related('user')

    def get_serializer_class(self):
        if self.action == 'create':
            return CalendarSubscriptionCreateSerializer
        return CalendarSubscriptionSerializer

    def perform_destroy(self, instance):
        """Detiene webhook antes de eliminar."""
        try:
            webhook_service = WebhookService(instance)
            webhook_service.stop_webhook()
        except Exception as e:
            logger.error(f"Error deteniendo webhook al eliminar: {e}")
        instance.delete()

    @action(detail=True, methods=['post'])
    def sync(self, request, pk=None):
        """
        Ejecuta sincronización manual del calendario.

        POST /api/integrations/calendars/{id}/sync/
        """
        subscription = self.get_object()

        if not subscription.sync_enabled:
            return Response(
                {'error': 'Sincronización deshabilitada para este calendario'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Ejecutar en background
        task_sync_user_calendar.delay(subscription.id)

        return Response({
            'message': 'Sincronización iniciada',
            'subscription_id': subscription.id
        })

    @action(detail=True, methods=['post'])
    def sync_now(self, request, pk=None):
        """
        Ejecuta sincronización síncrona (espera resultado).

        POST /api/integrations/calendars/{id}/sync_now/
        """
        subscription = self.get_object()

        if not subscription.sync_enabled:
            return Response(
                {'error': 'Sincronización deshabilitada para este calendario'},
                status=status.HTTP_400_BAD_REQUEST
            )

        service = CalendarService(subscription)
        stats = service.sync()

        serializer = SyncStatsSerializer(stats)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def register_webhook(self, request, pk=None):
        """
        Registra webhook para notificaciones push.

        POST /api/integrations/calendars/{id}/register_webhook/
        """
        subscription = self.get_object()

        # Ejecutar en background
        task_register_webhook.delay(subscription.id)

        return Response({
            'message': 'Registro de webhook iniciado',
            'subscription_id': subscription.id
        })

    @action(detail=True, methods=['post'])
    def stop_webhook(self, request, pk=None):
        """
        Detiene webhook activo.

        POST /api/integrations/calendars/{id}/stop_webhook/
        """
        subscription = self.get_object()
        webhook_service = WebhookService(subscription)

        if webhook_service.stop_webhook():
            return Response({'message': 'Webhook detenido'})
        return Response(
            {'error': 'Error deteniendo webhook'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

    @action(detail=True, methods=['get'])
    def webhook_status(self, request, pk=None):
        """
        Obtiene estado del webhook.

        GET /api/integrations/calendars/{id}/webhook_status/
        """
        subscription = self.get_object()
        webhook_service = WebhookService(subscription)

        return Response(webhook_service.get_webhook_status())

    @action(detail=True, methods=['get'])
    def calendar_info(self, request, pk=None):
        """
        Obtiene información del calendario desde Google.

        GET /api/integrations/calendars/{id}/calendar_info/
        """
        subscription = self.get_object()
        service = CalendarService(subscription)

        info = service.get_calendar_info()
        if info:
            return Response(info)
        return Response(
            {'error': 'No se pudo obtener información del calendario'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


class ImportedEventViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet para gestionar eventos importados.

    list: Lista eventos importados con filtros
    retrieve: Detalle de un evento importado

    Acciones adicionales:
    - assign_tour: Asigna tour a evento
    - import_as_event: Importa como Event
    - import_as_activity: Importa como Activity
    - ignore: Marca como ignorado
    - stats: Estadísticas de importación
    """

    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['subscription', 'import_status', 'tour', 'all_day']
    search_fields = ['summary', 'description', 'location']
    ordering_fields = ['start_datetime', 'created_at', 'summary']
    ordering = ['-start_datetime']

    def get_queryset(self):
        return ImportedEvent.objects.filter(
            subscription__user=self.request.user
        ).select_related('subscription', 'tour', 'imported_event', 'imported_activity')

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return ImportedEventDetailSerializer
        return ImportedEventListSerializer

    @action(detail=True, methods=['post'])
    def assign_tour(self, request, pk=None):
        """
        Asigna un tour a un evento importado.

        POST /api/integrations/events/{id}/assign_tour/
        Body: {"tour_id": 123}
        """
        imported_event = self.get_object()
        serializer = AssignTourSerializer(
            data=request.data,
            context={'request': request}
        )
        serializer.is_valid(raise_exception=True)

        tour = serializer.validated_data['tour_id']
        imported_event.tour = tour
        imported_event.import_status = 'assigned'
        imported_event.save(update_fields=['tour', 'import_status', 'updated_at'])

        # Marcar en Google Calendar
        try:
            service = CalendarService(imported_event.subscription)
            service._mark_event_with_tour_id(imported_event, tour)
        except Exception as e:
            logger.error(f"Error marcando evento en Google: {e}")

        return Response({
            'message': 'Tour asignado correctamente',
            'tour_id': tour.id,
            'tour_name': tour.name
        })

    @action(detail=True, methods=['post'])
    def import_as_event(self, request, pk=None):
        """
        Importa el evento como Event.

        POST /api/integrations/events/{id}/import_as_event/
        Body: {"category_id": 1, "venue_id": null, "status": "scheduled"}
        """
        imported_event = self.get_object()
        serializer = ImportAsEventSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        import_service = ImportService()
        try:
            category = serializer.validated_data.get('category_id')
            event = import_service.import_as_event(
                imported_event,
                additional_data={
                    'category_id': category.id if category else None,
                    'venue_id': serializer.validated_data.get('venue_id'),
                    'status': serializer.validated_data.get('status', 'scheduled'),
                }
            )
            return Response({
                'message': 'Evento creado correctamente',
                'event_id': event.id,
                'event_title': event.title
            })
        except ImportError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=True, methods=['post'])
    def import_as_activity(self, request, pk=None):
        """
        Importa el evento como Activity.

        POST /api/integrations/events/{id}/import_as_activity/
        Body: {"activity_type_id": 1, "venue_id": null, "status": "scheduled", "priority": "normal"}
        """
        imported_event = self.get_object()
        serializer = ImportAsActivitySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        import_service = ImportService()
        try:
            activity = import_service.import_as_activity(
                imported_event,
                activity_type_id=serializer.validated_data['activity_type_id'].id,
                additional_data={
                    'venue_id': serializer.validated_data.get('venue_id'),
                    'status': serializer.validated_data.get('status', 'scheduled'),
                    'priority': serializer.validated_data.get('priority', 'normal'),
                }
            )
            return Response({
                'message': 'Actividad creada correctamente',
                'activity_id': activity.id,
                'activity_title': activity.title
            })
        except ImportError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=True, methods=['post'])
    def ignore(self, request, pk=None):
        """
        Marca el evento como ignorado.

        POST /api/integrations/events/{id}/ignore/
        """
        imported_event = self.get_object()
        import_service = ImportService()
        import_service.mark_as_ignored(imported_event)

        return Response({'message': 'Evento marcado como ignorado'})

    @action(detail=False, methods=['get'])
    def stats(self, request):
        """
        Obtiene estadísticas de importación del usuario.

        GET /api/integrations/events/stats/
        """
        import_service = ImportService()
        stats = import_service.get_import_stats(request.user)

        serializer = ImportStatsSerializer(stats)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def pending(self, request):
        """
        Lista solo eventos pendientes de procesar.

        GET /api/integrations/events/pending/
        """
        queryset = self.get_queryset().filter(
            import_status__in=['pending', 'ambiguous', 'no_match']
        )
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def assigned(self, request):
        """
        Lista eventos asignados pero no importados.

        GET /api/integrations/events/assigned/
        """
        queryset = self.get_queryset().filter(import_status='assigned')
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)


class ContactSubscriptionViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestionar sincronización de contactos.

    Cada usuario tiene máximo una suscripción de contactos.

    Acciones adicionales:
    - sync: Ejecuta sincronización manual
    - stats: Estadísticas de sincronización
    """

    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return ContactSubscription.objects.filter(user=self.request.user)

    def get_serializer_class(self):
        return ContactSubscriptionSerializer

    def perform_create(self, serializer):
        """Crea suscripción para el usuario actual."""
        # Verificar si ya existe una suscripción
        if ContactSubscription.objects.filter(user=self.request.user).exists():
            from rest_framework.exceptions import ValidationError
            raise ValidationError(
                "Ya existe una suscripción de contactos para este usuario"
            )
        serializer.save(user=self.request.user)

    @action(detail=True, methods=['post'])
    def sync(self, request, pk=None):
        """
        Ejecuta sincronización manual de contactos.

        POST /api/integrations/contacts/{id}/sync/
        """
        subscription = self.get_object()

        if not subscription.sync_enabled:
            return Response(
                {'error': 'Sincronización deshabilitada'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Ejecutar en background
        task_sync_user_contacts.delay(subscription.id)

        return Response({
            'message': 'Sincronización de contactos iniciada',
            'subscription_id': subscription.id
        })

    @action(detail=True, methods=['post'])
    def sync_now(self, request, pk=None):
        """
        Ejecuta sincronización síncrona de contactos.

        POST /api/integrations/contacts/{id}/sync_now/
        """
        subscription = self.get_object()

        if not subscription.sync_enabled:
            return Response(
                {'error': 'Sincronización deshabilitada'},
                status=status.HTTP_400_BAD_REQUEST
            )

        service = ContactsService(subscription)
        stats = service.sync()

        serializer = SyncStatsSerializer(stats)
        return Response(serializer.data)

    @action(detail=True, methods=['get'])
    def stats(self, request, pk=None):
        """
        Obtiene estadísticas de sincronización de contactos.

        GET /api/integrations/contacts/{id}/stats/
        """
        subscription = self.get_object()
        service = ContactsService(subscription)

        return Response(service.get_sync_stats())
