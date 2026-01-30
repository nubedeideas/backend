"""
Filtros para el módulo de Notificaciones.
"""

import django_filters
from django.db.models import Q
from .models import Notification, NotificationTemplate


class NotificationFilter(django_filters.FilterSet):
    """
    Filtro para notificaciones.

    Ejemplo de uso:
        GET /api/notifications/?status=sent&channel=email&priority=high
    """

    # Búsqueda de texto
    search = django_filters.CharFilter(
        method='filter_search',
        label='Búsqueda',
        help_text='Busca en título y mensaje'
    )

    # Filtros de estado y tipo
    status = django_filters.MultipleChoiceFilter(
        choices=Notification.STATUS_CHOICES,
        label='Estado'
    )

    notification_type = django_filters.MultipleChoiceFilter(
        choices=NotificationTemplate.NOTIFICATION_TYPES,
        label='Tipo'
    )

    channel = django_filters.MultipleChoiceFilter(
        choices=NotificationTemplate.CHANNELS,
        label='Canal'
    )

    priority = django_filters.MultipleChoiceFilter(
        choices=Notification.PRIORITY_CHOICES,
        label='Prioridad'
    )

    # Filtros de relaciones
    tour = django_filters.UUIDFilter(
        field_name='tour__uuid',
        label='Tour UUID'
    )

    sender = django_filters.UUIDFilter(
        field_name='sender__uuid',
        label='Enviador UUID'
    )

    # Filtros de fecha
    created_after = django_filters.DateTimeFilter(
        field_name='created_at',
        lookup_expr='gte',
        label='Creado después de'
    )

    created_before = django_filters.DateTimeFilter(
        field_name='created_at',
        lookup_expr='lte',
        label='Creado antes de'
    )

    sent_after = django_filters.DateTimeFilter(
        field_name='sent_at',
        lookup_expr='gte',
        label='Enviado después de'
    )

    sent_before = django_filters.DateTimeFilter(
        field_name='sent_at',
        lookup_expr='lte',
        label='Enviado antes de'
    )

    class Meta:
        model = Notification
        fields = [
            'search',
            'status',
            'notification_type',
            'channel',
            'priority',
            'tour',
            'sender',
            'created_after',
            'created_before',
            'sent_after',
            'sent_before',
        ]

    def filter_search(self, queryset, name, value):
        """Búsqueda de texto en múltiples campos."""
        return queryset.filter(
            Q(title__icontains=value) |
            Q(message__icontains=value)
        )
