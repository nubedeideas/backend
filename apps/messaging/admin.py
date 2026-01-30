"""
Configuración de Django Admin para Mensajería.
"""

from django.contrib import admin
from django.utils.html import format_html
from django.utils import timezone
from .models import (
    Conversation,
    ConversationMember,
    Message,
    MessageAttachment,
    MessageReaction,
    MessageReadReceipt,
    TypingIndicator,
)


class ConversationMemberInline(admin.TabularInline):
    """
    Inline para miembros de conversación.
    """
    model = ConversationMember
    extra = 0
    readonly_fields = ['user', 'role', 'last_read_at', 'created_at']
    fields = ['user', 'role', 'is_muted', 'is_pinned', 'last_read_at']
    autocomplete_fields = ['user']


@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    """
    Admin para conversaciones.
    """

    list_display = [
        'title_display',
        'conversation_type_badge',
        'member_count',
        'message_count',
        'last_message_at',
        'is_archived_badge',
        'tour_link',
        'created_at',
    ]

    list_filter = [
        'conversation_type',
        'is_archived',
        'created_at',
        'last_message_at',
    ]

    search_fields = [
        'title',
        'description',
        'members__user__email',
        'members__user__first_name',
        'members__user__last_name',
    ]

    readonly_fields = [
        'uuid',
        'last_message_at',
        'created_at',
        'updated_at',
        'member_count',
        'message_count',
        'members_display',
    ]

    fieldsets = (
        ('Información Básica', {
            'fields': (
                'uuid',
                'conversation_type',
                'title',
                'description',
                'avatar_url',
            )
        }),
        ('Estado', {
            'fields': (
                'is_archived',
                'last_message_at',
            )
        }),
        ('Relaciones', {
            'fields': (
                'tour',
                'created_by',
            )
        }),
        ('Estadísticas', {
            'fields': (
                'member_count',
                'message_count',
                'members_display',
            )
        }),
        ('Metadata', {
            'fields': (
                'created_at',
                'updated_at',
            )
        }),
    )

    autocomplete_fields = ['tour', 'created_by']
    inlines = [ConversationMemberInline]

    actions = ['archive_conversations', 'unarchive_conversations']

    def title_display(self, obj):
        """Muestra título o tipo."""
        if obj.title:
            return obj.title
        return format_html(
            '<span style="color: #999;">Conversación {}</span>',
            obj.conversation_type
        )
    title_display.short_description = 'Título'

    def conversation_type_badge(self, obj):
        """Muestra badge del tipo."""
        colors = {
            'direct': '#007bff',
            'group': '#28a745',
            'channel': '#6610f2',
        }
        color = colors.get(obj.conversation_type, '#6c757d')
        return format_html(
            '<span style="background-color: {}; color: white; '
            'padding: 3px 8px; border-radius: 3px; font-size: 11px;">{}</span>',
            color,
            obj.get_conversation_type_display()
        )
    conversation_type_badge.short_description = 'Tipo'

    def member_count(self, obj):
        """Muestra número de miembros."""
        count = obj.get_member_count()
        return format_html(
            '<span style="font-weight: bold; color: #007bff;">{}</span>',
            count
        )
    member_count.short_description = 'Miembros'

    def message_count(self, obj):
        """Muestra número de mensajes."""
        count = obj.messages.count()
        return format_html(
            '<span style="font-weight: bold; color: #28a745;">{}</span>',
            count
        )
    message_count.short_description = 'Mensajes'

    def is_archived_badge(self, obj):
        """Muestra si está archivada."""
        if obj.is_archived:
            return format_html(
                '<span style="color: #6c757d;">Archivada</span>'
            )
        return format_html(
            '<span style="color: #28a745;">Activa</span>'
        )
    is_archived_badge.short_description = 'Estado'

    def tour_link(self, obj):
        """Muestra link al tour."""
        if obj.tour:
            return format_html(
                '<a href="/admin/tours/tour/{}/change/">{}</a>',
                obj.tour.id,
                obj.tour.name
            )
        return '-'
    tour_link.short_description = 'Tour'

    def members_display(self, obj):
        """Muestra lista de miembros."""
        members = obj.members.all()[:10]
        if members:
            items = [
                f'<li><strong>{m.user.get_full_name()}</strong> ({m.get_role_display()})</li>'
                for m in members
            ]
            result = f'<ul style="margin: 0; padding-left: 20px;">{"".join(items)}</ul>'

            if obj.members.count() > 10:
                result += f'<small>... y {obj.members.count() - 10} más</small>'

            return format_html(result)
        return 'Sin miembros'
    members_display.short_description = 'Miembros'

    def archive_conversations(self, request, queryset):
        """Archiva conversaciones."""
        count = queryset.update(is_archived=True)
        self.message_user(request, f'{count} conversación(es) archivada(s).')
    archive_conversations.short_description = 'Archivar conversaciones'

    def unarchive_conversations(self, request, queryset):
        """Desarchiva conversaciones."""
        count = queryset.update(is_archived=False)
        self.message_user(request, f'{count} conversación(es) desarchivada(s).')
    unarchive_conversations.short_description = 'Desarchivar conversaciones'


