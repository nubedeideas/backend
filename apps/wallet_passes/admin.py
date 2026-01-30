"""
Configuración de Django Admin para Wallet Passes.
"""

from django.contrib import admin
from django.utils.html import format_html
from django.utils import timezone
from .models import WalletPassTemplate, WalletPass, WalletPassUpdate


@admin.register(WalletPassTemplate)
class WalletPassTemplateAdmin(admin.ModelAdmin):
    """
    Admin para templates de pases digitales.
    """

    list_display = [
        'name',
        'pass_type',
        'organization_name',
        'colored_barcode_format',
        'is_active_badge',
        'pass_count',
        'tour_link',
        'created_at',
    ]

    list_filter = [
        'pass_type',
        'is_active',
        'barcode_format',
        'created_at',
    ]

    search_fields = [
        'name',
        'organization_name',
        'description',
        'tour__name',
    ]

    readonly_fields = [
        'uuid',
        'created_at',
        'updated_at',
        'pass_count',
        'color_preview',
    ]

    fieldsets = (
        ('Información Básica', {
            'fields': (
                'uuid',
                'name',
                'pass_type',
                'description',
                'organization_name',
                'tour',
                'is_active',
            )
        }),
        ('Diseño y Colores', {
            'fields': (
                'background_color',
                'foreground_color',
                'label_color',
                'color_preview',
            )
        }),
        ('Imágenes', {
            'fields': (
                'logo_text',
                'logo_image',
                'icon_image',
                'strip_image',
            )
        }),
        ('Configuración', {
            'fields': (
                'barcode_format',
                'max_distance',
                'custom_fields',
            )
        }),
        ('Metadata', {
            'fields': (
                'created_by',
                'created_at',
                'updated_at',
                'pass_count',
            )
        }),
    )

    autocomplete_fields = ['tour', 'created_by']

    def is_active_badge(self, obj):
        """Muestra badge de activo/inactivo."""
        if obj.is_active:
            return format_html(
                '<span style="background-color: #28a745; color: white; '
                'padding: 3px 10px; border-radius: 3px;">Activo</span>'
            )
        return format_html(
            '<span style="background-color: #6c757d; color: white; '
            'padding: 3px 10px; border-radius: 3px;">Inactivo</span>'
        )
    is_active_badge.short_description = 'Estado'

    def pass_count(self, obj):
        """Muestra número de pases generados."""
        count = obj.passes.count()
        return format_html(
            '<span style="font-weight: bold; color: #007bff;">{}</span>',
            count
        )
    pass_count.short_description = 'Pases Generados'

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

    def colored_barcode_format(self, obj):
        """Muestra el formato de código con color."""
        colors = {
            'qr': '#28a745',
            'pdf417': '#007bff',
            'aztec': '#ffc107',
            'code128': '#dc3545',
        }
        color = colors.get(obj.barcode_format, '#6c757d')
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>',
            color,
            obj.get_barcode_format_display()
        )
    colored_barcode_format.short_description = 'Formato de Código'

    def color_preview(self, obj):
        """Muestra preview de colores."""
        return format_html(
            '<div style="display: flex; gap: 10px;">'
            '<div style="width: 50px; height: 30px; background-color: {}; '
            'border: 1px solid #ddd;" title="Fondo"></div>'
            '<div style="width: 50px; height: 30px; background-color: {}; '
            'border: 1px solid #ddd;" title="Texto"></div>'
            '<div style="width: 50px; height: 30px; background-color: {}; '
            'border: 1px solid #ddd;" title="Etiquetas"></div>'
            '</div>',
            obj.background_color,
            obj.foreground_color,
            obj.label_color
        )
    color_preview.short_description = 'Preview de Colores'


