"""
Filtros para el módulo de Mensajería de Giras.
"""

from django_filters import rest_framework as filters
from django.db.models import Q
from .models import Conversation, Message


class ConversationFilter(filters.FilterSet):
    """
    Filtros para conversaciones.
    """

    # Búsqueda por título
    title = filters.CharFilter(lookup_expr='icontains')

    # Filtrar por tipo
    conversation_type = filters.ChoiceFilter(choices=Conversation.CONVERSATION_TYPES)

    # Filtrar archivadas/no archivadas
    is_archived = filters.BooleanFilter()

    # Filtrar por tour
    tour = filters.UUIDFilter(field_name='tour__uuid')

    # Filtrar por creador
    created_by = filters.UUIDFilter(field_name='created_by__uuid')

    # Filtrar por rango de fechas de última actividad
    last_message_after = filters.DateTimeFilter(
        field_name='last_message_at',
        lookup_expr='gte'
    )
    last_message_before = filters.DateTimeFilter(
        field_name='last_message_at',
        lookup_expr='lte'
    )

    # Filtrar conversaciones con mensajes no leídos
    has_unread = filters.BooleanFilter(method='filter_has_unread')

    # Filtrar conversaciones fijadas
    is_pinned = filters.BooleanFilter(method='filter_is_pinned')

    # Filtrar conversaciones silenciadas
    is_muted = filters.BooleanFilter(method='filter_is_muted')

    # Filtrar por actividad reciente (últimos X días)
    active_in_last_days = filters.NumberFilter(method='filter_active_in_last_days')

    class Meta:
        model = Conversation
        fields = [
            'title',
            'conversation_type',
            'is_archived',
            'tour',
            'created_by',
            'last_message_after',
            'last_message_before',
            'has_unread',
            'is_pinned',
            'is_muted',
            'active_in_last_days',
        ]

    def filter_has_unread(self, queryset, name, value):
        """Filtra conversaciones con mensajes no leídos."""
        request = self.request

        if value and request and request.user:
            # Obtener conversaciones donde el usuario tiene mensajes no leídos
            conversations_with_unread = []

            for conversation in queryset:
                if conversation.get_unread_count_for_user(request.user) > 0:
                    conversations_with_unread.append(conversation.id)

            return queryset.filter(id__in=conversations_with_unread)

        return queryset

    def filter_is_pinned(self, queryset, name, value):
        """Filtra conversaciones fijadas por el usuario."""
        request = self.request

        if request and request.user:
            if value:
                return queryset.filter(members__user=request.user, members__is_pinned=True)
            else:
                return queryset.filter(members__user=request.user, members__is_pinned=False)

        return queryset

    def filter_is_muted(self, queryset, name, value):
        """Filtra conversaciones silenciadas por el usuario."""
        request = self.request

        if request and request.user:
            if value:
                return queryset.filter(members__user=request.user, members__is_muted=True)
            else:
                return queryset.filter(members__user=request.user, members__is_muted=False)

        return queryset

    def filter_active_in_last_days(self, queryset, name, value):
        """
        Filtra conversaciones activas en los últimos X días.

        Args:
            value: Número de días
        """
        from django.utils import timezone
        from datetime import timedelta

        if value:
            threshold = timezone.now() - timedelta(days=value)
            return queryset.filter(last_message_at__gte=threshold)

        return queryset


class MessageFilter(filters.FilterSet):
    """
    Filtros para mensajes.
    """

    # Búsqueda por contenido
    content = filters.CharFilter(lookup_expr='icontains')

    # Filtrar por conversación
    conversation = filters.UUIDFilter(field_name='conversation__uuid')

    # Filtrar por remitente
    sender = filters.UUIDFilter(field_name='sender__uuid')

    # Filtrar por tipo de mensaje
    message_type = filters.ChoiceFilter(choices=Message.MESSAGE_TYPES)

    # Filtrar mensajes editados
    is_edited = filters.BooleanFilter()

    # Filtrar por mensaje padre (respuestas)
    parent_message = filters.UUIDFilter(field_name='parent_message__uuid')

    # Filtrar solo mensajes raíz (no respuestas)
    is_root_message = filters.BooleanFilter(method='filter_is_root_message')

    # Filtrar mensajes con adjuntos
    has_attachments = filters.BooleanFilter(method='filter_has_attachments')

    # Filtrar mensajes con reacciones
    has_reactions = filters.BooleanFilter(method='filter_has_reactions')

    # Filtrar por rango de fechas
    created_after = filters.DateTimeFilter(
        field_name='created_at',
        lookup_expr='gte'
    )
    created_before = filters.DateTimeFilter(
        field_name='created_at',
        lookup_expr='lte'
    )

    # Filtrar mensajes editados después de cierta fecha
    edited_after = filters.DateTimeFilter(
        field_name='edited_at',
        lookup_expr='gte'
    )

    # Filtrar mensajes no leídos por el usuario
    is_unread = filters.BooleanFilter(method='filter_is_unread')

    class Meta:
        model = Message
        fields = [
            'content',
            'conversation',
            'sender',
            'message_type',
            'is_edited',
            'parent_message',
            'is_root_message',
            'has_attachments',
            'has_reactions',
            'created_after',
            'created_before',
            'edited_after',
            'is_unread',
        ]

    def filter_is_root_message(self, queryset, name, value):
        """Filtra solo mensajes raíz (no respuestas)."""
        if value:
            return queryset.filter(parent_message__isnull=True)
        else:
            return queryset.filter(parent_message__isnull=False)

    def filter_has_attachments(self, queryset, name, value):
        """Filtra mensajes con adjuntos."""
        if value:
            return queryset.filter(attachments__isnull=False).distinct()
        else:
            return queryset.filter(attachments__isnull=True)

    def filter_has_reactions(self, queryset, name, value):
        """Filtra mensajes con reacciones."""
        if value:
            return queryset.filter(reactions__isnull=False).distinct()
        else:
            return queryset.filter(reactions__isnull=True)

    def filter_is_unread(self, queryset, name, value):
        """Filtra mensajes no leídos por el usuario."""
        request = self.request

        if value and request and request.user:
            # Obtener mensajes que el usuario no ha leído
            read_message_ids = request.user.message_read_receipts.values_list(
                'message_id', flat=True
            )

            # Excluir mensajes enviados por el usuario y mensajes ya leídos
            return queryset.exclude(
                Q(sender=request.user) | Q(id__in=read_message_ids)
            )

        return queryset
