"""
Filtros para el módulo de Eventos.

Define filtros avanzados para búsqueda y filtrado de eventos, venues y actividades.
"""

import django_filters
from django.db.models import Q
from .models import Event, Venue, EventCategory, Activity, ActivityType


class EventFilter(django_filters.FilterSet):
    """
    Filtro para eventos.

    Permite filtrar eventos por múltiples criterios.

    Ejemplo de uso:
        GET /api/events/?status=confirmed&city=New York&date_after=2024-01-01
    """

    # Búsqueda de texto
    search = django_filters.CharFilter(
        method='filter_search',
        label='Búsqueda',
        help_text='Busca en título, descripción y notas'
    )

    # Filtros de fecha
    date_after = django_filters.DateTimeFilter(
        field_name='date',
        lookup_expr='gte',
        label='Fecha desde',
        help_text='Eventos después de esta fecha'
    )

    date_before = django_filters.DateTimeFilter(
        field_name='date',
        lookup_expr='lte',
        label='Fecha hasta',
        help_text='Eventos antes de esta fecha'
    )

    # Filtros de estado
    status = django_filters.MultipleChoiceFilter(
        choices=Event.STATUS_CHOICES,
        label='Estado',
        help_text='Filtra por estado (puede ser múltiple)'
    )

    # Filtros geográficos
    city = django_filters.CharFilter(
        field_name='venue__city',
        lookup_expr='iexact',
        label='Ciudad',
        help_text='Ciudad del venue'
    )

    country = django_filters.CharFilter(
        field_name='venue__country',
        lookup_expr='iexact',
        label='País',
        help_text='País del venue'
    )

    venue = django_filters.UUIDFilter(
        field_name='venue__uuid',
        label='Venue UUID',
        help_text='UUID del venue'
    )

    # Filtros de categoría
    category = django_filters.UUIDFilter(
        field_name='category__uuid',
        label='Categoría UUID',
        help_text='UUID de la categoría'
    )

    category_slug = django_filters.CharFilter(
        field_name='category__slug',
        lookup_expr='iexact',
        label='Categoría Slug',
        help_text='Slug de la categoría'
    )

    # Filtros de tour
    tour = django_filters.UUIDFilter(
        field_name='tour__uuid',
        label='Tour UUID',
        help_text='UUID del tour'
    )

    # Filtros booleanos
    is_featured = django_filters.BooleanFilter(
        field_name='is_featured',
        label='Destacado',
        help_text='Solo eventos destacados'
    )

    is_sold_out = django_filters.BooleanFilter(
        field_name='is_sold_out',
        label='Agotado',
        help_text='Solo eventos agotados'
    )

    # Filtros de rango
    min_capacity = django_filters.NumberFilter(
        field_name='venue__capacity',
        lookup_expr='gte',
        label='Capacidad mínima',
        help_text='Capacidad mínima del venue'
    )

    max_capacity = django_filters.NumberFilter(
        field_name='venue__capacity',
        lookup_expr='lte',
        label='Capacidad máxima',
        help_text='Capacidad máxima del venue'
    )

    # Filtros especiales
    upcoming = django_filters.BooleanFilter(
        method='filter_upcoming',
        label='Próximos',
        help_text='Solo eventos futuros'
    )

    past = django_filters.BooleanFilter(
        method='filter_past',
        label='Pasados',
        help_text='Solo eventos pasados'
    )

    has_setlist = django_filters.BooleanFilter(
        method='filter_has_setlist',
        label='Con Setlist',
        help_text='Solo eventos con setlist'
    )

    has_flights = django_filters.BooleanFilter(
        method='filter_has_flights',
        label='Con Vuelos',
        help_text='Solo eventos con vuelos asociados'
    )

    class Meta:
        model = Event
        fields = [
            'search',
            'status',
            'date_after',
            'date_before',
            'city',
            'country',
            'venue',
            'category',
            'category_slug',
            'tour',
            'is_featured',
            'is_sold_out',
            'min_capacity',
            'max_capacity',
            'upcoming',
            'past',
            'has_setlist',
            'has_flights',
        ]

    def filter_search(self, queryset, name, value):
        """Búsqueda de texto en múltiples campos."""
        return queryset.filter(
            Q(title__icontains=value) |
            Q(description__icontains=value) |
            Q(notes__icontains=value) |
            Q(venue__name__icontains=value) |
            Q(venue__city__icontains=value)
        )

    def filter_upcoming(self, queryset, name, value):
        """Filtra eventos próximos (futuros)."""
        from django.utils import timezone
        if value:
            return queryset.filter(date__gte=timezone.now())
        return queryset

    def filter_past(self, queryset, name, value):
        """Filtra eventos pasados."""
        from django.utils import timezone
        if value:
            return queryset.filter(date__lt=timezone.now())
        return queryset

    def filter_has_setlist(self, queryset, name, value):
        """Filtra eventos con setlist."""
        if value:
            return queryset.filter(setlists__isnull=False).distinct()
        else:
            return queryset.filter(setlists__isnull=True)

    def filter_has_flights(self, queryset, name, value):
        """Filtra eventos con vuelos."""
        if value:
            return queryset.filter(flights__isnull=False).distinct()
        else:
            return queryset.filter(flights__isnull=True)


