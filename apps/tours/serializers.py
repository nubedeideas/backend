"""
Serializers para el módulo Tours.
"""

from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.utils import timezone
from apps.core.serializers import BaseModelSerializer
from apps.core.validators import validate_spotify_url
from .models import Tour, TourMember

User = get_user_model()


class TourMemberUserSerializer(serializers.ModelSerializer):
    """
    Serializer simplificado de User para TourMember.
    """

    full_name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ['uuid', 'email', 'first_name', 'last_name', 'full_name', 'avatar']
        read_only_fields = fields

    def get_full_name(self, obj):
        """Retorna el nombre completo."""
        return obj.get_full_name()


class TourMemberSerializer(BaseModelSerializer):
    """
    Serializer para TourMember.

    Incluye información del usuario y su rol en el tour.
    """

    user = TourMemberUserSerializer(read_only=True)
    user_uuid = serializers.UUIDField(write_only=True, required=False)
    role_display = serializers.CharField(source='get_role_display', read_only=True)
    is_tour_manager = serializers.BooleanField(read_only=True)
    is_admin = serializers.BooleanField(read_only=True)
    can_edit = serializers.BooleanField(read_only=True)

    class Meta:
        model = TourMember
        exclude = ['id', 'deleted_at', 'is_deleted']
        read_only_fields = [
            'uuid', 'created_at', 'updated_at', 'joined_at', 'left_at'
        ]

    def validate_user_uuid(self, value):
        """
        Valida que el usuario exista.

        Args:
            value: UUID del usuario

        Returns:
            User: Usuario validado

        Raises:
            serializers.ValidationError: Si el usuario no existe
        """
        try:
            return User.objects.get(uuid=value)
        except User.DoesNotExist:
            raise serializers.ValidationError("Usuario no encontrado")

    def create(self, validated_data):
        """
        Crea un nuevo miembro del tour.

        Args:
            validated_data: Datos validados

        Returns:
            TourMember: Miembro creado
        """
        user_uuid = validated_data.pop('user_uuid', None)

        if user_uuid:
            user = User.objects.get(uuid=user_uuid)
            validated_data['user'] = user

        return super().create(validated_data)


