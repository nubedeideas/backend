"""
Filters personalizados para Tours usando django-filter.
"""

import django_filters
from django.db.models import Q
from .models import Tour, TourMember


class TourFilter(django_filters.FilterSet):
    """
    Filtro personalizado para Tours.

    Permite filtrar por:
        - status: Estado del tour
        - start_date: Fecha de inicio (rango)
        - end_date: Fecha de fin (rango)
        - artist_name: Nombre del artista (búsqueda parcial)
        - has_spotify: Si tiene integración con Spotify
        - owner: Owner del tour
        - search: Búsqueda en múltiples campos
    """

    # Filtros de fecha con rango
    start_date_after = django_filters.DateFilter(
        field_name='start_date',
        lookup_expr='gte',
        label='Fecha inicio (desde)'
    )
    start_date_before = django_filters.DateFilter(
        field_name='start_date',
        lookup_expr='lte',
        label='Fecha inicio (hasta)'
    )
    end_date_after = django_filters.DateFilter(
        field_name='end_date',
        lookup_expr='gte',
        label='Fecha fin (desde)'
    )
    end_date_before = django_filters.DateFilter(
        field_name='end_date',
        lookup_expr='lte',
        label='Fecha fin (hasta)'
    )

    # Búsqueda parcial en artist_name
    artist_name = django_filters.CharFilter(
        field_name='artist_name',
        lookup_expr='icontains',
        label='Artista'
    )

    # Búsqueda parcial en name
    name = django_filters.CharFilter(
        field_name='name',
        lookup_expr='icontains',
        label='Nombre del tour'
    )

    # Filtro booleano para Spotify
    has_spotify = django_filters.BooleanFilter(
        method='filter_has_spotify',
        label='Tiene integración con Spotify'
    )

    # Filtro booleano para Google Sheet
    has_google_sheet = django_filters.BooleanFilter(
        method='filter_has_google_sheet',
        label='Tiene Google Sheet'
    )

    # Búsqueda general en múltiples campos
    search = django_filters.CharFilter(
        method='filter_search',
        label='Búsqueda general'
    )

    # Filtro de tours activos/pasados/futuros
    time_period = django_filters.ChoiceFilter(
        method='filter_time_period',
        choices=[
            ('past', 'Pasados'),
            ('current', 'Actuales'),
            ('upcoming', 'Próximos'),
        ],
        label='Período'
    )

    class Meta:
        model = Tour
        fields = {
            'status': ['exact'],
            'owner': ['exact'],
            'start_date': ['exact'],
            'end_date': ['exact'],
        }

    def filter_has_spotify(self, queryset, name, value):
        """
        Filtra tours con/sin integración Spotify.

        Args:
            queryset: QuerySet base
            name: Nombre del campo
            value: True/False

        Returns:
            QuerySet: Filtrado
        """
        if value:
            return queryset.exclude(spotify_artist_id__isnull=True).exclude(
                spotify_artist_id=''
            )
        else:
            return queryset.filter(
                Q(spotify_artist_id__isnull=True) | Q(spotify_artist_id='')
            )

    def filter_has_google_sheet(self, queryset, name, value):
        """
        Filtra tours con/sin Google Sheet.

        Args:
            queryset: QuerySet base
            name: Nombre del campo
            value: True/False

        Returns:
            QuerySet: Filtrado
        """
        if value:
            return queryset.exclude(google_sheet_id__isnull=True).exclude(
                google_sheet_id=''
            )
        else:
            return queryset.filter(
                Q(google_sheet_id__isnull=True) | Q(google_sheet_id='')
            )

    def filter_search(self, queryset, name, value):
        """
        Búsqueda en múltiples campos.

        Busca en:
            - name
            - artist_name
            - description
            - genre

        Args:
            queryset: QuerySet base
            name: Nombre del campo
            value: Texto a buscar

        Returns:
            QuerySet: Filtrado
        """
        return queryset.filter(
            Q(name__icontains=value) |
            Q(artist_name__icontains=value) |
            Q(description__icontains=value) |
            Q(genre__icontains=value)
        )

    def filter_time_period(self, queryset, name, value):
        """
        Filtra tours por período de tiempo.

        Args:
            queryset: QuerySet base
            name: Nombre del campo
            value: 'past', 'current', o 'upcoming'

        Returns:
            QuerySet: Filtrado
        """
        from django.utils import timezone

        today = timezone.now().date()

        if value == 'past':
            # Tours que ya terminaron
            return queryset.filter(end_date__lt=today)
        elif value == 'current':
            # Tours en curso
            return queryset.filter(start_date__lte=today, end_date__gte=today)
        elif value == 'upcoming':
            # Tours futuros
            return queryset.filter(start_date__gt=today)

        return queryset


class TourMemberFilter(django_filters.FilterSet):
    """
    Filtro personalizado para TourMembers.

    Permite filtrar por:
        - tour: Tour específico (por UUID)
        - user: Usuario específico
        - role: Rol del miembro
        - is_active: Miembros activos/inactivos
        - position: Posición/cargo (búsqueda parcial)
    """

    # Filtro por UUID del tour
    tour_uuid = django_filters.UUIDFilter(
        field_name='tour__uuid',
        label='Tour (UUID)'
    )

    # Filtro por email del usuario
    user_email = django_filters.CharFilter(
        field_name='user__email',
        lookup_expr='iexact',
        label='Email del usuario'
    )

    # Búsqueda parcial en position
    position = django_filters.CharFilter(
        field_name='position',
        lookup_expr='icontains',
        label='Posición/Cargo'
    )

    # Filtro de fecha de ingreso
    joined_after = django_filters.DateFilter(
        field_name='joined_at',
        lookup_expr='gte',
        label='Se unió después de'
    )
    joined_before = django_filters.DateFilter(
        field_name='joined_at',
        lookup_expr='lte',
        label='Se unió antes de'
    )

    class Meta:
        model = TourMember
        fields = {
            'tour': ['exact'],
            'user': ['exact'],
            'role': ['exact'],
            'is_active': ['exact'],
        }
