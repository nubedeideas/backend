"""
Filtros para el módulo de Wallet Passes de Giras.
"""

from django_filters import rest_framework as filters
from django.db.models import Q
from .models import WalletPassTemplate, WalletPass


class WalletPassTemplateFilter(filters.FilterSet):
    """
    Filtros para templates de pases digitales.
    """

    # Búsqueda por nombre
    name = filters.CharFilter(lookup_expr='icontains')

    # Búsqueda por tipo de pase
    pass_type = filters.ChoiceFilter(choices=WalletPassTemplate.PASS_TYPES)

    # Filtrar por activo/inactivo
    is_active = filters.BooleanFilter()

    # Filtrar por tour
    tour = filters.UUIDFilter(field_name='tour__uuid')

    # Filtrar por organización
    organization = filters.CharFilter(
        field_name='organization_name',
        lookup_expr='icontains'
    )

    # Filtrar por formato de código de barras
    barcode_format = filters.ChoiceFilter(choices=WalletPassTemplate.BARCODE_FORMATS)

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
        model = WalletPassTemplate
        fields = [
            'name',
            'pass_type',
            'is_active',
            'tour',
            'organization',
            'barcode_format',
            'created_by',
            'created_after',
            'created_before',
        ]


class WalletPassFilter(filters.FilterSet):
    """
    Filtros para pases digitales.
    """

    # Búsqueda por número de serie
    serial_number = filters.CharFilter(lookup_expr='icontains')

    # Filtrar por template
    template = filters.UUIDFilter(field_name='template__uuid')

    # Filtrar por evento
    event = filters.UUIDFilter(field_name='event__uuid')

    # Filtrar por tour (a través del evento)
    tour = filters.UUIDFilter(field_name='event__tour__uuid')

    # Filtrar por usuario
    user = filters.UUIDFilter(field_name='user__uuid')

    # Filtrar por estado
    status = filters.ChoiceFilter(choices=WalletPass.STATUS_CHOICES)

    # Filtrar por estados múltiples
    status_in = filters.MultipleChoiceFilter(
        field_name='status',
        choices=WalletPass.STATUS_CHOICES
    )

    # Filtrar por nombre del titular
    holder_name = filters.CharFilter(lookup_expr='icontains')

    # Filtrar por email del titular
    holder_email = filters.CharFilter(lookup_expr='icontains')

    # Filtrar pases activos (status=active y no expirados)
    is_active = filters.BooleanFilter(method='filter_is_active')

    # Filtrar pases expirados
    is_expired = filters.BooleanFilter(method='filter_is_expired')

    # Filtrar pases canjeables
    can_redeem = filters.BooleanFilter(method='filter_can_redeem')

    # Filtrar por rango de fechas de emisión
    issued_after = filters.DateTimeFilter(
        field_name='issued_at',
        lookup_expr='gte'
    )
    issued_before = filters.DateTimeFilter(
        field_name='issued_at',
        lookup_expr='lte'
    )

    # Filtrar por rango de fechas de expiración
    expires_after = filters.DateTimeFilter(
        field_name='expires_at',
        lookup_expr='gte'
    )
    expires_before = filters.DateTimeFilter(
        field_name='expires_at',
        lookup_expr='lte'
    )

    # Filtrar pases que expiran pronto (próximos X días)
    expiring_soon_days = filters.NumberFilter(method='filter_expiring_soon')

    # Filtrar por número mínimo de descargas
    min_downloads = filters.NumberFilter(
        field_name='download_count',
        lookup_expr='gte'
    )

    # Filtrar por número mínimo de escaneos
    min_scans = filters.NumberFilter(
        field_name='scan_count',
        lookup_expr='gte'
    )

    # Filtrar por rango de fechas de canje
    redeemed_after = filters.DateTimeFilter(
        field_name='redeemed_at',
        lookup_expr='gte'
    )
    redeemed_before = filters.DateTimeFilter(
        field_name='redeemed_at',
        lookup_expr='lte'
    )

    class Meta:
        model = WalletPass
        fields = [
            'serial_number',
            'template',
            'event',
            'tour',
            'user',
            'status',
            'status_in',
            'holder_name',
            'holder_email',
            'is_active',
            'is_expired',
            'can_redeem',
            'issued_after',
            'issued_before',
            'expires_after',
            'expires_before',
            'expiring_soon_days',
            'min_downloads',
            'min_scans',
            'redeemed_after',
            'redeemed_before',
        ]

    def filter_is_active(self, queryset, name, value):
        """Filtra pases activos."""
        if value:
            # Pases con status=active y no expirados
            from django.utils import timezone
            return queryset.filter(
                status='active'
            ).filter(
                Q(expires_at__isnull=True) | Q(expires_at__gt=timezone.now())
            )
        else:
            # Pases inactivos (cualquier otro status o expirados)
            from django.utils import timezone
            return queryset.exclude(
                status='active'
            ).exclude(
                Q(expires_at__isnull=True) | Q(expires_at__gt=timezone.now())
            )

    def filter_is_expired(self, queryset, name, value):
        """Filtra pases expirados."""
        from django.utils import timezone
        if value:
            # Pases con fecha de expiración pasada
            return queryset.filter(expires_at__lt=timezone.now())
        else:
            # Pases no expirados
            return queryset.filter(
                Q(expires_at__isnull=True) | Q(expires_at__gte=timezone.now())
            )

    def filter_can_redeem(self, queryset, name, value):
        """Filtra pases que pueden ser canjeados."""
        from django.utils import timezone
        if value:
            # Pases activos, no expirados y no canjeados
            return queryset.filter(
                status='active',
                redeemed_at__isnull=True
            ).filter(
                Q(expires_at__isnull=True) | Q(expires_at__gt=timezone.now())
            )
        else:
            # Pases que no pueden ser canjeados
            return queryset.exclude(
                status='active',
                redeemed_at__isnull=True
            ).exclude(
                Q(expires_at__isnull=True) | Q(expires_at__gt=timezone.now())
            )

    def filter_expiring_soon(self, queryset, name, value):
        """
        Filtra pases que expiran pronto.

        Args:
            value: Número de días
        """
        from django.utils import timezone
        from datetime import timedelta

        if value:
            now = timezone.now()
            expiry_threshold = now + timedelta(days=value)

            return queryset.filter(
                expires_at__isnull=False,
                expires_at__gt=now,
                expires_at__lte=expiry_threshold
            )

        return queryset