class MessageAttachmentInline(admin.TabularInline):
    """
    Inline para adjuntos de mensaje.
    """
    model = MessageAttachment
    extra = 0
    readonly_fields = ['file_url', 'file_name', 'file_type', 'file_size', 'created_at']
    fields = ['file_name', 'file_type', 'file_size', 'file_url']


class MessageReactionInline(admin.TabularInline):
    """
    Inline para reacciones de mensaje.
    """
    model = MessageReaction
    extra = 0
    readonly_fields = ['user', 'emoji', 'created_at']
    fields = ['user', 'emoji', 'created_at']
    autocomplete_fields = ['user']


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    """
    Admin para mensajes.
    """

    list_display = [
        'content_preview',
        'sender_display',
        'conversation_link',
        'message_type_badge',
        'attachment_count',
        'reaction_count',
        'is_edited_badge',
        'created_at',
    ]

    list_filter = [
        'message_type',
        'is_edited',
        'created_at',
    ]

    search_fields = [
        'content',
        'sender__email',
        'sender__first_name',
        'sender__last_name',
        'conversation__title',
    ]

    readonly_fields = [
        'uuid',
        'sender',
        'is_edited',
        'edited_at',
        'created_at',
        'updated_at',
        'content_display',
        'metadata_display',
    ]

    fieldsets = (
        ('Información Básica', {
            'fields': (
                'uuid',
                'conversation',
                'sender',
                'message_type',
            )
        }),
        ('Contenido', {
            'fields': (
                'content',
                'content_display',
                'metadata',
                'metadata_display',
            )
        }),
        ('Threading', {
            'fields': (
                'parent_message',
            )
        }),
        ('Estado', {
            'fields': (
                'is_edited',
                'edited_at',
            )
        }),
        ('Metadata', {
            'fields': (
                'created_at',
                'updated_at',
            )
        }),
    )

    autocomplete_fields = ['conversation', 'sender', 'parent_message']
    inlines = [MessageAttachmentInline, MessageReactionInline]

    def content_preview(self, obj):
        """Muestra preview del contenido."""
        preview = obj.content[:100] if obj.content else '[Sin contenido]'
        return format_html(
            '<div style="max-width: 300px; overflow: hidden; text-overflow: ellipsis;">{}</div>',
            preview
        )
    content_preview.short_description = 'Contenido'

    def sender_display(self, obj):
        """Muestra remitente."""
        return format_html(
            '<strong>{}</strong><br/><small>{}</small>',
            obj.sender.get_full_name(),
            obj.sender.email
        )
    sender_display.short_description = 'Remitente'

    def conversation_link(self, obj):
        """Muestra link a conversación."""
        title = obj.conversation.title or f"Conversación {obj.conversation.uuid}"
        return format_html(
            '<a href="/admin/messaging/conversation/{}/change/">{}</a>',
            obj.conversation.id,
            title
        )
    conversation_link.short_description = 'Conversación'

    def message_type_badge(self, obj):
        """Muestra badge del tipo."""
        colors = {
            'text': '#6c757d',
            'image': '#17a2b8',
            'video': '#6610f2',
            'audio': '#ffc107',
            'file': '#28a745',
            'location': '#dc3545',
            'system': '#343a40',
        }
        color = colors.get(obj.message_type, '#6c757d')
        return format_html(
            '<span style="background-color: {}; color: white; '
            'padding: 3px 8px; border-radius: 3px; font-size: 11px;">{}</span>',
            color,
            obj.get_message_type_display()
        )
    message_type_badge.short_description = 'Tipo'

    def attachment_count(self, obj):
        """Muestra número de adjuntos."""
        count = obj.attachments.count()
        if count > 0:
            return format_html(
                '<span style="color: #007bff;">📎 {}</span>',
                count
            )
        return '-'
    attachment_count.short_description = 'Adjuntos'

    def reaction_count(self, obj):
        """Muestra número de reacciones."""
        count = obj.reactions.count()
        if count > 0:
            # Mostrar emojis de reacciones
            reactions = obj.reactions.values_list('emoji', flat=True)[:5]
            emojis = ''.join(reactions)
            return format_html(
                '<span title="{} reacciones">{}</span>',
                count,
                emojis
            )
        return '-'
    reaction_count.short_description = 'Reacciones'

    def is_edited_badge(self, obj):
        """Muestra si fue editado."""
        if obj.is_edited:
            return format_html(
                '<span style="color: #ffc107;" title="Editado el {}">Editado</span>',
                obj.edited_at.strftime('%Y-%m-%d %H:%M') if obj.edited_at else ''
            )
        return '-'
    is_edited_badge.short_description = 'Edición'

    def content_display(self, obj):
        """Muestra contenido formateado."""
        return format_html(
            '<div style="background-color: #f8f9fa; padding: 10px; '
            'border-radius: 5px; white-space: pre-wrap;">{}</div>',
            obj.content
        )
    content_display.short_description = 'Contenido Completo'

    def metadata_display(self, obj):
        """Muestra metadata formateado."""
        if obj.metadata:
            items = []
            for key, value in obj.metadata.items():
                items.append(f'<strong>{key}:</strong> {value}')

            return format_html(
                '<div style="background-color: #f8f9fa; padding: 10px; border-radius: 5px;">{}</div>',
                '<br/>'.join(items)
            )
        return 'Sin metadata'
    metadata_display.short_description = 'Metadata'


