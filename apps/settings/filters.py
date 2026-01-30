"""
Filtros para el módulo de Configuración de Giras.
"""

from django_filters import rest_framework as filters
from .models import (
    AppSetting,
    TourSetting,
    IntegrationSetting,
    FeatureFlag,
)


class AppSettingFilter(filters.FilterSet):
    """
    Filtros para configuraciones de aplicación.
    """

    # Búsqueda por clave
    key = filters.CharFilter(lookup_expr='icontains')

    # Filtrar por categoría
    category = filters.ChoiceFilter(choices=AppSetting.CATEGORY_CHOICES)

    # Filtrar por tipo de valor
    value_type = filters.ChoiceFilter(choices=AppSetting.VALUE_TYPES)

    # Filtrar públicas/privadas
    is_public = filters.BooleanFilter()

    # Filtrar editables/no editables
    is_editable = filters.BooleanFilter()

    # Búsqueda en descripción
    description = filters.CharFilter(lookup_expr='icontains')

    class Meta:
        model = AppSetting
        fields = [
            'key',
            'category',
            'value_type',
            'is_public',
            'is_editable',
            'description',
        ]


class TourSettingFilter(filters.FilterSet):
    """
    Filtros para configuraciones de tour.
    """

    # Filtrar por tour
    tour = filters.UUIDFilter(field_name='tour__uuid')

    # Filtrar por tipo de configuración
    setting_type = filters.ChoiceFilter(choices=TourSetting.SETTING_TYPES)

    # Búsqueda por clave
    key = filters.CharFilter(lookup_expr='icontains')

    # Búsqueda en descripción
    description = filters.CharFilter(lookup_expr='icontains')

    class Meta:
        model = TourSetting
        fields = [
            'tour',
            'setting_type',
            'key',
            'description',
        ]


class IntegrationSettingFilter(filters.FilterSet):
    """
    Filtros para configuraciones de integración.
    """

    # Búsqueda por nombre
    name = filters.CharFilter(lookup_expr='icontains')

    # Filtrar por tipo de integración
    integration_type = filters.ChoiceFilter(choices=IntegrationSetting.INTEGRATION_TYPES)

    # Filtrar activas/inactivas
    is_active = filters.BooleanFilter()

    # Filtrar por tour
    tour = filters.UUIDFilter(field_name='tour__uuid')

    # Filtrar integraciones globales (sin tour)
    is_global = filters.BooleanFilter(method='filter_is_global')

    # Filtrar por creador
    created_by = filters.UUIDFilter(field_name='created_by__uuid')

    # Filtrar por rango de fechas de creación
    created_after = filters.DateTimeFilter(
        field_name='created_at',
        lookup_expr='gte'
    )
    created_before = filters.DateTimeFilter(
        field_name='created_at',
        lookup_expr='lte'
    )

    class Meta:
        model = IntegrationSetting
        fields = [
            'name',
            'integration_type',
            'is_active',
            'tour',
            'is_global',
            'created_by',
            'created_after',
            'created_before',
        ]

    def filter_is_global(self, queryset, name, value):
        """Filtra integraciones globales (sin tour asociado)."""
        if value:
            return queryset.filter(tour__isnull=True)
        else:
            return queryset.filter(tour__isnull=False)


class FeatureFlagFilter(filters.FilterSet):
    """
    Filtros para feature flags.
    """

    # Búsqueda por nombre
    name = filters.CharFilter(lookup_expr='icontains')

    # Búsqueda por clave
    key = filters.CharFilter(lookup_expr='icontains')

    # Filtrar habilitados/deshabilitados
    is_enabled = filters.BooleanFilter()

    # Filtrar por porcentaje de rollout
    min_rollout_percentage = filters.NumberFilter(
        field_name='rollout_percentage',
        lookup_expr='gte'
    )
    max_rollout_percentage = filters.NumberFilter(
        field_name='rollout_percentage',
        lookup_expr='lte'
    )

    # Filtrar features con rollout activo (>0%)
    has_rollout = filters.BooleanFilter(method='filter_has_rollout')

    # Filtrar features habilitados para tours específicos
    enabled_for_tour = filters.UUIDFilter(
        field_name='enabled_for_tours__uuid',
        distinct=True
    )

    # Filtrar features habilitados para usuarios específicos
    enabled_for_user = filters.UUIDFilter(
        field_name='enabled_for_users__uuid',
        distinct=True
    )

    class Meta:
        model = FeatureFlag
        fields = [
            'name',
            'key',
            'is_enabled',
            'min_rollout_percentage',
            'max_rollout_percentage',
            'has_rollout',
            'enabled_for_tour',
            'enabled_for_user',
        ]

    def filter_has_rollout(self, queryset, name, value):
        """Filtra features con rollout activo."""
        if value:
            return queryset.filter(rollout_percentage__gt=0)
        else:
            return queryset.filter(rollout_percentage=0)
