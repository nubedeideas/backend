"""
Serializers para el módulo de Wallet Passes de Giras.
"""

from rest_framework import serializers
from apps.core.serializers import BaseModelSerializer
from .models import WalletPassTemplate, WalletPass, WalletPassUpdate


class WalletPassTemplateSerializer(BaseModelSerializer):
    """
    Serializer para WalletPassTemplate.
    """

    tour_name = serializers.CharField(source='tour.name', read_only=True)
    created_by_name = serializers.SerializerMethodField()
    pass_count = serializers.SerializerMethodField()

    class Meta:
        model = WalletPassTemplate
        exclude = ['id', 'deleted_at', 'is_deleted']
        read_only_fields = ['uuid', 'created_at', 'updated_at']

    def get_created_by_name(self, obj):
        """Retorna nombre del creador."""
        if obj.created_by:
            return obj.created_by.get_full_name()
        return None

    def get_pass_count(self, obj):
        """Retorna número de pases generados."""
        return obj.passes.count()


class WalletPassTemplateListSerializer(serializers.ModelSerializer):
    """
    Serializer simplificado de templates para listas.
    """

    pass_count = serializers.SerializerMethodField()

    class Meta:
        model = WalletPassTemplate
        fields = [
            'uuid',
            'name',
            'pass_type',
            'organization_name',
            'is_active',
            'pass_count',
            'created_at'
        ]

    def get_pass_count(self, obj):
        """Retorna número de pases."""
        return obj.passes.count()


class WalletPassUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer para WalletPassUpdate.
    """

    created_by_name = serializers.SerializerMethodField()

    class Meta:
        model = WalletPassUpdate
        fields = [
            'id',
            'update_type',
            'description',
            'metadata',
            'created_at',
            'created_by_name'
        ]
        read_only_fields = ['id', 'created_at']

    def get_created_by_name(self, obj):
        """Retorna nombre del creador."""
        if obj.created_by:
            return obj.created_by.get_full_name()
        return None


class WalletPassSerializer(BaseModelSerializer):
    """
    Serializer completo para WalletPass.
    """

    # Relaciones anidadas
    template = WalletPassTemplateListSerializer(read_only=True)
    updates = WalletPassUpdateSerializer(many=True, read_only=True)

    # Campos calculados
    event_title = serializers.CharField(source='event.title', read_only=True)
    event_date = serializers.DateTimeField(source='event.date', read_only=True)
    venue_name = serializers.CharField(source='event.venue.name', read_only=True)
    user_name = serializers.SerializerMethodField()
    is_active_pass = serializers.SerializerMethodField()
    is_expired_pass = serializers.SerializerMethodField()
    can_redeem = serializers.SerializerMethodField()

    class Meta:
        model = WalletPass
        exclude = ['id', 'deleted_at', 'is_deleted']
        read_only_fields = [
            'uuid',
            'serial_number',
            'authentication_token',
            'pass_type_identifier',
            'issued_at',
            'last_updated',
            'download_count',
            'scan_count',
            'created_at',
            'updated_at'
        ]

    def get_user_name(self, obj):
        """Retorna nombre del usuario."""
        if obj.user:
            return obj.user.get_full_name()
        return obj.holder_name

    def get_is_active_pass(self, obj):
        """Indica si el pase está activo."""
        return obj.is_active()

    def get_is_expired_pass(self, obj):
        """Indica si el pase expiró."""
        return obj.is_expired()

    def get_can_redeem(self, obj):
        """Indica si el pase puede ser canjeado."""
        return obj.can_be_redeemed()


class WalletPassListSerializer(serializers.ModelSerializer):
    """
    Serializer simplificado de pases para listas.
    """

    event_title = serializers.CharField(source='event.title', read_only=True)
    event_date = serializers.DateTimeField(source='event.date', read_only=True)
    user_name = serializers.SerializerMethodField()
    is_active_pass = serializers.SerializerMethodField()

    class Meta:
        model = WalletPass
        fields = [
            'uuid',
            'serial_number',
            'event_title',
            'event_date',
            'user_name',
            'holder_name',
            'status',
            'is_active_pass',
            'issued_at',
            'expires_at',
            'download_count'
        ]

    def get_user_name(self, obj):
        """Retorna nombre del usuario."""
        if obj.user:
            return obj.user.get_full_name()
        return obj.holder_name

    def get_is_active_pass(self, obj):
        """Indica si el pase está activo."""
        return obj.is_active()


class WalletPassCreateSerializer(serializers.ModelSerializer):
    """
    Serializer para crear pases.
    """

    class Meta:
        model = WalletPass
        fields = [
            'template',
            'event',
            'user',
            'holder_name',
            'holder_email',
            'seat_info',
            'expires_at',
            'metadata'
        ]

    def validate(self, attrs):
        """Validación adicional."""
        # Validar que tenga usuario o nombre del titular
        if not attrs.get('user') and not attrs.get('holder_name'):
            raise serializers.ValidationError({
                'holder_name': 'Se requiere usuario o nombre del titular'
            })

        # Validar que el evento pertenezca al tour del template (si aplica)
        template = attrs.get('template')
        event = attrs.get('event')

        if template.tour and event.tour != template.tour:
            raise serializers.ValidationError({
                'event': 'El evento debe pertenecer al tour del template'
            })

        return attrs


class WalletPassStatsSerializer(serializers.Serializer):
    """
    Serializer para estadísticas de pases.
    """

    total_passes = serializers.IntegerField()
    passes_by_status = serializers.DictField()
    passes_by_event = serializers.DictField()
    total_downloads = serializers.IntegerField()
    total_scans = serializers.IntegerField()
    total_redeemed = serializers.IntegerField()
    redemption_rate = serializers.FloatField()
    active_passes = serializers.IntegerField()
    expired_passes = serializers.IntegerField()
