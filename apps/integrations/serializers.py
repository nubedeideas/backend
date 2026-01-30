"""
Serializers para la app de integraciones.
"""

from rest_framework import serializers

from apps.integrations.models import (
    CalendarSubscription,
    ImportedEvent,
    ContactSubscription,
)
from apps.tours.models import Tour
from apps.events.models import EventCategory, ActivityType


# =============================================================================
# CALENDAR SUBSCRIPTION SERIALIZERS
# =============================================================================

class CalendarSubscriptionSerializer(serializers.ModelSerializer):
    """Serializer para CalendarSubscription."""

    webhook_status = serializers.SerializerMethodField()
    has_valid_webhook = serializers.SerializerMethodField()

    class Meta:
        model = CalendarSubscription
        fields = [
            'id',
            'calendar_id',
            'calendar_name',
            'is_active',
            'sync_enabled',
            'last_synced_at',
            'sync_token',
            'webhook_expiration',
            'webhook_status',
            'has_valid_webhook',
            'error_count',
            'last_error',
            'created_at',
            'updated_at',
        ]
        read_only_fields = [
            'id',
            'last_synced_at',
            'sync_token',
            'webhook_expiration',
            'webhook_status',
            'has_valid_webhook',
            'error_count',
            'last_error',
            'created_at',
            'updated_at',
        ]

    def get_webhook_status(self, obj):
        """Obtiene estado del webhook."""
        if not obj.webhook_channel_id:
            return 'not_registered'
        if obj.has_valid_webhook():
            return 'active'
        return 'expired'

    def get_has_valid_webhook(self, obj):
        """Indica si el webhook está activo."""
        return obj.has_valid_webhook()


class CalendarSubscriptionCreateSerializer(serializers.ModelSerializer):
    """Serializer para crear CalendarSubscription."""

    class Meta:
        model = CalendarSubscription
        fields = [
            'id',
            'calendar_id',
            'calendar_name',
            'is_active',
            'sync_enabled',
            'created_at',
        ]
        read_only_fields = ['id', 'is_active', 'sync_enabled', 'created_at']

    def create(self, validated_data):
        validated_data['user'] = self.context['request'].user
        return super().create(validated_data)


# =============================================================================
# IMPORTED EVENT SERIALIZERS
# =============================================================================

class ImportedEventListSerializer(serializers.ModelSerializer):
    """Serializer resumido para listar ImportedEvent."""

    tour_name = serializers.CharField(source='tour.name', read_only=True, allow_null=True)
    subscription_calendar = serializers.CharField(
        source='subscription.calendar_name',
        read_only=True
    )

    class Meta:
        model = ImportedEvent
        fields = [
            'id',
            'summary',
            'start_datetime',
            'end_datetime',
            'all_day',
            'location',
            'import_status',
            'tour',
            'tour_name',
            'subscription_calendar',
            'giras_processed',
            'google_html_link',
            'created_at',
        ]


class ImportedEventDetailSerializer(serializers.ModelSerializer):
    """Serializer detallado para ImportedEvent."""

    tour_name = serializers.CharField(source='tour.name', read_only=True, allow_null=True)
    subscription_calendar = serializers.CharField(
        source='subscription.calendar_name',
        read_only=True
    )
    imported_as = serializers.SerializerMethodField()

    class Meta:
        model = ImportedEvent
        fields = [
            'id',
            'subscription',
            'subscription_calendar',
            'google_event_id',
            'google_calendar_id',
            'summary',
            'description',
            'location',
            'start_datetime',
            'end_datetime',
            'all_day',
            'timezone',
            'is_recurring',
            'recurring_event_id',
            'recurrence_rule',
            'import_status',
            'imported_as_type',
            'imported_as',
            'tour',
            'tour_name',
            'giras_processed',
            'google_html_link',
            'google_created_at',
            'google_updated_at',
            'created_at',
            'updated_at',
        ]

    def get_imported_as(self, obj):
        """Obtiene referencia al objeto importado."""
        if obj.imported_as_type == 'event' and obj.imported_event:
            return {
                'type': 'event',
                'id': obj.imported_event.id,
                'title': obj.imported_event.title,
            }
        elif obj.imported_as_type == 'activity' and obj.imported_activity:
            return {
                'type': 'activity',
                'id': obj.imported_activity.id,
                'title': obj.imported_activity.title,
            }
        return None


