"""
Serializers para el módulo de Eventos de Giras.
"""

from rest_framework import serializers
from django.utils import timezone
from apps.core.serializers import BaseModelSerializer
from .models import (
    Event,
    EventCategory,
    Venue,
    Setlist,
    SetlistSong,
    ActivityType,
    Activity
)


class EventCategorySerializer(BaseModelSerializer):
    """
    Serializer para EventCategory.

    Para listar y mostrar categorías de eventos.
    """

    class Meta:
        model = EventCategory
        exclude = ['id', 'deleted_at', 'is_deleted']
        read_only_fields = ['uuid', 'created_at', 'updated_at', 'slug']


class EventCategoryListSerializer(serializers.ModelSerializer):
    """
    Serializer simplificado de categorías para listas.
    """

    class Meta:
        model = EventCategory
        fields = ['uuid', 'name', 'slug', 'icon', 'color']


class VenueSerializer(BaseModelSerializer):
    """
    Serializer para Venue.

    Para gestionar venues (lugares de eventos).
    """

    full_address = serializers.SerializerMethodField()
    coordinates = serializers.SerializerMethodField()
    total_events = serializers.SerializerMethodField()

    class Meta:
        model = Venue
        exclude = ['id', 'deleted_at', 'is_deleted']
        read_only_fields = ['uuid', 'created_at', 'updated_at', 'is_verified']

    def get_full_address(self, obj):
        """Retorna dirección completa formateada."""
        return obj.get_full_address()

    def get_coordinates(self, obj):
        """Retorna coordenadas como objeto."""
        coords = obj.get_coordinates()
        if coords:
            return {'lat': coords[0], 'lng': coords[1]}
        return None

    def get_total_events(self, obj):
        """Retorna total de eventos en este venue."""
        return obj.events.count()


class VenueListSerializer(serializers.ModelSerializer):
    """
    Serializer simplificado de venues para listas.
    """

    class Meta:
        model = Venue
        fields = [
            'uuid',
            'name',
            'venue_type',
            'capacity',
            'city',
            'country'
        ]