class WalletPassUpdateInline(admin.TabularInline):
    """
    Inline para mostrar actualizaciones de pases.
    """
    model = WalletPassUpdate
    extra = 0
    can_delete = False
    readonly_fields = ['update_type', 'description', 'created_at', 'created_by']
    fields = ['update_type', 'description', 'created_at', 'created_by']

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(WalletPass)
class WalletPassAdmin(admin.ModelAdmin):
    """
    Admin para pases digitales.
    """

    list_display = [
        'serial_number',
        'holder_display',
        'event_link',
        'template_link',
        'status_badge',
        'validity_badge',
        'download_count',
        'scan_count',
        'issued_at',
        'expires_at',
    ]

    list_filter = [
        'status',
        'template__pass_type',
        'issued_at',
        'expires_at',
    ]

    search_fields = [
        'serial_number',
        'authentication_token',
        'holder_name',
        'holder_email',
        'user__email',
        'user__first_name',
        'user__last_name',
        'event__title',
    ]

    readonly_fields = [
        'uuid',
        'serial_number',
        'authentication_token',
        'pass_type_identifier',
        'issued_at',
        'last_updated',
        'download_count',
        'scan_count',
        'created_at',
        'updated_at',
        'validity_info',
        'qr_code_preview',
    ]

    fieldsets = (
        ('Información del Pase', {
            'fields': (
                'uuid',
                'template',
                'event',
                'user',
                'status',
            )
        }),
        ('Identificadores', {
            'fields': (
                'serial_number',
                'authentication_token',
                'pass_type_identifier',
                'barcode_message',
            )
        }),
        ('Datos del Titular', {
            'fields': (
                'holder_name',
                'holder_email',
                'seat_info',
            )
        }),
        ('Fechas', {
            'fields': (
                'issued_at',
                'expires_at',
                'redeemed_at',
                'last_updated',
            )
        }),
        ('Estadísticas', {
            'fields': (
                'download_count',
                'scan_count',
                'validity_info',
            )
        }),
        ('Metadata', {
            'fields': (
                'metadata',
                'created_at',
                'updated_at',
            ),
            'classes': ('collapse',),
        }),
    )

    autocomplete_fields = ['template', 'event', 'user']
    inlines = [WalletPassUpdateInline]

    actions = ['redeem_passes', 'revoke_passes', 'activate_passes']

    def holder_display(self, obj):
        """Muestra el nombre del titular."""
        if obj.user:
            return format_html(
                '<strong>{}</strong><br/><small>{}</small>',
                obj.user.get_full_name(),
                obj.user.email
            )
        return format_html(
            '<strong>{}</strong><br/><small>{}</small>',
            obj.holder_name or 'Sin nombre',
            obj.holder_email or 'Sin email'
        )
    holder_display.short_description = 'Titular'

    def event_link(self, obj):
        """Muestra link al evento."""
        return format_html(
            '<a href="/admin/events/event/{}/change/">{}</a><br/>'
            '<small>{}</small>',
            obj.event.id,
            obj.event.title,
            obj.event.date.strftime('%d/%m/%Y %H:%M')
        )
    event_link.short_description = 'Evento'

    def template_link(self, obj):
        """Muestra link al template."""
        return format_html(
            '<a href="/admin/wallet_passes/walletpasstemplate/{}/change/">{}</a>',
            obj.template.id,
            obj.template.name
        )
    template_link.short_description = 'Template'

    def status_badge(self, obj):
        """Muestra badge del estado."""
        colors = {
            'active': '#28a745',
            'redeemed': '#007bff',
            'expired': '#6c757d',
            'revoked': '#dc3545',
            'cancelled': '#ffc107',
        }
        color = colors.get(obj.status, '#6c757d')
        return format_html(
            '<span style="background-color: {}; color: white; '
            'padding: 3px 10px; border-radius: 3px; font-size: 11px;">{}</span>',
            color,
            obj.get_status_display()
        )
    status_badge.short_description = 'Estado'

    def validity_badge(self, obj):
        """Muestra badge de validez."""
        if obj.is_active():
            return format_html(
                '<span style="background-color: #28a745; color: white; '
                'padding: 3px 10px; border-radius: 3px; font-size: 11px;">Válido</span>'
            )
        elif obj.is_expired():
            return format_html(
                '<span style="background-color: #6c757d; color: white; '
                'padding: 3px 10px; border-radius: 3px; font-size: 11px;">Expirado</span>'
            )
        return format_html(
            '<span style="background-color: #dc3545; color: white; '
            'padding: 3px 10px; border-radius: 3px; font-size: 11px;">Inválido</span>'
        )
    validity_badge.short_description = 'Validez'

    def validity_info(self, obj):
        """Muestra información de validez."""
        info = []

        if obj.is_active():
            info.append('<span style="color: #28a745;">✓ Pase activo</span>')
        else:
            info.append('<span style="color: #dc3545;">✗ Pase inactivo</span>')

        if obj.is_expired():
            info.append('<span style="color: #dc3545;">✗ Pase expirado</span>')
        else:
            info.append('<span style="color: #28a745;">✓ No expirado</span>')

        if obj.can_be_redeemed():
            info.append('<span style="color: #28a745;">✓ Puede ser canjeado</span>')
        else:
            info.append('<span style="color: #dc3545;">✗ No puede ser canjeado</span>')

        return format_html('<br/>'.join(info))
    validity_info.short_description = 'Información de Validez'

    def qr_code_preview(self, obj):
        """Muestra preview del código QR."""
        # TODO: Implementar generación real de QR
        return format_html(
            '<div style="padding: 10px; border: 1px solid #ddd; '
            'background-color: #f8f9fa; text-align: center;">'
            '<strong>Serial Number:</strong> {}<br/>'
            '<strong>Barcode Message:</strong> {}<br/>'
            '<small>Preview de QR code aquí</small>'
            '</div>',
            obj.serial_number,
            obj.barcode_message
        )
    qr_code_preview.short_description = 'Preview de Código'

    def redeem_passes(self, request, queryset):
        """Acción para canjear múltiples pases."""
        count = 0
        for wallet_pass in queryset:
            if wallet_pass.can_be_redeemed():
                try:
                    wallet_pass.redeem()
                    count += 1
                except ValueError:
                    pass

        self.message_user(
            request,
            f'{count} pase(s) canjeado(s) exitosamente.'
        )
    redeem_passes.short_description = 'Canjear pases seleccionados'

    def revoke_passes(self, request, queryset):
        """Acción para revocar múltiples pases."""
        count = queryset.exclude(status='revoked').update(status='revoked')
        self.message_user(
            request,
            f'{count} pase(s) revocado(s) exitosamente.'
        )
    revoke_passes.short_description = 'Revocar pases seleccionados'

    def activate_passes(self, request, queryset):
        """Acción para activar múltiples pases."""
        count = queryset.filter(status='cancelled').update(status='active')
        self.message_user(
            request,
            f'{count} pase(s) activado(s) exitosamente.'
        )
    activate_passes.short_description = 'Activar pases seleccionados'