class AssignTourSerializer(serializers.Serializer):
    """Serializer para asignar tour a un ImportedEvent."""

    tour_id = serializers.PrimaryKeyRelatedField(
        queryset=Tour.objects.filter(is_deleted=False),
        help_text="ID del Tour a asignar"
    )

    def validate_tour_id(self, value):
        """Valida acceso al tour."""
        user = self.context['request'].user
        if value.owner != user and not value.members.filter(
            user=user, is_active=True
        ).exists():
            raise serializers.ValidationError(
                "No tienes acceso a este tour"
            )
        return value


class ImportAsEventSerializer(serializers.Serializer):
    """Serializer para importar como Event."""

    category_id = serializers.PrimaryKeyRelatedField(
        queryset=EventCategory.objects.filter(is_active=True),
        required=False,
        allow_null=True,
        help_text="ID de la categoría del evento"
    )
    venue_id = serializers.IntegerField(
        required=False,
        allow_null=True,
        help_text="ID del venue"
    )
    status = serializers.ChoiceField(
        choices=['scheduled', 'confirmed', 'cancelled'],
        default='scheduled'
    )


class ImportAsActivitySerializer(serializers.Serializer):
    """Serializer para importar como Activity."""

    activity_type_id = serializers.PrimaryKeyRelatedField(
        queryset=ActivityType.objects.all(),
        help_text="ID del tipo de actividad"
    )
    venue_id = serializers.IntegerField(
        required=False,
        allow_null=True,
        help_text="ID del venue"
    )
    status = serializers.ChoiceField(
        choices=['scheduled', 'in_progress', 'completed', 'cancelled'],
        default='scheduled'
    )
    priority = serializers.ChoiceField(
        choices=['low', 'normal', 'high', 'urgent'],
        default='normal'
    )


# =============================================================================
# CONTACT SUBSCRIPTION SERIALIZERS
# =============================================================================

class ContactSubscriptionSerializer(serializers.ModelSerializer):
    """Serializer para ContactSubscription."""

    # Definir defaults explícitos para BooleanFields
    is_active = serializers.BooleanField(default=True)
    sync_enabled = serializers.BooleanField(default=True)

    class Meta:
        model = ContactSubscription
        fields = [
            'id',
            'is_active',
            'sync_enabled',
            'last_synced_at',
            'error_count',
            'last_error',
            'created_at',
            'updated_at',
        ]
        read_only_fields = [
            'id',
            'last_synced_at',
            'sync_token',
            'error_count',
            'last_error',
            'created_at',
            'updated_at',
        ]


# =============================================================================
# STATS SERIALIZERS
# =============================================================================

class SyncStatsSerializer(serializers.Serializer):
    """Serializer para estadísticas de sincronización."""

    created = serializers.IntegerField()
    updated = serializers.IntegerField()
    deleted = serializers.IntegerField()
    routed = serializers.IntegerField(required=False)
    ambiguous = serializers.IntegerField(required=False)
    no_match = serializers.IntegerField(required=False)
    skipped = serializers.IntegerField(required=False)
    errors = serializers.ListField(child=serializers.CharField(), required=False)


class ImportStatsSerializer(serializers.Serializer):
    """Serializer para estadísticas de importación."""

    pending = serializers.IntegerField()
    assigned = serializers.IntegerField()
    ambiguous = serializers.IntegerField()
    no_match = serializers.IntegerField()
    imported = serializers.IntegerField()
    ignored = serializers.IntegerField()
