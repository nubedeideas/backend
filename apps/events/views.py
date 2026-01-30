"""
Views para el módulo de Eventos de Giras.
"""

from django.db.models import Count, Avg, Q
from rest_framework import status, serializers
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.utils import timezone

from apps.core.views import BaseViewSet
from apps.core.permissions import IsOwner, IsTourMember
from .models import Event, EventCategory, Venue, Setlist, SetlistSong, Activity, ActivityType
from .serializers import (
    EventSerializer,
    EventListSerializer,
    EventCreateSerializer,
    EventUpdateSerializer,
    EventStatsSerializer,
    EventCategorySerializer,
    EventCategoryListSerializer,
    VenueSerializer,
    VenueListSerializer,
    VenueStatsSerializer,
    SetlistSerializer,
    SetlistCreateSerializer,
    SetlistSongSerializer,
    ActivitySerializer,
    ActivityListSerializer,
    ActivityCreateSerializer,
    ActivityTypeSerializer,
    ActivityTypeListSerializer,
)
from .filters import ActivityFilter


class EventViewSet(BaseViewSet):
    """
    ViewSet para gestión de eventos.

    Endpoints:
        - GET    /api/events/                     - Listar eventos
        - POST   /api/events/                     - Crear evento
        - GET    /api/events/{uuid}/              - Detalle de evento
        - PUT    /api/events/{uuid}/              - Actualizar evento
        - PATCH  /api/events/{uuid}/              - Actualización parcial
        - DELETE /api/events/{uuid}/              - Eliminar evento
        - POST   /api/events/{uuid}/confirm/      - Confirmar evento
        - POST   /api/events/{uuid}/cancel/       - Cancelar evento
        - POST   /api/events/{uuid}/complete/     - Completar evento
        - GET    /api/events/{uuid}/stats/        - Estadísticas del evento
        - GET    /api/events/upcoming/            - Eventos próximos
        - GET    /api/events/past/                - Eventos pasados
        - GET    /api/events/today/               - Eventos de hoy
        - GET    /api/events/stats/               - Estadísticas generales

    Permisos:
        - List/Retrieve: Miembros del tour
        - Create/Update/Delete: Admin del tour
    """

    queryset = Event.objects.select_related(
        'tour', 'category', 'venue'
    ).prefetch_related(
        'setlists', 'activities'
    ).all()

    permission_classes = [IsAuthenticated]
    lookup_field = 'uuid'

    def get_serializer_class(self):
        """Retorna el serializer apropiado según la acción."""
        if self.action == 'list':
            return EventListSerializer
        elif self.action == 'create':
            return EventCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return EventUpdateSerializer
        elif self.action == 'stats':
            return EventStatsSerializer
        return EventSerializer

    def get_queryset(self):
        """Filtra eventos según permisos del usuario."""
        queryset = super().get_queryset()

        # Filtrar solo tours donde el usuario es miembro
        if not self.request.user.is_staff:
            queryset = queryset.filter(
                tour__members__user=self.request.user
            )

        return queryset

    @action(detail=True, methods=['post'])
    def confirm(self, request, uuid=None):
        """
        Confirma un evento programado.

        Cambia el estado a 'confirmed'.

        Returns:
            Response: Evento confirmado
        """
        event = self.get_object()

        if event.status not in ['draft', 'scheduled']:
            return Response(
                {'error': 'Solo se pueden confirmar eventos en borrador o programados'},
                status=status.HTTP_400_BAD_REQUEST
            )

        event.status = 'confirmed'
        event.save(update_fields=['status'])

        serializer = self.get_serializer(event)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def cancel(self, request, uuid=None):
        """
        Cancela un evento.

        Cambia el estado a 'cancelled'.

        Body:
            {
                "reason": "Razón de cancelación"
            }

        Returns:
            Response: Evento cancelado
        """
        event = self.get_object()

        if not event.can_be_cancelled():
            return Response(
                {'error': 'Este evento no puede ser cancelado'},
                status=status.HTTP_400_BAD_REQUEST
            )

        reason = request.data.get('reason', '')

        event.status = 'cancelled'

        if reason:
            event.notes = f"{event.notes}\n\nCancelado: {reason}" if event.notes else f"Cancelado: {reason}"

        event.save(update_fields=['status', 'notes'])

        serializer = self.get_serializer(event)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def complete(self, request, uuid=None):
        """
        Marca un evento como completado.

        Cambia el estado a 'completed' y opcionalmente registra asistencia.

        Body:
            {
                "actual_attendance": 5000
            }

        Returns:
            Response: Evento completado
        """
        event = self.get_object()

        if not event.can_be_completed():
            return Response(
                {'error': 'Este evento no puede ser completado'},
                status=status.HTTP_400_BAD_REQUEST
            )

        actual_attendance = request.data.get('actual_attendance')

        event.status = 'completed'

        if actual_attendance:
            event.actual_attendance = actual_attendance

        event.save(update_fields=['status', 'actual_attendance'])

        serializer = self.get_serializer(event)
        return Response(serializer.data)

    @action(detail=True, methods=['get'])
    def stats(self, request, uuid=None):
        """
        Obtiene estadísticas de un evento específico.

        Returns:
            Response: Estadísticas del evento
        """
        event = self.get_object()

        stats = {
            'event': EventSerializer(event).data,
            'setlists_count': event.setlists.count(),
            'flights_count': event.flights.count(),
            'total_setlist_songs': sum(
                s.get_total_songs() for s in event.setlists.all()
            ),
            'venue_capacity': event.venue.capacity,
            'attendance_percentage': (
                (event.actual_attendance / event.venue.capacity * 100)
                if event.actual_attendance and event.venue.capacity
                else None
            ),
            'is_sold_out': event.is_sold_out,
            'days_until_event': event.days_until(),
        }

        return Response(stats)

    @action(detail=False, methods=['get'])
    def upcoming(self, request):
        """
        Lista eventos próximos (futuros).

        Query params:
            - limit: Número máximo de eventos (default: 10)

        Returns:
            Response: Lista de eventos próximos
        """
        limit = int(request.query_params.get('limit', 10))

        events = self.get_queryset().filter(
            date__gte=timezone.now(),
            status__in=['scheduled', 'confirmed']
        ).order_by('date')[:limit]

        serializer = EventListSerializer(events, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def past(self, request):
        """
        Lista eventos pasados.

        Query params:
            - limit: Número máximo de eventos (default: 10)

        Returns:
            Response: Lista de eventos pasados
        """
        limit = int(request.query_params.get('limit', 10))

        events = self.get_queryset().filter(
            date__lt=timezone.now()
        ).order_by('-date')[:limit]

        serializer = EventListSerializer(events, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def today(self, request):
        """
        Lista eventos de hoy.

        Returns:
            Response: Lista de eventos de hoy
        """
        today = timezone.now().date()

        events = self.get_queryset().filter(
            date__date=today
        ).order_by('date')

        serializer = EventListSerializer(events, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def stats(self, request):
        """
        Obtiene estadísticas generales de eventos.

        Returns:
            Response: Estadísticas generales
        """
        queryset = self.get_queryset()

        # Contar eventos por estado
        events_by_status = {}
        for choice in Event.STATUS_CHOICES:
            count = queryset.filter(status=choice[0]).count()
            events_by_status[choice[1]] = count

        # Contar eventos por categoría
        events_by_category = {}
        categories = EventCategory.objects.all()
        for category in categories:
            count = queryset.filter(category=category).count()
            if count > 0:
                events_by_category[category.name] = count

        # Contar eventos por país
        events_by_country = {}
        countries = queryset.values_list('venue__country', flat=True).distinct()
        for country in countries:
            if country:
                count = queryset.filter(venue__country=country).count()
                events_by_country[country] = count

        # Calcular asistencia
        events_with_attendance = queryset.filter(
            actual_attendance__isnull=False
        )

        stats = {
            'total_events': queryset.count(),
            'upcoming_events': queryset.filter(
                date__gte=timezone.now(),
                status__in=['scheduled', 'confirmed']
            ).count(),
            'past_events': queryset.filter(
                date__lt=timezone.now()
            ).count(),
            'cancelled_events': queryset.filter(status='cancelled').count(),
            'total_attendance': events_with_attendance.aggregate(
                total=Count('actual_attendance')
            )['total'] or 0,
            'average_attendance': events_with_attendance.aggregate(
                avg=Avg('actual_attendance')
            )['avg'] or 0,
            'sold_out_events': queryset.filter(is_sold_out=True).count(),
            'events_by_status': events_by_status,
            'events_by_category': events_by_category,
            'events_by_country': events_by_country,
        }

        serializer = EventStatsSerializer(stats)
        return Response(serializer.data)


class EventCategoryViewSet(BaseViewSet):
    """
    ViewSet para categorías de eventos.

    Endpoints:
        - GET    /api/events/categories/         - Listar categorías
        - POST   /api/events/categories/         - Crear categoría
        - GET    /api/events/categories/{uuid}/  - Detalle de categoría
        - PUT    /api/events/categories/{uuid}/  - Actualizar categoría
        - DELETE /api/events/categories/{uuid}/  - Eliminar categoría
    """

    queryset = EventCategory.objects.all()
    serializer_class = EventCategorySerializer
    permission_classes = [IsAuthenticated]
    lookup_field = 'uuid'

    def get_serializer_class(self):
        """Retorna el serializer apropiado."""
        if self.action == 'list':
            return EventCategoryListSerializer
        return EventCategorySerializer


class VenueViewSet(BaseViewSet):
    """
    ViewSet para venues (lugares de eventos).

    Endpoints:
        - GET    /api/events/venues/             - Listar venues
        - POST   /api/events/venues/             - Crear venue
        - GET    /api/events/venues/{uuid}/      - Detalle de venue
        - PUT    /api/events/venues/{uuid}/      - Actualizar venue
        - DELETE /api/events/venues/{uuid}/      - Eliminar venue
        - GET    /api/events/venues/stats/       - Estadísticas de venues
        - GET    /api/events/venues/{uuid}/events/ - Eventos en un venue
    """

    queryset = Venue.objects.all()
    permission_classes = [IsAuthenticated]
    lookup_field = 'uuid'

    def get_serializer_class(self):
        """Retorna el serializer apropiado."""
        if self.action == 'list':
            return VenueListSerializer
        elif self.action == 'stats':
            return VenueStatsSerializer
        return VenueSerializer

    @action(detail=False, methods=['get'])
    def stats(self, request):
        """
        Obtiene estadísticas de venues.

        Returns:
            Response: Estadísticas de venues
        """
        queryset = self.get_queryset()

        # Contar venues por tipo
        venues_by_type = {}
        for choice in Venue.VENUE_TYPES:
            count = queryset.filter(venue_type=choice[0]).count()
            if count > 0:
                venues_by_type[choice[1]] = count

        # Contar venues por país
        venues_by_country = {}
        countries = queryset.values_list('country', flat=True).distinct()
        for country in countries:
            if country:
                count = queryset.filter(country=country).count()
                venues_by_country[country] = count

        # Venues más usados
        most_used_venues = queryset.annotate(
            event_count=Count('events')
        ).filter(
            event_count__gt=0
        ).order_by('-event_count')[:10]

        most_used_data = [
            {
                'uuid': venue.uuid,
                'name': venue.name,
                'city': venue.city,
                'country': venue.country,
                'event_count': venue.event_count
            }
            for venue in most_used_venues
        ]

        stats = {
            'total_venues': queryset.count(),
            'venues_by_type': venues_by_type,
            'venues_by_country': venues_by_country,
            'most_used_venues': most_used_data,
        }

        serializer = VenueStatsSerializer(stats)
        return Response(serializer.data)

    @action(detail=True, methods=['get'])
    def events(self, request, uuid=None):
        """
        Lista eventos en un venue específico.

        Query params:
            - upcoming: Solo eventos futuros (true/false)

        Returns:
            Response: Lista de eventos
        """
        venue = self.get_object()
        events = venue.events.all()

        # Filtrar solo próximos si se especifica
        if request.query_params.get('upcoming') == 'true':
            events = events.filter(date__gte=timezone.now())

        events = events.order_by('date')

        serializer = EventListSerializer(events, many=True)
        return Response(serializer.data)


class ActivityTypeViewSet(BaseViewSet):
    """
    ViewSet para tipos de actividad.

    Endpoints:
        - GET    /api/events/activity-types/            - Listar tipos
        - POST   /api/events/activity-types/            - Crear tipo personalizado
        - GET    /api/events/activity-types/{uuid}/     - Detalle de tipo
        - PUT    /api/events/activity-types/{uuid}/     - Actualizar tipo
        - DELETE /api/events/activity-types/{uuid}/     - Eliminar tipo (solo custom)
        - GET    /api/events/activity-types/by-category/ - Agrupar por categoría
    """

    queryset = ActivityType.objects.all()
    permission_classes = [IsAuthenticated]
    lookup_field = 'uuid'

    def get_serializer_class(self):
        """Retorna el serializer apropiado."""
        if self.action == 'list':
            return ActivityTypeListSerializer
        return ActivityTypeSerializer

    def get_queryset(self):
        """Retorna tipos del usuario y tipos del sistema."""
        queryset = super().get_queryset()

        # Retornar tipos del sistema (user=null) y tipos propios del usuario
        return queryset.filter(
            Q(user__isnull=True) | Q(user=self.request.user)
        )

    def perform_create(self, serializer):
        """Asigna el usuario al crear un tipo personalizado."""
        serializer.save(user=self.request.user, is_system=False)

    def perform_destroy(self, instance):
        """Impide eliminar tipos del sistema."""
        if instance.is_system:
            raise serializers.ValidationError(
                'No se pueden eliminar tipos del sistema.'
            )
        super().perform_destroy(instance)

    @action(detail=False, methods=['get'])
    def by_category(self, request):
        """
        Agrupa tipos de actividad por categoría.

        Returns:
            Response: Tipos agrupados por categoría
        """
        types = self.get_queryset().order_by('category', 'display_order', 'name')

        result = {}
        for category_code, category_name in ActivityType.CATEGORY_CHOICES:
            category_types = types.filter(category=category_code)
            result[category_code] = {
                'name': category_name,
                'types': ActivityTypeListSerializer(category_types, many=True).data
            }

        return Response(result)


class ActivityViewSet(BaseViewSet):
    """
    ViewSet para actividades.

    Endpoints:
        - GET    /api/events/activities/            - Listar actividades
        - POST   /api/events/activities/            - Crear actividad
        - GET    /api/events/activities/{uuid}/     - Detalle de actividad
        - PUT    /api/events/activities/{uuid}/     - Actualizar actividad
        - DELETE /api/events/activities/{uuid}/     - Eliminar actividad
        - GET    /api/events/activities/upcoming/   - Actividades próximas
        - GET    /api/events/activities/by-date/    - Agrupar por fecha
        - POST   /api/events/activities/{uuid}/complete/ - Marcar completada
        - POST   /api/events/activities/{uuid}/cancel/   - Cancelar actividad
    """

    queryset = Activity.objects.select_related(
        'activity_type', 'event', 'tour', 'venue'
    ).all()
    permission_classes = [IsAuthenticated]
    lookup_field = 'uuid'
    filterset_class = ActivityFilter

    def get_serializer_class(self):
        """Retorna el serializer apropiado."""
        if self.action == 'list':
            return ActivityListSerializer
        elif self.action == 'create':
            return ActivityCreateSerializer
        return ActivitySerializer

    def get_queryset(self):
        """Filtra actividades según permisos del usuario."""
        queryset = super().get_queryset()

        # Filtrar solo tours donde el usuario es miembro
        if not self.request.user.is_staff:
            queryset = queryset.filter(
                tour__members__user=self.request.user
            )

        return queryset

    @action(detail=False, methods=['get'])
    def upcoming(self, request):
        """
        Lista actividades próximas (futuras).

        Query params:
            - limit: Número máximo de actividades (default: 10)
            - category: Filtrar por categoría

        Returns:
            Response: Lista de actividades próximas
        """
        limit = int(request.query_params.get('limit', 10))
        category = request.query_params.get('category')

        activities = self.get_queryset().filter(
            scheduled_at__gte=timezone.now()
        )

        if category:
            activities = activities.filter(activity_type__category=category)

        activities = activities.order_by('scheduled_at')[:limit]

        serializer = ActivityListSerializer(activities, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def by_date(self, request):
        """
        Agrupa actividades por fecha.

        Query params:
            - start_date: Fecha de inicio (YYYY-MM-DD)
            - end_date: Fecha de fin (YYYY-MM-DD)

        Returns:
            Response: Actividades agrupadas por fecha
        """
        from datetime import datetime, timedelta
        from collections import defaultdict

        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')

        activities = self.get_queryset()

        if start_date:
            activities = activities.filter(
                scheduled_at__date__gte=datetime.strptime(start_date, '%Y-%m-%d').date()
            )
        if end_date:
            activities = activities.filter(
                scheduled_at__date__lte=datetime.strptime(end_date, '%Y-%m-%d').date()
            )

        activities = activities.order_by('scheduled_at')

        # Agrupar por fecha
        result = defaultdict(list)
        for activity in activities:
            date_key = activity.scheduled_at.date().isoformat()
            result[date_key].append(ActivityListSerializer(activity).data)

        return Response(dict(result))

    @action(detail=True, methods=['post'])
    def complete(self, request, uuid=None):
        """
        Marca una actividad como completada.

        Returns:
            Response: Actividad actualizada
        """
        activity = self.get_object()

        if activity.status == 'completed':
            return Response(
                {'error': 'La actividad ya está completada'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if activity.status == 'cancelled':
            return Response(
                {'error': 'No se puede completar una actividad cancelada'},
                status=status.HTTP_400_BAD_REQUEST
            )

        activity.status = 'completed'
        activity.save()

        serializer = self.get_serializer(activity)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def cancel(self, request, uuid=None):
        """
        Cancela una actividad.

        Body:
            {
                "reason": "Razón de la cancelación (opcional)"
            }

        Returns:
            Response: Actividad actualizada
        """
        activity = self.get_object()

        if activity.status == 'cancelled':
            return Response(
                {'error': 'La actividad ya está cancelada'},
                status=status.HTTP_400_BAD_REQUEST
            )

        if activity.status == 'completed':
            return Response(
                {'error': 'No se puede cancelar una actividad completada'},
                status=status.HTTP_400_BAD_REQUEST
            )

        activity.status = 'cancelled'

        # Guardar razón en notas si se proporciona
        reason = request.data.get('reason')
        if reason:
            activity.notes = f"{activity.notes}\n\n[Cancelación]: {reason}".strip()

        activity.save()

        serializer = self.get_serializer(activity)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def update_status(self, request, uuid=None):
        """
        Actualiza el estado de una actividad.

        Body:
            {
                "status": "in_progress"
            }

        Returns:
            Response: Actividad actualizada
        """
        activity = self.get_object()
        new_status = request.data.get('status')

        valid_statuses = [s[0] for s in Activity.STATUS_CHOICES]
        if new_status not in valid_statuses:
            return Response(
                {'error': f'Estado inválido. Opciones: {valid_statuses}'},
                status=status.HTTP_400_BAD_REQUEST
            )

        activity.status = new_status
        activity.save()

        serializer = self.get_serializer(activity)
        return Response(serializer.data)


# =============================================================================
# DEPRECATED: FlightViewSet
# =============================================================================
# Usar ActivityViewSet con activity_type_code='flight' en su lugar.
# class FlightViewSet(BaseViewSet):
#     """DEPRECATED: Usar ActivityViewSet."""
#     pass


class SetlistViewSet(BaseViewSet):
    """
    ViewSet para setlists.

    Endpoints:
        - GET    /api/events/setlists/           - Listar setlists
        - POST   /api/events/setlists/           - Crear setlist
        - GET    /api/events/setlists/{uuid}/    - Detalle de setlist
        - PUT    /api/events/setlists/{uuid}/    - Actualizar setlist
        - DELETE /api/events/setlists/{uuid}/    - Eliminar setlist
        - POST   /api/events/setlists/{uuid}/add-song/   - Añadir canción
        - DELETE /api/events/setlists/{uuid}/remove-song/{song_id}/ - Eliminar canción
        - POST   /api/events/setlists/{uuid}/reorder/ - Reordenar canciones
    """

    queryset = Setlist.objects.select_related('event').prefetch_related('songs').all()
    permission_classes = [IsAuthenticated]
    lookup_field = 'uuid'

    def get_serializer_class(self):
        """Retorna el serializer apropiado."""
        if self.action == 'create':
            return SetlistCreateSerializer
        return SetlistSerializer

    def get_queryset(self):
        """Filtra setlists según permisos del usuario."""
        queryset = super().get_queryset()

        # Filtrar solo eventos de tours donde el usuario es miembro
        if not self.request.user.is_staff:
            queryset = queryset.filter(
                event__tour__members__user=self.request.user
            )

        return queryset

    @action(detail=True, methods=['post'])
    def add_song(self, request, uuid=None):
        """
        Añade una canción al setlist.

        Body:
            {
                "song_title": "Song Name",
                "artist": "Artist Name",
                "duration_minutes": 4,
                "is_cover": false
            }

        Returns:
            Response: Canción añadida
        """
        setlist = self.get_object()

        # Obtener el siguiente orden
        last_order = setlist.songs.order_by('-order').first()
        next_order = (last_order.order + 1) if last_order else 1

        song_data = request.data.copy()
        song_data['order'] = next_order

        song_serializer = SetlistSongSerializer(data=song_data)
        song_serializer.is_valid(raise_exception=True)

        song = SetlistSong.objects.create(setlist=setlist, **song_serializer.validated_data)

        return Response(
            SetlistSongSerializer(song).data,
            status=status.HTTP_201_CREATED
        )

    @action(detail=True, methods=['delete'], url_path='remove-song/(?P<song_id>[0-9]+)')
    def remove_song(self, request, uuid=None, song_id=None):
        """
        Elimina una canción del setlist.

        Returns:
            Response: Confirmación de eliminación
        """
        setlist = self.get_object()

        try:
            song = setlist.songs.get(id=song_id)
            song.delete()

            # Reordenar canciones restantes
            songs = setlist.songs.order_by('order')
            for index, song in enumerate(songs, start=1):
                if song.order != index:
                    song.order = index
                    song.save(update_fields=['order'])

            return Response(status=status.HTTP_204_NO_CONTENT)

        except SetlistSong.DoesNotExist:
            return Response(
                {'error': 'Canción no encontrada'},
                status=status.HTTP_404_NOT_FOUND
            )

    @action(detail=True, methods=['post'])
    def reorder(self, request, uuid=None):
        """
        Reordena las canciones del setlist.

        Body:
            {
                "song_orders": [
                    {"song_id": 1, "order": 1},
                    {"song_id": 3, "order": 2},
                    {"song_id": 2, "order": 3}
                ]
            }

        Returns:
            Response: Setlist actualizado
        """
        setlist = self.get_object()
        song_orders = request.data.get('song_orders', [])

        if not song_orders:
            return Response(
                {'error': 'Se requiere song_orders'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Actualizar órdenes
        for item in song_orders:
            song_id = item.get('song_id')
            new_order = item.get('order')

            try:
                song = setlist.songs.get(id=song_id)
                song.order = new_order
                song.save(update_fields=['order'])
            except SetlistSong.DoesNotExist:
                continue

        serializer = self.get_serializer(setlist)
        return Response(serializer.data)
