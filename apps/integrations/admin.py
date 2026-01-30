"""
Admin para la app de integraciones.
"""

from django.contrib import admin
from django.utils.html import format_html

from apps.integrations.models import (
    CalendarSubscription,
    ImportedEvent,
    ContactSubscription,
)


@admin.register(CalendarSubscription)
class CalendarSubscriptionAdmin(admin.ModelAdmin):
    """Admin para CalendarSubscription."""

    list_display = [
        'id',
        'user',
        'calendar_name',
        'calendar_id',
        'is_active',
        'sync_enabled',
        'webhook_status_display',
        'last_synced_at',
        'error_count',
    ]
    list_filter = ['is_active', 'sync_enabled', 'created_at']
    search_fields = ['user__email', 'calendar_id', 'calendar_name']
    readonly_fields = [
        'sync_token',
        'webhook_channel_id',
        'webhook_resource_id',
        'webhook_expiration',
        'last_synced_at',
        'error_count',
        'last_error',
        'created_at',
        'updated_at',
    ]
    raw_id_fields = ['user']

    fieldsets = (
        ('General', {
            'fields': ('user', 'calendar_id', 'calendar_name', 'is_active', 'sync_enabled')
        }),
        ('Sincronización', {
            'fields': ('sync_token', 'last_synced_at')
        }),
        ('Webhook', {
            'fields': (
                'webhook_channel_id',
                'webhook_resource_id',
                'webhook_expiration'
            )
        }),
        ('Errores', {
            'fields': ('error_count', 'last_error'),
            'classes': ('collapse',)
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def webhook_status_display(self, obj):
        """Muestra estado del webhook con colores."""
        if obj.has_valid_webhook():
            return format_html(
                '<span style="color: green;">● Activo</span>'
            )
        elif obj.webhook_channel_id:
            return format_html(
                '<span style="color: orange;">● Expirado</span>'
            )
        return format_html(
            '<span style="color: gray;">○ Sin webhook</span>'
        )
    webhook_status_display.short_description = 'Webhook'


@admin.register(ImportedEvent)
class ImportedEventAdmin(admin.ModelAdmin):
    """Admin para ImportedEvent."""

    list_display = [
        'id',
        'summary_truncated',
        'subscription',
        'start_datetime',
        'import_status_display',
        'tour',
        'imported_as_type',
        'giras_processed',
    ]
    list_filter = [
        'import_status',
        'imported_as_type',
        'giras_processed',
        'all_day',
        'is_recurring',
        'subscription__user',
    ]
    search_fields = ['summary', 'description', 'location', 'google_event_id']
    readonly_fields = [
        'google_event_id',
        'google_calendar_id',
        'google_etag',
        'google_html_link',
        'google_ical_uid',
        'google_created_at',
        'google_updated_at',
        'extended_properties',
        'created_at',
        'updated_at',
    ]
    raw_id_fields = ['subscription', 'tour', 'imported_event', 'imported_activity']
    date_hierarchy = 'start_datetime'

    fieldsets = (
        ('Identificación', {
            'fields': (
                'subscription',
                'google_event_id',
                'google_calendar_id',
                'google_html_link'
            )
        }),
        ('Contenido', {
            'fields': ('summary', 'description', 'location')
        }),
        ('Fechas', {
            'fields': (
                'start_datetime',
                'end_datetime',
                'all_day',
                'timezone'
            )
        }),
        ('Recurrencia', {
            'fields': ('is_recurring', 'recurring_event_id', 'recurrence_rule'),
            'classes': ('collapse',)
        }),
        ('Estado de Importación', {
            'fields': (
                'import_status',
                'tour',
                'imported_as_type',
                'imported_event',
                'imported_activity',
                'giras_processed'
            )
        }),
        ('Datos de Google', {
            'fields': (
                'google_etag',
                'google_ical_uid',
                'google_created_at',
                'google_updated_at',
                'extended_properties'
            ),
            'classes': ('collapse',)
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def summary_truncated(self, obj):
        """Muestra summary truncado."""
        if len(obj.summary) > 50:
            return f"{obj.summary[:50]}..."
        return obj.summary
    summary_truncated.short_description = 'Summary'

    def import_status_display(self, obj):
        """Muestra estado con colores."""
        colors = {
            'pending': 'gray',
            'assigned': 'blue',
            'ambiguous': 'orange',
            'no_match': 'red',
            'imported': 'green',
            'ignored': 'gray',
        }
        color = colors.get(obj.import_status, 'gray')
        return format_html(
            '<span style="color: {};">●</span> {}',
            color,
            obj.get_import_status_display()
        )
    import_status_display.short_description = 'Estado'


@admin.register(ContactSubscription)
class ContactSubscriptionAdmin(admin.ModelAdmin):
    """Admin para ContactSubscription."""

    list_display = [
        'id',
        'user',
        'is_active',
        'sync_enabled',
        'last_synced_at',
        'error_count',
    ]
    list_filter = ['is_active', 'sync_enabled', 'created_at']
    search_fields = ['user__email']
    readonly_fields = [
        'sync_token',
        'last_synced_at',
        'error_count',
        'last_error',
        'created_at',
        'updated_at',
    ]
    raw_id_fields = ['user']

    fieldsets = (
        ('General', {
            'fields': ('user', 'is_active', 'sync_enabled')
        }),
        ('Sincronización', {
            'fields': ('sync_token', 'last_synced_at')
        }),
        ('Errores', {
            'fields': ('error_count', 'last_error'),
            'classes': ('collapse',)
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