class VenueFilter(django_filters.FilterSet):
    """
    Filtro para venues.

    Permite filtrar venues por múltiples criterios.

    Ejemplo de uso:
        GET /api/events/venues/?country=USA&venue_type=stadium&min_capacity=10000
    """

    # Búsqueda de texto
    search = django_filters.CharFilter(
        method='filter_search',
        label='Búsqueda',
        help_text='Busca en nombre, ciudad y dirección'
    )

    # Filtros geográficos
    city = django_filters.CharFilter(
        lookup_expr='iexact',
        label='Ciudad'
    )

    country = django_filters.CharFilter(
        lookup_expr='iexact',
        label='País'
    )

    state = django_filters.CharFilter(
        lookup_expr='iexact',
        label='Estado/Provincia'
    )

    # Filtro de tipo
    venue_type = django_filters.MultipleChoiceFilter(
        choices=Venue.VENUE_TYPES,
        label='Tipo de Venue'
    )

    # Filtros de capacidad
    min_capacity = django_filters.NumberFilter(
        field_name='capacity',
        lookup_expr='gte',
        label='Capacidad mínima'
    )

    max_capacity = django_filters.NumberFilter(
        field_name='capacity',
        lookup_expr='lte',
        label='Capacidad máxima'
    )

    # Filtros booleanos
    is_verified = django_filters.BooleanFilter(
        label='Verificado'
    )

    has_coordinates = django_filters.BooleanFilter(
        method='filter_has_coordinates',
        label='Con Coordenadas',
        help_text='Solo venues con geolocalización'
    )

    has_events = django_filters.BooleanFilter(
        method='filter_has_events',
        label='Con Eventos',
        help_text='Solo venues con eventos'
    )

    class Meta:
        model = Venue
        fields = [
            'search',
            'city',
            'country',
            'state',
            'venue_type',
            'min_capacity',
            'max_capacity',
            'is_verified',
            'has_coordinates',
            'has_events',
        ]

    def filter_search(self, queryset, name, value):
        """Búsqueda de texto en múltiples campos."""
        return queryset.filter(
            Q(name__icontains=value) |
            Q(city__icontains=value) |
            Q(address__icontains=value) |
            Q(country__icontains=value)
        )

    def filter_has_coordinates(self, queryset, name, value):
        """Filtra venues con coordenadas."""
        if value:
            return queryset.filter(
                latitude__isnull=False,
                longitude__isnull=False
            )
        else:
            return queryset.filter(
                Q(latitude__isnull=True) | Q(longitude__isnull=True)
            )

    def filter_has_events(self, queryset, name, value):
        """Filtra venues con eventos."""
        if value:
            return queryset.filter(events__isnull=False).distinct()
        else:
            return queryset.filter(events__isnull=True)


