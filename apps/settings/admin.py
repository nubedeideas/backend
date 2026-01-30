"""
Configuración de Django Admin para Configuración.
"""

from django.contrib import admin
from django.utils.html import format_html
from .models import (
    UserPreference,
    AppSetting,
    TourSetting,
    NotificationPreference,
    IntegrationSetting,
    FeatureFlag,
)


@admin.register(UserPreference)
class UserPreferenceAdmin(admin.ModelAdmin):
    """
    Admin para preferencias de usuario.
    """

    list_display = [
        'user_display',
        'language',
        'timezone',
        'theme_badge',
        'notifications_badge',
        'created_at',
    ]

    list_filter = [
        'language',
        'theme',
        'notifications_enabled',
        'profile_visibility',
        'created_at',
    ]

    search_fields = [
        'user__email',
        'user__first_name',
        'user__last_name',
    ]

    readonly_fields = [
        'uuid',
        'created_at',
        'updated_at',
    ]

    fieldsets = (
        ('Usuario', {
            'fields': ('uuid', 'user')
        }),
        ('Regional', {
            'fields': (
                'language',
                'timezone',
                'date_format',
                'time_format',
            )
        }),
        ('Apariencia', {
            'fields': ('theme',)
        }),
        ('Notificaciones', {
            'fields': (
                'notifications_enabled',
                'email_notifications',
                'push_notifications',
                'sms_notifications',
                'notification_sound',
                'desktop_notifications',
            )
        }),
        ('Privacidad', {
            'fields': (
                'profile_visibility',
                'show_online_status',
            )
        }),
        ('Contenido', {
            'fields': (
                'items_per_page',
                'default_view',
            )
        }),
        ('Personalización', {
            'fields': ('custom_settings',),
            'classes': ('collapse',),
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at')
        }),
    )

    autocomplete_fields = ['user']

    def user_display(self, obj):
        """Muestra usuario."""
        return format_html(
            '<strong>{}</strong><br/><small>{}</small>',
            obj.user.get_full_name(),
            obj.user.email
        )
    user_display.short_description = 'Usuario'

    def theme_badge(self, obj):
        """Muestra badge del tema."""
        colors = {
            'light': '#ffc107',
            'dark': '#343a40',
            'auto': '#17a2b8',
        }
        color = colors.get(obj.theme, '#6c757d')
        return format_html(
            '<span style="background-color: {}; color: white; '
            'padding: 3px 8px; border-radius: 3px; font-size: 11px;">{}</span>',
            color,
            obj.get_theme_display()
        )
    theme_badge.short_description = 'Tema'

    def notifications_badge(self, obj):
        """Muestra estado de notificaciones."""
        if obj.notifications_enabled:
            count = sum([
                obj.email_notifications,
                obj.push_notifications,
                obj.sms_notifications,
                obj.desktop_notifications,
            ])
            return format_html(
                '<span style="color: #28a745;">✓ Habilitadas ({}/4)</span>',
                count
            )
        return format_html(
            '<span style="color: #dc3545;">✗ Deshabilitadas</span>'
        )
    notifications_badge.short_description = 'Notificaciones'