class SetlistSongSerializer(serializers.ModelSerializer):
    """
    Serializer para SetlistSong.

    Para gestionar canciones individuales en un setlist.
    """

    class Meta:
        model = SetlistSong
        fields = [
            'id',
            'song_title',
            'artist',
            'order',
            'duration_minutes',
            'notes',
            'is_cover',
            'created_at',
            'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class SetlistSerializer(BaseModelSerializer):
    """
    Serializer para Setlist.

    Para gestionar setlists de eventos.
    """

    songs = SetlistSongSerializer(many=True, read_only=True)
    total_songs = serializers.SerializerMethodField()
    total_duration = serializers.SerializerMethodField()
    event_title = serializers.CharField(source='event.title', read_only=True)

    class Meta:
        model = Setlist
        exclude = ['id', 'deleted_at', 'is_deleted']
        read_only_fields = ['uuid', 'created_at', 'updated_at']

    def get_total_songs(self, obj):
        """Retorna total de canciones."""
        return obj.get_total_songs()

    def get_total_duration(self, obj):
        """Retorna duración total en minutos."""
        return obj.get_total_duration()


class SetlistCreateSerializer(serializers.ModelSerializer):
    """
    Serializer para crear setlist con canciones.
    """

    songs = SetlistSongSerializer(many=True, required=False)

    class Meta:
        model = Setlist
        fields = [
            'event',
            'name',
            'type',
            'notes',
            'is_confirmed',
            'songs'
        ]

    def create(self, validated_data):
        """Crea setlist con canciones."""
        songs_data = validated_data.pop('songs', [])
        setlist = Setlist.objects.create(**validated_data)

        for song_data in songs_data:
            SetlistSong.objects.create(setlist=setlist, **song_data)

        return setlist


class ActivityTypeSerializer(BaseModelSerializer):
    """
    Serializer para ActivityType.

    Para gestionar tipos de actividad.
    """

    activity_count = serializers.SerializerMethodField()

    class Meta:
        model = ActivityType
        exclude = ['id', 'deleted_at', 'is_deleted']
        read_only_fields = ['uuid', 'created_at', 'updated_at']

    def get_activity_count(self, obj):
        """Retorna cantidad de actividades de este tipo."""
        return obj.activities.count()


class ActivityTypeListSerializer(serializers.ModelSerializer):
    """
    Serializer simplificado de tipos de actividad para listas.
    """

    class Meta:
        model = ActivityType
        fields = [
            'uuid',
            'code',
            'name',
            'category',
            'icon',
            'color',
            'has_destination',
            'has_duration'
        ]


class ActivitySerializer(BaseModelSerializer):
    """
    Serializer para Activity.

    Para gestionar actividades de un tour.
    """

    activity_type = ActivityTypeListSerializer(read_only=True)
    activity_type_id = serializers.UUIDField(
        write_only=True,
        source='activity_type.uuid',
        required=False
    )
    venue = VenueListSerializer(read_only=True)
    venue_id = serializers.UUIDField(
        write_only=True,
        source='venue.uuid',
        required=False
    )
    event_title = serializers.CharField(source='event.title', read_only=True)
    tour_name = serializers.CharField(source='tour.name', read_only=True)
    local_start_time = serializers.SerializerMethodField()
    local_end_time = serializers.SerializerMethodField()
    duration = serializers.SerializerMethodField()

    class Meta:
        model = Activity
        exclude = ['id', 'deleted_at', 'is_deleted']
        read_only_fields = ['uuid', 'created_at', 'updated_at']

    def get_local_start_time(self, obj):
        """Retorna hora local de inicio."""
        local_dt = obj.get_start_local()
        if local_dt:
            return local_dt.isoformat()
        return None

    def get_local_end_time(self, obj):
        """Retorna hora local de fin."""
        local_dt = obj.get_end_local()
        if local_dt:
            return local_dt.isoformat()
        return None

    def get_duration(self, obj):
        """Retorna duración de la actividad."""
        if obj.scheduled_at and obj.end_at:
            delta = obj.end_at - obj.scheduled_at
            hours = delta.seconds // 3600
            minutes = (delta.seconds % 3600) // 60
            if hours > 0:
                return f"{hours}h {minutes}m"
            return f"{minutes}m"
        return None


class ActivityListSerializer(serializers.ModelSerializer):
    """
    Serializer simplificado de actividades para listas.
    """

    activity_type_name = serializers.CharField(
        source='activity_type.name',
        read_only=True
    )
    activity_type_code = serializers.CharField(
        source='activity_type.code',
        read_only=True
    )
    activity_type_icon = serializers.CharField(
        source='activity_type.icon',
        read_only=True
    )
    activity_type_color = serializers.CharField(
        source='activity_type.color',
        read_only=True
    )
    category = serializers.CharField(
        source='activity_type.category',
        read_only=True
    )
    local_start_time = serializers.SerializerMethodField()

    class Meta:
        model = Activity
        fields = [
            'uuid',
            'title',
            'scheduled_at',
            'end_at',
            'timezone',
            'local_start_time',
            'status',
            'priority',
            'all_day',
            'location_name',
            'destination_name',
            'activity_type_name',
            'activity_type_code',
            'activity_type_icon',
            'activity_type_color',
            'category'
        ]

    def get_local_start_time(self, obj):
        """Retorna hora local de inicio."""
        local_dt = obj.get_start_local()
        if local_dt:
            return local_dt.isoformat()
        return None


class ActivityCreateSerializer(serializers.ModelSerializer):
    """
    Serializer para crear actividades.
    """

    class Meta:
        model = Activity
        fields = [
            'tour',
            'event',
            'venue',
            'activity_type',
            'title',
            'description',
            'scheduled_at',
            'end_at',
            'timezone',
            'all_day',
            'location_name',
            'location_address',
            'destination_name',
            'destination_address',
            'destination_timezone',
            'status',
            'priority',
            'cost',
            'currency',
            'external_id',
            'external_source',
            'metadata',
            'notes'
        ]

    def validate(self, attrs):
        """Validación de la actividad."""
        activity_type = attrs.get('activity_type')
        metadata = attrs.get('metadata', {})

        # Validar metadata contra el schema del tipo
        if activity_type and metadata:
            is_valid, errors = activity_type.validate_metadata(metadata)
            if not is_valid:
                raise serializers.ValidationError({
                    'metadata': errors
                })

        # Validar fechas
        scheduled_at = attrs.get('scheduled_at')
        end_at = attrs.get('end_at')
        if scheduled_at and end_at and end_at < scheduled_at:
            raise serializers.ValidationError({
                'end_at': 'La hora de fin debe ser posterior a la hora de inicio.'
            })

        return attrs


# =============================================================================
# DEPRECATED: Flight Serializers
# =============================================================================
# Usar ActivitySerializer con activity_type_code='flight' en su lugar.
# class FlightSerializer(BaseModelSerializer):
#     """DEPRECATED: Usar ActivitySerializer."""
#     pass
# class FlightListSerializer(serializers.ModelSerializer):
#     """DEPRECATED: Usar ActivityListSerializer."""
#     pass


class EventSerializer(BaseModelSerializer):
    """
    Serializer completo para Event.

    Para detalle de eventos con toda la información.
    """

    # Relaciones anidadas
    category = EventCategoryListSerializer(read_only=True)
    venue = VenueListSerializer(read_only=True)
    setlists = SetlistSerializer(many=True, read_only=True)
    activities = ActivityListSerializer(many=True, read_only=True)

    # IDs para escritura
    category_id = serializers.UUIDField(write_only=True, source='category.uuid')
    venue_id = serializers.UUIDField(write_only=True, source='venue.uuid')
    tour_id = serializers.UUIDField(write_only=True, source='tour.uuid')

    # Campos calculados
    is_past = serializers.SerializerMethodField()
    is_today = serializers.SerializerMethodField()
    is_upcoming = serializers.SerializerMethodField()
    days_until = serializers.SerializerMethodField()
    ticket_price_range = serializers.SerializerMethodField()
    tour_name = serializers.CharField(source='tour.name', read_only=True)

    class Meta:
        model = Event
        exclude = ['id', 'deleted_at', 'is_deleted', 'tour']
        read_only_fields = ['uuid', 'created_at', 'updated_at']

    def get_is_past(self, obj):
        """Indica si el evento ya pasó."""
        return obj.is_past()

    def get_is_today(self, obj):
        """Indica si el evento es hoy."""
        return obj.is_today()

    def get_is_upcoming(self, obj):
        """Indica si el evento es futuro."""
        return obj.is_upcoming()

    def get_days_until(self, obj):
        """Retorna días hasta el evento."""
        return obj.days_until()

    def get_ticket_price_range(self, obj):
        """Retorna rango de precios formateado."""
        return obj.get_ticket_price_range()

    def create(self, validated_data):
        """Crea evento resolviendo UUIDs."""
        # Resolver UUIDs a objetos
        category_uuid = validated_data.pop('category', {}).get('uuid')
        venue_uuid = validated_data.pop('venue', {}).get('uuid')
        tour_uuid = validated_data.pop('tour', {}).get('uuid')

        from apps.tours.models import Tour

        validated_data['category'] = EventCategory.objects.get(uuid=category_uuid)
        validated_data['venue'] = Venue.objects.get(uuid=venue_uuid)
        validated_data['tour'] = Tour.objects.get(uuid=tour_uuid)

        return Event.objects.create(**validated_data)

    def update(self, instance, validated_data):
        """Actualiza evento resolviendo UUIDs."""
        # Resolver UUIDs si se proporcionaron
        if 'category' in validated_data:
            category_uuid = validated_data.pop('category', {}).get('uuid')
            if category_uuid:
                validated_data['category'] = EventCategory.objects.get(uuid=category_uuid)

        if 'venue' in validated_data:
            venue_uuid = validated_data.pop('venue', {}).get('uuid')
            if venue_uuid:
                validated_data['venue'] = Venue.objects.get(uuid=venue_uuid)

        if 'tour' in validated_data:
            tour_uuid = validated_data.pop('tour', {}).get('uuid')
            if tour_uuid:
                from apps.tours.models import Tour
                validated_data['tour'] = Tour.objects.get(uuid=tour_uuid)

        return super().update(instance, validated_data)


class EventListSerializer(serializers.ModelSerializer):
    """
    Serializer simplificado de eventos para listas.

    Optimizado para listar muchos eventos sin datos anidados pesados.
    """

    category_name = serializers.CharField(source='category.name', read_only=True)
    venue_name = serializers.CharField(source='venue.name', read_only=True)
    venue_city = serializers.CharField(source='venue.city', read_only=True)
    venue_country = serializers.CharField(source='venue.country', read_only=True)
    tour_name = serializers.CharField(source='tour.name', read_only=True)
    is_past = serializers.SerializerMethodField()
    days_until = serializers.SerializerMethodField()

    class Meta:
        model = Event
        fields = [
            'uuid',
            'title',
            'date',
            'status',
            'category_name',
            'venue_name',
            'venue_city',
            'venue_country',
            'tour_name',
            'is_featured',
            'is_sold_out',
            'is_past',
            'days_until'
        ]

    def get_is_past(self, obj):
        """Indica si el evento ya pasó."""
        return obj.is_past()

    def get_days_until(self, obj):
        """Retorna días hasta el evento."""
        return obj.days_until()


class EventCreateSerializer(serializers.ModelSerializer):
    """
    Serializer para crear eventos.

    Simplificado para creación sin datos anidados.
    """

    class Meta:
        model = Event
        fields = [
            'tour',
            'category',
            'venue',
            'title',
            'description',
            'date',
            'doors_open_time',
            'show_start_time',
            'expected_end_time',
            'status',
            'ticket_price_min',
            'ticket_price_max',
            'currency',
            'ticket_url',
            'expected_attendance',
            'notes'
        ]

    def validate_date(self, value):
        """Valida que la fecha sea futura (solo para status scheduled/confirmed)."""
        status = self.initial_data.get('status', 'draft')

        if status in ['scheduled', 'confirmed'] and value < timezone.now():
            raise serializers.ValidationError(
                'La fecha debe ser futura para eventos programados o confirmados.'
            )

        return value

    def validate(self, attrs):
        """Validación adicional."""
        # Validar rango de precios
        min_price = attrs.get('ticket_price_min')
        max_price = attrs.get('ticket_price_max')

        if min_price and max_price and min_price > max_price:
            raise serializers.ValidationError({
                'ticket_price_max': 'El precio máximo debe ser mayor al mínimo.'
            })

        return attrs


class EventUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer para actualizar eventos.

    Permite actualizar campos sin requerir todos los datos.
    """

    class Meta:
        model = Event
        fields = [
            'title',
            'description',
            'date',
            'doors_open_time',
            'show_start_time',
            'expected_end_time',
            'status',
            'ticket_price_min',
            'ticket_price_max',
            'currency',
            'ticket_url',
            'expected_attendance',
            'actual_attendance',
            'weather_forecast',
            'stage_plot',
            'technical_rider',
            'hospitality_rider',
            'notes',
            'is_featured',
            'is_sold_out'
        ]


class EventStatsSerializer(serializers.Serializer):
    """
    Serializer para estadísticas de eventos.

    Usado en acciones custom para mostrar stats.
    """

    total_events = serializers.IntegerField()
    upcoming_events = serializers.IntegerField()
    past_events = serializers.IntegerField()
    cancelled_events = serializers.IntegerField()
    total_attendance = serializers.IntegerField()
    average_attendance = serializers.FloatField()
    sold_out_events = serializers.IntegerField()
    events_by_status = serializers.DictField()
    events_by_category = serializers.DictField()
    events_by_country = serializers.DictField()


class VenueStatsSerializer(serializers.Serializer):
    """
    Serializer para estadísticas de venues.
    """

    total_venues = serializers.IntegerField()
    venues_by_type = serializers.DictField()
    venues_by_country = serializers.DictField()
    most_used_venues = serializers.ListField()
