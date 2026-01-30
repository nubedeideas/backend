"""
Configuración del admin de Django para el módulo de Notificaciones.
"""

from django.contrib import admin
from django.utils.html import format_html
from .models import (
    Notification,
    NotificationTemplate,
    NotificationRecipient,
    NotificationRule
)


@admin.register(NotificationTemplate)
class NotificationTemplateAdmin(admin.ModelAdmin):
    """Admin para NotificationTemplate."""
    list_display = ['name', 'notification_type', 'channel', 'is_active', 'created_at']
    list_filter = ['notification_type', 'channel', 'is_active', 'created_at']
    search_fields = ['name', 'subject', 'body']
    prepopulated_fields = {'slug': ('name',)}
    readonly_fields = ['uuid', 'created_at', 'updated_at']

    fieldsets = (
        ('Información Básica', {
            'fields': ('name', 'slug', 'notification_type', 'channel', 'is_active')
        }),
        ('Contenido', {
            'fields': ('subject', 'body', 'variables')
        }),
        ('Metadata', {
            'fields': ('uuid', 'created_by', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


class NotificationRecipientInline(admin.TabularInline):
    """Inline para destinatarios."""
    model = NotificationRecipient
    extra = 0
    fields = ['user', 'email', 'phone', 'status', 'sent_at', 'read_at']
    readonly_fields = ['sent_at', 'read_at']


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    """Admin para Notification."""
    list_display = [
        'title',
        'notification_type',
        'channel',
        'priority_badge',
        'status_badge',
        'sender',
        'recipient_count',
        'scheduled_for',
        'sent_at'
    ]
    list_filter = ['status', 'notification_type', 'channel', 'priority', 'created_at']
    search_fields = ['title', 'message']
    readonly_fields = ['uuid', 'created_at', 'updated_at', 'sent_at']
    date_hierarchy = 'created_at'
    inlines = [NotificationRecipientInline]

    fieldsets = (
        ('Información Básica', {
            'fields': ('title', 'message', 'notification_type', 'channel', 'priority', 'status')
        }),
        ('Relaciones', {
            'fields': ('tour', 'event', 'template', 'sender')
        }),
        ('Programación', {
            'fields': ('scheduled_for', 'sent_at')
        }),
        ('Metadata', {
            'fields': ('uuid', 'metadata', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def priority_badge(self, obj):
        """Muestra prioridad como badge."""
        colors = {
            'low': '#6B7280',
            'normal': '#3B82F6',
            'high': '#F59E0B',
            'urgent': '#EF4444',
        }
        color = colors.get(obj.priority, '#6B7280')
        return format_html(
            '<span style="background-color: {}; padding: 5px 10px; color: white; border-radius: 3px;">{}</span>',
            color,
            obj.get_priority_display()
        )
    priority_badge.short_description = 'Prioridad'

    def status_badge(self, obj):
        """Muestra estado como badge."""
        colors = {
            'draft': '#6B7280',
            'scheduled': '#3B82F6',
            'sending': '#F59E0B',
            'sent': '#10B981',
            'failed': '#EF4444',
            'cancelled': '#6B7280',
        }
        color = colors.get(obj.status, '#6B7280')
        return format_html(
            '<span style="background-color: {}; padding: 5px 10px; color: white; border-radius: 3px;">{}</span>',
            color,
            obj.get_status_display()
        )
    status_badge.short_description = 'Estado'

    def recipient_count(self, obj):
        """Muestra el número de destinatarios."""
        count = obj.recipients.count()
        return format_html('<strong>{}</strong>', count)
    recipient_count.short_description = 'Destinatarios'


@admin.register(NotificationRule)
class NotificationRuleAdmin(admin.ModelAdmin):
    """Admin para NotificationRule."""
    list_display = ['name', 'trigger', 'template', 'recipients_type', 'is_active', 'tour']
    list_filter = ['trigger', 'recipients_type', 'is_active', 'created_at']
    search_fields = ['name', 'description']
    readonly_fields = ['uuid', 'created_at', 'updated_at']

    fieldsets = (
        ('Información Básica', {
            'fields': ('name', 'description', 'is_active')
        }),
        ('Configuración', {
            'fields': ('trigger', 'condition', 'template', 'recipients_type', 'send_delay')
        }),
        ('Relaciones', {
            'fields': ('tour', 'created_by')
        }),
        ('Metadata', {
            'fields': ('uuid', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