@admin.register(AppSetting)
class AppSettingAdmin(admin.ModelAdmin):
    """
    Admin para configuraciones de aplicación.
    """

    list_display = [
        'key',
        'value_preview',
        'value_type_badge',
        'category_badge',
        'is_public_badge',
        'is_editable_badge',
        'created_at',
    ]

    list_filter = [
        'category',
        'value_type',
        'is_public',
        'is_editable',
        'created_at',
    ]

    search_fields = [
        'key',
        'value',
        'description',
    ]

    readonly_fields = [
        'uuid',
        'created_at',
        'updated_at',
        'typed_value_display',
    ]

    fieldsets = (
        ('Información', {
            'fields': (
                'uuid',
                'key',
                'value',
                'typed_value_display',
                'value_type',
            )
        }),
        ('Clasificación', {
            'fields': (
                'category',
                'description',
            )
        }),
        ('Opciones', {
            'fields': (
                'is_public',
                'is_editable',
            )
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at')
        }),
    )

    def value_preview(self, obj):
        """Muestra preview del valor."""
        value_str = str(obj.value)
        if len(value_str) > 50:
            return format_html(
                '<span title="{}">{}</span>',
                value_str,
                value_str[:50] + '...'
            )
        return value_str
    value_preview.short_description = 'Valor'

    def value_type_badge(self, obj):
        """Muestra badge del tipo."""
        colors = {
            'string': '#6c757d',
            'integer': '#007bff',
            'float': '#17a2b8',
            'boolean': '#28a745',
            'json': '#ffc107',
        }
        color = colors.get(obj.value_type, '#6c757d')
        return format_html(
            '<span style="background-color: {}; color: white; '
            'padding: 3px 8px; border-radius: 3px; font-size: 11px;">{}</span>',
            color,
            obj.get_value_type_display()
        )
    value_type_badge.short_description = 'Tipo'

    def category_badge(self, obj):
        """Muestra badge de categoría."""
        colors = {
            'general': '#6c757d',
            'security': '#dc3545',
            'email': '#007bff',
            'notifications': '#ffc107',
            'storage': '#17a2b8',
            'api': '#28a745',
            'features': '#6610f2',
        }
        color = colors.get(obj.category, '#6c757d')
        return format_html(
            '<span style="background-color: {}; color: white; '
            'padding: 3px 8px; border-radius: 3px; font-size: 11px;">{}</span>',
            color,
            obj.get_category_display()
        )
    category_badge.short_description = 'Categoría'

    def is_public_badge(self, obj):
        """Muestra si es pública."""
        if obj.is_public:
            return format_html('<span style="color: #28a745;">✓ Pública</span>')
        return format_html('<span style="color: #6c757d;">○ Privada</span>')
    is_public_badge.short_description = 'Visibilidad'

    def is_editable_badge(self, obj):
        """Muestra si es editable."""
        if obj.is_editable:
            return format_html('<span style="color: #28a745;">✓ Editable</span>')
        return format_html('<span style="color: #dc3545;">✗ Bloqueada</span>')
    is_editable_badge.short_description = 'Edición'

    def typed_value_display(self, obj):
        """Muestra valor tipado."""
        try:
            typed_value = obj.get_typed_value()
            return format_html(
                '<div style="background-color: #f8f9fa; padding: 10px; border-radius: 5px;">'
                '<strong>Tipo:</strong> {}<br/>'
                '<strong>Valor:</strong> {}'
                '</div>',
                type(typed_value).__name__,
                typed_value
            )
        except Exception as e:
            return format_html(
                '<span style="color: #dc3545;">Error: {}</span>',
                str(e)
            )
    typed_value_display.short_description = 'Valor Tipado'

    @admin.action(description='Marcar como público')
    def mark_as_public(self, request, queryset):
        """Marca configuraciones como públicas."""
        count = queryset.update(is_public=True)
        self.message_user(request, f'{count} configuración(es) marcada(s) como pública(s).')

    @admin.action(description='Marcar como privado')
    def mark_as_private(self, request, queryset):
        """Marca configuraciones como privadas."""
        count = queryset.update(is_public=False)
        self.message_user(request, f'{count} configuración(es) marcada(s) como privada(s).')

    actions = [mark_as_public, mark_as_private]


@admin.register(TourSetting)
class TourSettingAdmin(admin.ModelAdmin):
    """
    Admin para configuraciones de tour.
    """

    list_display = [
        'tour_link',
        'key',
        'value_preview',
        'setting_type_badge',
        'created_at',
    ]

    list_filter = [
        'setting_type',
        'created_at',
    ]

    search_fields = [
        'tour__name',
        'key',
        'value',
        'description',
    ]

    readonly_fields = [
        'uuid',
        'created_at',
        'updated_at',
    ]

    fieldsets = (
        ('Información', {
            'fields': (
                'uuid',
                'tour',
                'setting_type',
            )
        }),
        ('Configuración', {
            'fields': (
                'key',
                'value',
                'description',
            )
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at')
        }),
    )

    autocomplete_fields = ['tour']

    def tour_link(self, obj):
        """Muestra link al tour."""
        return format_html(
            '<a href="/admin/tours/tour/{}/change/">{}</a>',
            obj.tour.id,
            obj.tour.name
        )
    tour_link.short_description = 'Tour'

    def value_preview(self, obj):
        """Muestra preview del valor."""
        value_str = str(obj.value)
        if len(value_str) > 50:
            return value_str[:50] + '...'
        return value_str
    value_preview.short_description = 'Valor'

    def setting_type_badge(self, obj):
        """Muestra badge del tipo."""
        colors = {
            'general': '#6c757d',
            'budget': '#28a745',
            'scheduling': '#007bff',
            'communication': '#ffc107',
            'reporting': '#17a2b8',
        }
        color = colors.get(obj.setting_type, '#6c757d')
        return format_html(
            '<span style="background-color: {}; color: white; '
            'padding: 3px 8px; border-radius: 3px; font-size: 11px;">{}</span>',
            color,
            obj.get_setting_type_display()
        )
    setting_type_badge.short_description = 'Tipo'