@admin.register(WalletPassUpdate)
class WalletPassUpdateAdmin(admin.ModelAdmin):
    """
    Admin para actualizaciones de pases.
    """

    list_display = [
        'wallet_pass_link',
        'update_type_badge',
        'description',
        'created_at',
        'created_by',
    ]

    list_filter = [
        'update_type',
        'created_at',
    ]

    search_fields = [
        'wallet_pass__serial_number',
        'description',
    ]

    readonly_fields = [
        'wallet_pass',
        'update_type',
        'description',
        'metadata',
        'created_at',
        'created_by',
    ]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def wallet_pass_link(self, obj):
        """Muestra link al pase."""
        return format_html(
            '<a href="/admin/wallet_passes/walletpass/{}/change/">{}</a>',
            obj.wallet_pass.id,
            obj.wallet_pass.serial_number
        )
    wallet_pass_link.short_description = 'Pase'

    def update_type_badge(self, obj):
        """Muestra badge del tipo de actualización."""
        colors = {
            'issued': '#28a745',
            'downloaded': '#007bff',
            'scanned': '#17a2b8',
            'redeemed': '#6610f2',
            'revoked': '#dc3545',
            'expired': '#6c757d',
            'updated': '#ffc107',
        }
        color = colors.get(obj.update_type, '#6c757d')
        return format_html(
            '<span style="background-color: {}; color: white; '
            'padding: 3px 10px; border-radius: 3px; font-size: 11px;">{}</span>',
            color,
            obj.get_update_type_display()
        )
    update_type_badge.short_description = 'Tipo'