class ActivityFilter(django_filters.FilterSet):
    """
    Filtro para actividades.

    Permite filtrar actividades por múltiples criterios.

    Ejemplo de uso:
        GET /api/events/activities/?status=confirmed&category=logistics&scheduled_after=2024-01-01
    """

    # Búsqueda de texto
    search = django_filters.CharFilter(
        method='filter_search',
        label='Búsqueda',
        help_text='Busca en título, descripción, ubicación y notas'
    )

    # Filtros de fechas
    scheduled_after = django_filters.DateTimeFilter(
        field_name='scheduled_at',
        lookup_expr='gte',
        label='Desde fecha'
    )

    scheduled_before = django_filters.DateTimeFilter(
        field_name='scheduled_at',
        lookup_expr='lte',
        label='Hasta fecha'
    )

    # Filtros de estado
    status = django_filters.MultipleChoiceFilter(
        choices=Activity.STATUS_CHOICES,
        label='Estado'
    )

    # Filtros de prioridad
    priority = django_filters.MultipleChoiceFilter(
        choices=Activity.PRIORITY_CHOICES,
        label='Prioridad'
    )

    # Filtros de tipo y categoría
    activity_type = django_filters.UUIDFilter(
        field_name='activity_type__uuid',
        label='Tipo de Actividad UUID'
    )

    activity_type_code = django_filters.CharFilter(
        field_name='activity_type__code',
        lookup_expr='iexact',
        label='Código de Tipo'
    )

    category = django_filters.ChoiceFilter(
        field_name='activity_type__category',
        choices=ActivityType.CATEGORY_CHOICES,
        label='Categoría'
    )

    # Filtros de tour y evento
    tour = django_filters.UUIDFilter(
        field_name='tour__uuid',
        label='Tour UUID'
    )

    event = django_filters.UUIDFilter(
        field_name='event__uuid',
        label='Evento UUID'
    )

    venue = django_filters.UUIDFilter(
        field_name='venue__uuid',
        label='Venue UUID'
    )

    # Filtros especiales
    upcoming = django_filters.BooleanFilter(
        method='filter_upcoming',
        label='Próximos',
        help_text='Solo actividades futuras'
    )

    past = django_filters.BooleanFilter(
        method='filter_past',
        label='Pasados',
        help_text='Solo actividades pasadas'
    )

    has_destination = django_filters.BooleanFilter(
        field_name='activity_type__has_destination',
        label='Con destino',
        help_text='Actividades con destino (vuelos, transporte)'
    )

    all_day = django_filters.BooleanFilter(
        field_name='all_day',
        label='Todo el día'
    )

    class Meta:
        model = Activity
        fields = [
            'search',
            'status',
            'priority',
            'scheduled_after',
            'scheduled_before',
            'activity_type',
            'activity_type_code',
            'category',
            'tour',
            'event',
            'venue',
            'upcoming',
            'past',
            'has_destination',
            'all_day',
        ]

    def filter_search(self, queryset, name, value):
        """Búsqueda de texto en múltiples campos."""
        return queryset.filter(
            Q(title__icontains=value) |
            Q(description__icontains=value) |
            Q(location_name__icontains=value) |
            Q(destination_name__icontains=value) |
            Q(notes__icontains=value)
        )

    def filter_upcoming(self, queryset, name, value):
        """Filtra actividades próximas (futuras)."""
        from django.utils import timezone
        if value:
            return queryset.filter(scheduled_at__gte=timezone.now())
        return queryset

    def filter_past(self, queryset, name, value):
        """Filtra actividades pasadas."""
        from django.utils import timezone
        if value:
            return queryset.filter(scheduled_at__lt=timezone.now())
        return queryset


# =============================================================================
# DEPRECATED: FlightFilter
# =============================================================================
# Usar ActivityFilter con activity_type_code='flight' en su lugar.
# class FlightFilter(django_filters.FilterSet):
#     """DEPRECATED: Usar ActivityFilter."""
#     pass