@admin.register(ConversationMember)
class ConversationMemberAdmin(admin.ModelAdmin):
    """
    Admin para miembros de conversación.
    """

    list_display = [
        'user_display',
        'conversation_link',
        'role_badge',
        'is_muted',
        'is_pinned',
        'unread_count_display',
        'last_read_at',
        'created_at',
    ]

    list_filter = [
        'role',
        'is_muted',
        'is_pinned',
        'created_at',
    ]

    search_fields = [
        'user__email',
        'user__first_name',
        'user__last_name',
        'conversation__title',
    ]

    readonly_fields = [
        'created_at',
        'unread_count_display',
    ]

    fieldsets = (
        ('Información', {
            'fields': (
                'conversation',
                'user',
                'role',
                'added_by',
            )
        }),
        ('Configuración', {
            'fields': (
                'is_muted',
                'is_pinned',
                'last_read_at',
            )
        }),
        ('Metadata', {
            'fields': (
                'created_at',
                'unread_count_display',
            )
        }),
    )

    autocomplete_fields = ['conversation', 'user', 'added_by']

    def user_display(self, obj):
        """Muestra usuario."""
        return obj.user.get_full_name()
    user_display.short_description = 'Usuario'

    def conversation_link(self, obj):
        """Muestra link a conversación."""
        title = obj.conversation.title or f"Conversación {obj.conversation.uuid}"
        return format_html(
            '<a href="/admin/messaging/conversation/{}/change/">{}</a>',
            obj.conversation.id,
            title
        )
    conversation_link.short_description = 'Conversación'

    def role_badge(self, obj):
        """Muestra badge del rol."""
        colors = {
            'admin': '#dc3545',
            'moderator': '#ffc107',
            'member': '#28a745',
        }
        color = colors.get(obj.role, '#6c757d')
        return format_html(
            '<span style="background-color: {}; color: white; '
            'padding: 3px 8px; border-radius: 3px; font-size: 11px;">{}</span>',
            color,
            obj.get_role_display()
        )
    role_badge.short_description = 'Rol'

    def unread_count_display(self, obj):
        """Muestra mensajes no leídos."""
        count = obj.get_unread_count()
        if count > 0:
            return format_html(
                '<span style="background-color: #dc3545; color: white; '
                'padding: 2px 6px; border-radius: 10px; font-size: 11px;">{}</span>',
                count
            )
        return '0'
    unread_count_display.short_description = 'No Leídos'