@admin.register(NotificationPreference)
class NotificationPreferenceAdmin(admin.ModelAdmin):
    """
    Admin para preferencias de notificación.
    """

    list_display = [
        'user_display',
        'notification_type_display',
        'channels_enabled',
        'created_at',
    ]

    list_filter = [
        'notification_type',
        'email_enabled',
        'push_enabled',
        'sms_enabled',
        'in_app_enabled',
        'created_at',
    ]

    search_fields = [
        'user__email',
        'user__first_name',
        'user__last_name',
    ]

    readonly_fields = ['created_at']

    fieldsets = (
        ('Información', {
            'fields': (
                'user',
                'notification_type',
            )
        }),
        ('Canales', {
            'fields': (
                'email_enabled',
                'push_enabled',
                'sms_enabled',
                'in_app_enabled',
            )
        }),
        ('Metadata', {
            'fields': ('created_at',)
        }),
    )

    autocomplete_fields = ['user']

    def user_display(self, obj):
        """Muestra usuario."""
        return obj.user.get_full_name()
    user_display.short_description = 'Usuario'

    def notification_type_display(self, obj):
        """Muestra tipo de notificación."""
        return obj.get_notification_type_display()
    notification_type_display.short_description = 'Tipo'

    def channels_enabled(self, obj):
        """Muestra canales habilitados."""
        channels = []
        if obj.email_enabled:
            channels.append('📧')
        if obj.push_enabled:
            channels.append('📱')
        if obj.sms_enabled:
            channels.append('💬')
        if obj.in_app_enabled:
            channels.append('🔔')

        if channels:
            return format_html(' '.join(channels))
        return format_html('<span style="color: #6c757d;">Ninguno</span>')
    channels_enabled.short_description = 'Canales'


@admin.register(IntegrationSetting)
class IntegrationSettingAdmin(admin.ModelAdmin):
    """
    Admin para configuraciones de integración.
    """

    list_display = [
        'name',
        'integration_type_badge',
        'is_active_badge',
        'scope_display',
        'created_by_display',
        'created_at',
    ]

    list_filter = [
        'integration_type',
        'is_active',
        'created_at',
    ]

    search_fields = [
        'name',
        'tour__name',
    ]

    readonly_fields = [
        'uuid',
        'created_at',
        'updated_at',
    ]

    fieldsets = (
        ('Información', {
            'fields': (
                'uuid',
                'integration_type',
                'name',
            )
        }),
        ('Autenticación', {
            'fields': (
                'api_key',
                'api_secret',
                'webhook_url',
            )
        }),
        ('Configuración', {
            'fields': (
                'is_active',
                'config',
            )
        }),
        ('Alcance', {
            'fields': (
                'tour',
            )
        }),
        ('Metadata', {
            'fields': (
                'created_by',
                'created_at',
                'updated_at',
            )
        }),
    )

    autocomplete_fields = ['tour', 'created_by']

    def integration_type_badge(self, obj):
        """Muestra badge del tipo."""
        colors = {
            'email': '#007bff',
            'sms': '#28a745',
            'calendar': '#ffc107',
            'storage': '#17a2b8',
            'payment': '#dc3545',
            'analytics': '#6610f2',
            'social': '#fd7e14',
            'api': '#6c757d',
        }
        color = colors.get(obj.integration_type, '#6c757d')
        return format_html(
            '<span style="background-color: {}; color: white; '
            'padding: 3px 8px; border-radius: 3px; font-size: 11px;">{}</span>',
            color,
            obj.get_integration_type_display()
        )
    integration_type_badge.short_description = 'Tipo'

    def is_active_badge(self, obj):
        """Muestra si está activa."""
        if obj.is_active:
            return format_html('<span style="color: #28a745;">✓ Activa</span>')
        return format_html('<span style="color: #6c757d;">○ Inactiva</span>')
    is_active_badge.short_description = 'Estado'

    def scope_display(self, obj):
        """Muestra alcance."""
        if obj.tour:
            return format_html(
                '<a href="/admin/tours/tour/{}/change/">{}</a>',
                obj.tour.id,
                obj.tour.name
            )
        return format_html('<span style="color: #007bff;">Global</span>')
    scope_display.short_description = 'Alcance'

    def created_by_display(self, obj):
        """Muestra creador."""
        if obj.created_by:
            return obj.created_by.get_full_name()
        return '-'
    created_by_display.short_description = 'Creado por'

    @admin.action(description='Activar integraciones')
    def activate_integrations(self, request, queryset):
        """Activa integraciones."""
        count = queryset.update(is_active=True)
        self.message_user(request, f'{count} integración(es) activada(s).')

    @admin.action(description='Desactivar integraciones')
    def deactivate_integrations(self, request, queryset):
        """Desactiva integraciones."""
        count = queryset.update(is_active=False)
        self.message_user(request, f'{count} integración(es) desactivada(s).')

    actions = [activate_integrations, deactivate_integrations]