class TourListSerializer(BaseModelSerializer):
    """
    Serializer optimizado para listado de tours.

    Solo incluye campos esenciales para mejorar performance.
    """

    owner_email = serializers.EmailField(source='owner.email', read_only=True)
    members_count = serializers.SerializerMethodField()
    events_count = serializers.SerializerMethodField()
    duration_days = serializers.IntegerField(read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = Tour
        fields = [
            'uuid', 'name', 'artist_name', 'start_date', 'end_date',
            'status', 'status_display', 'owner_email', 'members_count',
            'events_count', 'duration_days', 'spotify_image_url',
            'created_at', 'updated_at'
        ]
        read_only_fields = fields

    def get_members_count(self, obj):
        """Retorna el número de miembros activos."""
        # Optimizar con prefetch_related en el viewset
        if hasattr(obj, 'members_count_cache'):
            return obj.members_count_cache
        return obj.get_members_count()

    def get_events_count(self, obj):
        """Retorna el número de eventos."""
        if hasattr(obj, 'events_count_cache'):
            return obj.events_count_cache
        return obj.get_events_count()


class TourSerializer(BaseModelSerializer):
    """
    Serializer completo para Tour.

    Incluye toda la información del tour y relaciones.
    """

    owner = TourMemberUserSerializer(read_only=True)
    members = TourMemberSerializer(many=True, read_only=True)
    members_count = serializers.SerializerMethodField()
    events_count = serializers.SerializerMethodField()
    duration_days = serializers.IntegerField(read_only=True)
    is_active = serializers.BooleanField(read_only=True)
    has_spotify_integration = serializers.BooleanField(read_only=True)
    has_google_sheet = serializers.BooleanField(read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = Tour
        exclude = ['id', 'deleted_at', 'is_deleted']
        read_only_fields = [
            'uuid', 'created_at', 'updated_at', 'owner',
            'spotify_synced_at', 'google_sheet_synced_at'
        ]

    def get_members_count(self, obj):
        """Retorna el número de miembros activos."""
        return obj.get_members_count()

    def get_events_count(self, obj):
        """Retorna el número de eventos."""
        return obj.get_events_count()

    def validate(self, attrs):
        """
        Validación global del tour.

        Args:
            attrs: Atributos a validar

        Returns:
            dict: Atributos validados

        Raises:
            serializers.ValidationError: Si la validación falla
        """
        # Validar fechas
        start_date = attrs.get('start_date')
        end_date = attrs.get('end_date')

        if start_date and end_date:
            if end_date < start_date:
                raise serializers.ValidationError({
                    'end_date': 'La fecha de fin debe ser posterior a la fecha de inicio'
                })

        # Validar presupuesto
        budget = attrs.get('budget')
        if budget is not None and budget < 0:
            raise serializers.ValidationError({
                'budget': 'El presupuesto no puede ser negativo'
            })

        return super().validate(attrs)


class TourCreateSerializer(BaseModelSerializer):
    """
    Serializer para creación de tours.

    Permite crear un tour con Spotify integration opcional.
    """

    spotify_artist_url = serializers.URLField(
        required=False,
        allow_blank=True,
        validators=[validate_spotify_url]
    )
    fetch_spotify_data = serializers.BooleanField(
        write_only=True,
        default=False,
        help_text='Si es True, obtiene datos del artista desde Spotify'
    )

    class Meta:
        model = Tour
        fields = [
            'name', 'description', 'artist_name', 'genre',
            'start_date', 'end_date', 'budget', 'currency',
            'team_size', 'notes', 'tags',
            'spotify_artist_url', 'fetch_spotify_data',
            'enable_notifications'
        ]

    def validate_start_date(self, value):
        """
        Valida que la fecha de inicio sea futura.

        Args:
            value: Fecha de inicio

        Returns:
            date: Fecha validada
        """
        if value < timezone.now().date():
            raise serializers.ValidationError(
                'La fecha de inicio debe ser futura'
            )
        return value

    def create(self, validated_data):
        """
        Crea un nuevo tour.

        Si fetch_spotify_data es True, llama al servicio de Spotify.
        Nota: El owner se establece en perform_create() del ViewSet.

        Args:
            validated_data: Datos validados

        Returns:
            Tour: Tour creado
        """
        fetch_spotify = validated_data.pop('fetch_spotify_data', False)

        # Crear el tour (owner viene de validated_data via perform_create)
        tour = super().create(validated_data)

        # Si se solicita, obtener datos de Spotify
        if fetch_spotify and tour.spotify_artist_url:
            # TODO: Implementar integración con Spotify
            # from apps.tours.services.spotify_integration import sync_spotify_data
            # sync_spotify_data(tour)
            pass

        return tour


class TourUpdateSerializer(BaseModelSerializer):
    """
    Serializer para actualización de tours.

    No permite cambiar el owner.
    """

    class Meta:
        model = Tour
        exclude = [
            'id', 'deleted_at', 'is_deleted', 'owner',
            'spotify_synced_at', 'google_sheet_synced_at'
        ]
        read_only_fields = ['uuid', 'created_at', 'updated_at']


class TourStatsSerializer(serializers.Serializer):
    """
    Serializer para estadísticas del tour.

    Retorna métricas útiles del tour.
    """

    tour_uuid = serializers.UUIDField()
    tour_name = serializers.CharField()
    status = serializers.CharField()
    duration_days = serializers.IntegerField()
    members_count = serializers.IntegerField()
    active_members_count = serializers.IntegerField()
    events_count = serializers.IntegerField()
    upcoming_events_count = serializers.IntegerField()
    past_events_count = serializers.IntegerField()
    budget = serializers.DecimalField(max_digits=12, decimal_places=2)
    currency = serializers.CharField()
    has_spotify_integration = serializers.BooleanField()
    has_google_sheet = serializers.BooleanField()


class TourStatusUpdateSerializer(serializers.Serializer):
    """
    Serializer para actualización de estado del tour.
    """

    status = serializers.ChoiceField(
        choices=Tour.STATUS_CHOICES,
        required=True
    )

    def validate_status(self, value):
        """
        Valida transiciones de estado válidas.

        Args:
            value: Nuevo estado

        Returns:
            str: Estado validado
        """
        tour = self.context.get('tour')
        current_status = tour.status if tour else None

        # Definir transiciones válidas
        valid_transitions = {
            'draft': ['active', 'cancelled'],
            'active': ['completed', 'cancelled'],
            'completed': [],  # No se puede cambiar desde completed
            'cancelled': []   # No se puede cambiar desde cancelled
        }

        if current_status:
            allowed = valid_transitions.get(current_status, [])
            if value not in allowed:
                raise serializers.ValidationError(
                    f'No se puede cambiar de "{current_status}" a "{value}"'
                )

        return value


class TourInviteMemberSerializer(serializers.Serializer):
    """
    Serializer para invitar miembros al tour.
    """

    email = serializers.EmailField(required=True)
    role = serializers.ChoiceField(
        choices=TourMember.ROLE_CHOICES,
        default='member'
    )
    position = serializers.CharField(
        max_length=100,
        required=False,
        allow_blank=True
    )
    notes = serializers.CharField(
        required=False,
        allow_blank=True
    )

    def validate_email(self, value):
        """
        Valida que el email exista en el sistema.

        Args:
            value: Email del usuario

        Returns:
            str: Email validado
        """
        try:
            User.objects.get(email=value)
        except User.DoesNotExist:
            raise serializers.ValidationError(
                'No existe un usuario con este email'
            )
        return value