@admin.register(MessageAttachment)
class MessageAttachmentAdmin(admin.ModelAdmin):
    """
    Admin para adjuntos de mensajes.
    """

    list_display = [
        'file_name',
        'file_type_badge',
        'file_size_display',
        'message_link',
        'created_at',
    ]

    list_filter = [
        'file_type',
        'created_at',
    ]

    search_fields = [
        'file_name',
        'message__content',
    ]

    readonly_fields = ['created_at', 'file_size_mb']

    autocomplete_fields = ['message']

    def file_type_badge(self, obj):
        """Muestra badge del tipo."""
        colors = {
            'image': '#17a2b8',
            'video': '#6610f2',
            'audio': '#ffc107',
            'document': '#28a745',
            'other': '#6c757d',
        }
        color = colors.get(obj.file_type, '#6c757d')
        return format_html(
            '<span style="background-color: {}; color: white; '
            'padding: 3px 8px; border-radius: 3px; font-size: 11px;">{}</span>',
            color,
            obj.get_file_type_display()
        )
    file_type_badge.short_description = 'Tipo'

    def file_size_display(self, obj):
        """Muestra tamaño."""
        mb = obj.get_file_size_mb()
        if mb:
            return f'{mb} MB'
        return '-'
    file_size_display.short_description = 'Tamaño'

    def file_size_mb(self, obj):
        """Muestra tamaño en MB."""
        return obj.get_file_size_mb()
    file_size_mb.short_description = 'Tamaño (MB)'

    def message_link(self, obj):
        """Muestra link al mensaje."""
        return format_html(
            '<a href="/admin/messaging/message/{}/change/">Ver mensaje</a>',
            obj.message.id
        )
    message_link.short_description = 'Mensaje'


@admin.register(MessageReaction)
class MessageReactionAdmin(admin.ModelAdmin):
    """
    Admin para reacciones.
    """

    list_display = [
        'emoji_display',
        'user_display',
        'message_preview',
        'created_at',
    ]

    list_filter = [
        'emoji',
        'created_at',
    ]

    search_fields = [
        'user__email',
        'message__content',
    ]

    readonly_fields = ['created_at']

    autocomplete_fields = ['message', 'user']

    def emoji_display(self, obj):
        """Muestra emoji grande."""
        return format_html(
            '<span style="font-size: 24px;">{}</span>',
            obj.emoji
        )
    emoji_display.short_description = 'Emoji'

    def user_display(self, obj):
        """Muestra usuario."""
        return obj.user.get_full_name()
    user_display.short_description = 'Usuario'

    def message_preview(self, obj):
        """Muestra preview del mensaje."""
        preview = obj.message.content[:50] if obj.message.content else '[Sin contenido]'
        return format_html(
            '<a href="/admin/messaging/message/{}/change/">{}</a>',
            obj.message.id,
            preview
        )
    message_preview.short_description = 'Mensaje'


@admin.register(TypingIndicator)
class TypingIndicatorAdmin(admin.ModelAdmin):
    """
    Admin para indicadores de escritura.
    """

    list_display = [
        'user_display',
        'conversation_link',
        'started_at',
        'is_recent_badge',
    ]

    list_filter = [
        'started_at',
    ]

    search_fields = [
        'user__email',
        'conversation__title',
    ]

    readonly_fields = ['started_at']

    autocomplete_fields = ['conversation', 'user']

    def user_display(self, obj):
        """Muestra usuario."""
        return obj.user.get_full_name()
    user_display.short_description = 'Usuario'

    def conversation_link(self, obj):
        """Muestra link a conversación."""
        title = obj.conversation.title or f"Conversación {obj.conversation.uuid}"
        return format_html(
            '<a href="/admin/messaging/conversation/{}/change/">{}</a>',
            obj.conversation.id,
            title
        )
    conversation_link.short_description = 'Conversación'

    def is_recent_badge(self, obj):
        """Muestra si es reciente."""
        if obj.is_recent():
            return format_html(
                '<span style="color: #28a745;">✓ Activo</span>'
            )
        return format_html(
            '<span style="color: #6c757d;">○ Inactivo</span>'
        )
    is_recent_badge.short_description = 'Estado'
