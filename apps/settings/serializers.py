"""
Serializers para el módulo de Configuración de Giras.
"""

from rest_framework import serializers
from apps.core.serializers import BaseModelSerializer
from .models import (
    UserPreference,
    AppSetting,
    TourSetting,
    NotificationPreference,
    IntegrationSetting,
    FeatureFlag,
)


class UserPreferenceSerializer(BaseModelSerializer):
    """
    Serializer para preferencias de usuario.
    """

    user_name = serializers.SerializerMethodField()

    class Meta:
        model = UserPreference
        exclude = ['id', 'deleted_at', 'is_deleted']
        read_only_fields = ['uuid', 'user', 'created_at', 'updated_at']

    def get_user_name(self, obj):
        """Retorna nombre del usuario."""
        return obj.user.get_full_name()


class UserPreferenceUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer para actualizar preferencias de usuario.
    """

    class Meta:
        model = UserPreference
        fields = [
            'language',
            'timezone',
            'date_format',
            'time_format',
            'theme',
            'notifications_enabled',
            'email_notifications',
            'push_notifications',
            'sms_notifications',
            'notification_sound',
            'desktop_notifications',
            'profile_visibility',
            'show_online_status',
            'items_per_page',
            'default_view',
            'custom_settings',
        ]

    def validate_items_per_page(self, value):
        """Validar rango de items por página."""
        if value < 10 or value > 100:
            raise serializers.ValidationError('Debe estar entre 10 y 100')
        return value


class AppSettingSerializer(BaseModelSerializer):
    """
    Serializer para configuraciones de aplicación.
    """

    typed_value = serializers.SerializerMethodField()

    class Meta:
        model = AppSetting
        exclude = ['id', 'deleted_at', 'is_deleted']
        read_only_fields = ['uuid', 'created_at', 'updated_at']

    def get_typed_value(self, obj):
        """Retorna valor en su tipo correcto."""
        return obj.get_typed_value()


class AppSettingUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer para actualizar configuraciones de aplicación.
    """

    class Meta:
        model = AppSetting
        fields = ['value', 'description']

    def validate(self, attrs):
        """Validar que la configuración sea editable."""
        instance = self.instance
        if instance and not instance.is_editable:
            raise serializers.ValidationError(
                'Esta configuración no puede ser editada'
            )
        return attrs


class AppSettingCreateSerializer(serializers.ModelSerializer):
    """
    Serializer para crear configuraciones de aplicación.
    """

    class Meta:
        model = AppSetting
        fields = [
            'key',
            'value',
            'value_type',
            'category',
            'description',
            'is_public',
            'is_editable',
        ]

    def validate_key(self, value):
        """Validar formato de la clave."""
        import re
        if not re.match(r'^[a-z0-9_]+$', value):
            raise serializers.ValidationError(
                'La clave solo puede contener letras minúsculas, números y guiones bajos'
            )
        return value


class TourSettingSerializer(BaseModelSerializer):
    """
    Serializer para configuraciones de tour.
    """

    tour_name = serializers.CharField(source='tour.name', read_only=True)

    class Meta:
        model = TourSetting
        exclude = ['id', 'deleted_at', 'is_deleted']
        read_only_fields = ['uuid', 'created_at', 'updated_at']


class TourSettingCreateSerializer(serializers.ModelSerializer):
    """
    Serializer para crear configuraciones de tour.
    """

    class Meta:
        model = TourSetting
        fields = [
            'tour',
            'setting_type',
            'key',
            'value',
            'description',
        ]

    def validate(self, attrs):
        """Validar unicidad de clave por tour."""
        tour = attrs.get('tour')
        key = attrs.get('key')

        # Verificar si ya existe (para create)
        if not self.instance:
            if TourSetting.objects.filter(tour=tour, key=key).exists():
                raise serializers.ValidationError({
                    'key': f'Ya existe una configuración con la clave "{key}" para este tour'
                })

        return attrs


class NotificationPreferenceSerializer(serializers.ModelSerializer):
    """
    Serializer para preferencias de notificación.
    """

    user_name = serializers.SerializerMethodField()
    notification_type_display = serializers.CharField(
        source='get_notification_type_display',
        read_only=True
    )

    class Meta:
        model = NotificationPreference
        fields = [
            'id',
            'user',
            'user_name',
            'notification_type',
            'notification_type_display',
            'email_enabled',
            'push_enabled',
            'sms_enabled',
            'in_app_enabled',
            'created_at',
        ]
        read_only_fields = ['id', 'user', 'created_at']

    def get_user_name(self, obj):
        """Retorna nombre del usuario."""
        return obj.user.get_full_name()


class NotificationPreferenceUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer para actualizar preferencias de notificación.
    """

    class Meta:
        model = NotificationPreference
        fields = [
            'email_enabled',
            'push_enabled',
            'sms_enabled',
            'in_app_enabled',
        ]


class NotificationPreferenceBulkUpdateSerializer(serializers.Serializer):
    """
    Serializer para actualizar múltiples preferencias de notificación.
    """

    preferences = serializers.DictField(
        child=serializers.DictField(),
        help_text='Diccionario con notification_type como clave y configuración como valor'
    )

    def validate_preferences(self, value):
        """Validar estructura de preferencias."""
        valid_types = [choice[0] for choice in NotificationPreference.NOTIFICATION_TYPES]

        for notification_type, config in value.items():
            if notification_type not in valid_types:
                raise serializers.ValidationError(
                    f'Tipo de notificación inválido: {notification_type}'
                )

            # Validar que tenga las claves correctas
            valid_keys = ['email_enabled', 'push_enabled', 'sms_enabled', 'in_app_enabled']
            for key in config.keys():
                if key not in valid_keys:
                    raise serializers.ValidationError(
                        f'Clave inválida: {key}'
                    )

        return value


class IntegrationSettingSerializer(BaseModelSerializer):
    """
    Serializer para configuraciones de integración.
    """

    tour_name = serializers.CharField(source='tour.name', read_only=True)
    created_by_name = serializers.SerializerMethodField()

    # Ocultar secrets en la respuesta
    api_key = serializers.SerializerMethodField()
    api_secret = serializers.SerializerMethodField()

    class Meta:
        model = IntegrationSetting
        exclude = ['id', 'deleted_at', 'is_deleted']
        read_only_fields = ['uuid', 'created_at', 'updated_at']

    def get_created_by_name(self, obj):
        """Retorna nombre del creador."""
        if obj.created_by:
            return obj.created_by.get_full_name()
        return None

    def get_api_key(self, obj):
        """Retorna API key ofuscada."""
        if obj.api_key:
            # Mostrar solo los primeros 4 y últimos 4 caracteres
            if len(obj.api_key) > 8:
                return f"{obj.api_key[:4]}{'*' * (len(obj.api_key) - 8)}{obj.api_key[-4:]}"
            return '*' * len(obj.api_key)
        return None

    def get_api_secret(self, obj):
        """Retorna API secret ofuscado."""
        if obj.api_secret:
            return '*' * min(len(obj.api_secret), 20)
        return None


class IntegrationSettingCreateSerializer(serializers.ModelSerializer):
    """
    Serializer para crear configuraciones de integración.
    """

    class Meta:
        model = IntegrationSetting
        fields = [
            'integration_type',
            'name',
            'api_key',
            'api_secret',
            'webhook_url',
            'is_active',
            'config',
            'tour',
        ]

    def validate_name(self, value):
        """Validar nombre único."""
        tour = self.initial_data.get('tour')

        # Verificar si ya existe
        query = IntegrationSetting.objects.filter(name=value)
        if tour:
            query = query.filter(tour__uuid=tour)
        else:
            query = query.filter(tour__isnull=True)

        if query.exists():
            raise serializers.ValidationError(
                'Ya existe una integración con este nombre'
            )

        return value


class FeatureFlagSerializer(BaseModelSerializer):
    """
    Serializer para feature flags.
    """

    enabled_tour_count = serializers.SerializerMethodField()
    enabled_user_count = serializers.SerializerMethodField()

    class Meta:
        model = FeatureFlag
        exclude = ['id', 'deleted_at', 'is_deleted']
        read_only_fields = ['uuid', 'created_at', 'updated_at']

    def get_enabled_tour_count(self, obj):
        """Retorna número de tours habilitados."""
        return obj.enabled_for_tours.count()

    def get_enabled_user_count(self, obj):
        """Retorna número de usuarios habilitados."""
        return obj.enabled_for_users.count()


class FeatureFlagListSerializer(serializers.ModelSerializer):
    """
    Serializer simplificado para listas de feature flags.
    """

    status = serializers.SerializerMethodField()

    class Meta:
        model = FeatureFlag
        fields = [
            'uuid',
            'name',
            'key',
            'is_enabled',
            'rollout_percentage',
            'status',
            'created_at',
        ]

    def get_status(self, obj):
        """Retorna estado descriptivo."""
        if obj.is_enabled:
            return 'enabled'
        elif obj.rollout_percentage > 0:
            return f'rollout_{obj.rollout_percentage}%'
        else:
            return 'disabled'


class FeatureFlagCreateSerializer(serializers.ModelSerializer):
    """
    Serializer para crear feature flags.
    """

    class Meta:
        model = FeatureFlag
        fields = [
            'name',
            'key',
            'description',
            'is_enabled',
            'rollout_percentage',
        ]

    def validate_key(self, value):
        """Validar formato de la clave."""
        import re
        if not re.match(r'^[a-z0-9_]+$', value):
            raise serializers.ValidationError(
                'La clave solo puede contener letras minúsculas, números y guiones bajos'
            )
        return value

    def validate_rollout_percentage(self, value):
        """Validar rango del porcentaje."""
        if value < 0 or value > 100:
            raise serializers.ValidationError('Debe estar entre 0 y 100')
        return value


class FeatureFlagCheckSerializer(serializers.Serializer):
    """
    Serializer para verificar feature flags.
    """

    key = serializers.CharField()
    is_enabled = serializers.BooleanField(read_only=True)
    rollout_percentage = serializers.IntegerField(read_only=True)