@admin.register(FeatureFlag)
class FeatureFlagAdmin(admin.ModelAdmin):
    """
    Admin para feature flags.
    """

    list_display = [
        'name_with_status',
        'key',
        'rollout_badge',
        'enabled_count',
        'created_at',
    ]

    list_filter = [
        'is_enabled',
        'created_at',
    ]

    search_fields = [
        'name',
        'key',
        'description',
    ]

    readonly_fields = [
        'uuid',
        'created_at',
        'updated_at',
        'enabled_tours_display',
        'enabled_users_display',
    ]

    fieldsets = (
        ('Información', {
            'fields': (
                'uuid',
                'name',
                'key',
                'description',
            )
        }),
        ('Estado', {
            'fields': (
                'is_enabled',
                'rollout_percentage',
            )
        }),
        ('Habilitación Selectiva', {
            'fields': (
                'enabled_for_tours',
                'enabled_tours_display',
                'enabled_for_users',
                'enabled_users_display',
            )
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at')
        }),
    )

    filter_horizontal = ['enabled_for_tours', 'enabled_for_users']

    def name_with_status(self, obj):
        """Muestra nombre con estado."""
        if obj.is_enabled:
            icon = '✓'
            color = '#28a745'
        else:
            icon = '✗'
            color = '#6c757d'

        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span> {}',
            color,
            icon,
            obj.name
        )
    name_with_status.short_description = 'Nombre'

    def rollout_badge(self, obj):
        """Muestra badge de rollout."""
        if obj.is_enabled:
            return format_html(
                '<span style="background-color: #28a745; color: white; '
                'padding: 3px 8px; border-radius: 3px; font-size: 11px;">100%</span>'
            )
        elif obj.rollout_percentage > 0:
            return format_html(
                '<span style="background-color: #ffc107; color: #000; '
                'padding: 3px 8px; border-radius: 3px; font-size: 11px;">{}%</span>',
                obj.rollout_percentage
            )
        else:
            return format_html(
                '<span style="background-color: #6c757d; color: white; '
                'padding: 3px 8px; border-radius: 3px; font-size: 11px;">0%</span>'
            )
    rollout_badge.short_description = 'Rollout'

    def enabled_count(self, obj):
        """Muestra conteo de habilitaciones."""
        tours = obj.enabled_for_tours.count()
        users = obj.enabled_for_users.count()

        return format_html(
            '<span title="Tours">{} 🎪</span> | <span title="Usuarios">{} 👥</span>',
            tours,
            users
        )
    enabled_count.short_description = 'Habilitado para'

    def enabled_tours_display(self, obj):
        """Muestra tours habilitados."""
        tours = obj.enabled_for_tours.all()[:10]
        if tours:
            items = [f'<li>{tour.name}</li>' for tour in tours]
            result = f'<ul style="margin: 0; padding-left: 20px;">{"".join(items)}</ul>'

            if obj.enabled_for_tours.count() > 10:
                result += f'<small>... y {obj.enabled_for_tours.count() - 10} más</small>'

            return format_html(result)
        return 'Ninguno'
    enabled_tours_display.short_description = 'Tours Habilitados'

    def enabled_users_display(self, obj):
        """Muestra usuarios habilitados."""
        users = obj.enabled_for_users.all()[:10]
        if users:
            items = [f'<li>{user.get_full_name()}</li>' for user in users]
            result = f'<ul style="margin: 0; padding-left: 20px;">{"".join(items)}</ul>'

            if obj.enabled_for_users.count() > 10:
                result += f'<small>... y {obj.enabled_for_users.count() - 10} más</small>'

            return format_html(result)
        return 'Ninguno'
    enabled_users_display.short_description = 'Usuarios Habilitados'

    @admin.action(description='Habilitar features')
    def enable_features(self, request, queryset):
        """Habilita features."""
        count = queryset.update(is_enabled=True)
        self.message_user(request, f'{count} feature(s) habilitado(s).')

    @admin.action(description='Deshabilitar features')
    def disable_features(self, request, queryset):
        """Deshabilita features."""
        count = queryset.update(is_enabled=False)
        self.message_user(request, f'{count} feature(s) deshabilitado(s).')

    @admin.action(description='Rollout 50%%')
    def set_rollout_50(self, request, queryset):
        """Establece rollout al 50%."""
        count = queryset.update(rollout_percentage=50, is_enabled=False)
        self.message_user(request, f'{count} feature(s) con rollout al 50%.')

    actions = [enable_features, disable_features, set_rollout_50]
