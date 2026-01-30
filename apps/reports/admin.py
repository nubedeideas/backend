"""
Configuración de Django Admin para Reportes.
"""

from django.contrib import admin
from django.utils.html import format_html
from django.utils import timezone
from .models import ReportTemplate, Report, ScheduledReport, ReportShare


@admin.register(ReportTemplate)
class ReportTemplateAdmin(admin.ModelAdmin):
    """
    Admin para templates de reportes.
    """

    list_display = [
        'name',
        'report_type',
        'export_format_badge',
        'is_public_badge',
        'is_favorite_badge',
        'report_count',
        'tour_link',
        'created_at',
    ]

    list_filter = [
        'report_type',
        'export_format',
        'is_public',
        'is_favorite',
        'created_at',
    ]

    search_fields = [
        'name',
        'description',
        'tour__name',
        'created_by__email',
    ]

    readonly_fields = [
        'uuid',
        'created_at',
        'updated_at',
        'report_count',
        'config_preview',
    ]

    fieldsets = (
        ('Información Básica', {
            'fields': (
                'uuid',
                'name',
                'description',
                'report_type',
                'tour',
            )
        }),
        ('Configuración', {
            'fields': (
                'filters',
                'columns',
                'aggregations',
                'grouping',
                'sorting',
                'export_format',
                'chart_config',
            )
        }),
        ('Opciones', {
            'fields': (
                'is_public',
                'is_favorite',
            )
        }),
        ('Metadata', {
            'fields': (
                'created_by',
                'created_at',
                'updated_at',
                'report_count',
                'config_preview',
            )
        }),
    )

    autocomplete_fields = ['tour', 'created_by']

    actions = ['mark_as_favorite', 'mark_as_public']

    def report_count(self, obj):
        """Muestra número de reportes generados."""
        count = obj.reports.count()
        return format_html(
            '<span style="font-weight: bold; color: #007bff;">{}</span>',
            count
        )
    report_count.short_description = 'Reportes Generados'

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

    def export_format_badge(self, obj):
        """Muestra badge del formato de exportación."""
        colors = {
            'pdf': '#dc3545',
            'csv': '#28a745',
            'excel': '#17a2b8',
            'json': '#ffc107',
        }
        color = colors.get(obj.export_format, '#6c757d')
        return format_html(
            '<span style="background-color: {}; color: white; '
            'padding: 3px 8px; border-radius: 3px; font-size: 11px;">{}</span>',
            color,
            obj.get_export_format_display()
        )
    export_format_badge.short_description = 'Formato'

    def is_public_badge(self, obj):
        """Muestra badge de público/privado."""
        if obj.is_public:
            return format_html(
                '<span style="background-color: #28a745; color: white; '
                'padding: 3px 8px; border-radius: 3px; font-size: 11px;">Público</span>'
            )
        return format_html(
            '<span style="background-color: #6c757d; color: white; '
            'padding: 3px 8px; border-radius: 3px; font-size: 11px;">Privado</span>'
        )
    is_public_badge.short_description = 'Visibilidad'

    def is_favorite_badge(self, obj):
        """Muestra estrella si es favorito."""
        if obj.is_favorite:
            return format_html('<span style="color: #ffc107; font-size: 16px;">★</span>')
        return format_html('<span style="color: #ddd; font-size: 16px;">☆</span>')
    is_favorite_badge.short_description = 'Fav'

    def config_preview(self, obj):
        """Muestra preview de la configuración."""
        return format_html(
            '<div style="background-color: #f8f9fa; padding: 10px; border-radius: 5px;">'
            '<strong>Columnas:</strong> {}<br/>'
            '<strong>Filtros:</strong> {} configurado(s)<br/>'
            '<strong>Agregaciones:</strong> {} configurada(s)'
            '</div>',
            len(obj.columns) if obj.columns else 0,
            len(obj.filters) if obj.filters else 0,
            len(obj.aggregations) if obj.aggregations else 0
        )
    config_preview.short_description = 'Preview de Configuración'

    def mark_as_favorite(self, request, queryset):
        """Marca templates como favoritos."""
        count = queryset.update(is_favorite=True)
        self.message_user(request, f'{count} template(s) marcado(s) como favorito.')
    mark_as_favorite.short_description = 'Marcar como favorito'

    def mark_as_public(self, request, queryset):
        """Marca templates como públicos."""
        count = queryset.update(is_public=True)
        self.message_user(request, f'{count} template(s) marcado(s) como público.')
    mark_as_public.short_description = 'Marcar como público'


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    """
    Admin para reportes.
    """

    list_display = [
        'name',
        'report_type',
        'status_badge',
        'template_link',
        'export_format',
        'row_count',
        'file_size_display',
        'download_count',
        'generated_at',
        'generated_by_display',
    ]

    list_filter = [
        'status',
        'report_type',
        'export_format',
        'generated_at',
        'created_at',
    ]

    search_fields = [
        'name',
        'template__name',
        'generated_by__email',
        'tour__name',
    ]

    readonly_fields = [
        'uuid',
        'status',
        'generated_at',
        'file_url',
        'file_size',
        'row_count',
        'generation_time',
        'download_count',
        'view_count',
        'created_at',
        'updated_at',
        'report_summary',
        'error_display',
    ]

    fieldsets = (
        ('Información Básica', {
            'fields': (
                'uuid',
                'name',
                'template',
                'report_type',
                'status',
                'tour',
            )
        }),
        ('Configuración', {
            'fields': (
                'filters',
                'columns',
                'aggregations',
                'grouping',
                'sorting',
                'export_format',
                'chart_config',
            ),
            'classes': ('collapse',),
        }),
        ('Datos Generados', {
            'fields': (
                'data',
                'summary',
                'report_summary',
                'row_count',
            ),
            'classes': ('collapse',),
        }),
        ('Archivo', {
            'fields': (
                'file_url',
                'file_size',
                'generation_time',
            )
        }),
        ('Estadísticas', {
            'fields': (
                'download_count',
                'view_count',
            )
        }),
        ('Error', {
            'fields': (
                'error_message',
                'error_display',
            ),
            'classes': ('collapse',),
        }),
        ('Metadata', {
            'fields': (
                'generated_by',
                'generated_at',
                'created_at',
                'updated_at',
            )
        }),
    )

    autocomplete_fields = ['template', 'tour', 'generated_by']

    actions = ['regenerate_reports', 'mark_as_failed']

    def status_badge(self, obj):
        """Muestra badge del estado."""
        colors = {
            'pending': '#6c757d',
            'processing': '#ffc107',
            'completed': '#28a745',
            'failed': '#dc3545',
        }
        color = colors.get(obj.status, '#6c757d')
        return format_html(
            '<span style="background-color: {}; color: white; '
            'padding: 3px 8px; border-radius: 3px; font-size: 11px;">{}</span>',
            color,
            obj.get_status_display()
        )
    status_badge.short_description = 'Estado'

    def template_link(self, obj):
        """Muestra link al template."""
        if obj.template:
            return format_html(
                '<a href="/admin/reports/reporttemplate/{}/change/">{}</a>',
                obj.template.id,
                obj.template.name
            )
        return 'Ad-hoc'
    template_link.short_description = 'Template'

    def file_size_display(self, obj):
        """Muestra tamaño del archivo."""
        if obj.file_size:
            mb = obj.file_size / (1024 * 1024)
            return f'{mb:.2f} MB'
        return '-'
    file_size_display.short_description = 'Tamaño'

    def generated_by_display(self, obj):
        """Muestra generador."""
        if obj.generated_by:
            return obj.generated_by.get_full_name()
        return '-'
    generated_by_display.short_description = 'Generado por'

    def report_summary(self, obj):
        """Muestra resumen del reporte."""
        if obj.summary:
            items = []
            for key, value in obj.summary.items():
                items.append(f'<strong>{key}:</strong> {value}')

            return format_html(
                '<div style="background-color: #f8f9fa; padding: 10px; border-radius: 5px;">{}</div>',
                '<br/>'.join(items)
            )
        return 'Sin resumen'
    report_summary.short_description = 'Resumen del Reporte'

    def error_display(self, obj):
        """Muestra error formateado."""
        if obj.error_message:
            return format_html(
                '<div style="background-color: #f8d7da; color: #721c24; '
                'padding: 10px; border-radius: 5px; border-left: 3px solid #dc3545;">'
                '<strong>Error:</strong><br/>{}'
                '</div>',
                obj.error_message
            )
        return 'Sin errores'
    error_display.short_description = 'Error'

    def regenerate_reports(self, request, queryset):
        """Regenera reportes seleccionados."""
        count = 0
        for report in queryset:
            # Crear nuevo reporte con la misma configuración
            new_report = Report.objects.create(
                template=report.template,
                name=f"{report.name} (Regenerado)",
                report_type=report.report_type,
                filters=report.filters,
                columns=report.columns,
                aggregations=report.aggregations,
                grouping=report.grouping,
                sorting=report.sorting,
                export_format=report.export_format,
                chart_config=report.chart_config,
                tour=report.tour,
                generated_by=report.generated_by,
                status='pending'
            )
            count += 1

        self.message_user(request, f'{count} reporte(s) creado(s) para regeneración.')
    regenerate_reports.short_description = 'Regenerar reportes'

    def mark_as_failed(self, request, queryset):
        """Marca reportes como fallidos."""
        count = queryset.exclude(status='failed').update(
            status='failed',
            error_message='Marcado como fallido manualmente'
        )
        self.message_user(request, f'{count} reporte(s) marcado(s) como fallido.')
    mark_as_failed.short_description = 'Marcar como fallido'


@admin.register(ScheduledReport)
class ScheduledReportAdmin(admin.ModelAdmin):
    """
    Admin para reportes programados.
    """

    list_display = [
        'name',
        'template_link',
        'frequency',
        'is_active_badge',
        'next_run',
        'last_run',
        'success_rate_display',
        'run_count',
    ]

    list_filter = [
        'frequency',
        'is_active',
        'next_run',
        'created_at',
    ]

    search_fields = [
        'name',
        'description',
        'template__name',
    ]

    readonly_fields = [
        'uuid',
        'next_run',
        'last_run',
        'run_count',
        'success_count',
        'failure_count',
        'success_rate_display',
        'created_at',
        'updated_at',
        'recipients_display',
    ]

    fieldsets = (
        ('Información Básica', {
            'fields': (
                'uuid',
                'name',
                'description',
                'template',
                'tour',
            )
        }),
        ('Programación', {
            'fields': (
                'frequency',
                'schedule_config',
                'is_active',
                'next_run',
                'last_run',
            )
        }),
        ('Destinatarios', {
            'fields': (
                'recipients',
                'recipients_display',
            )
        }),
        ('Estadísticas', {
            'fields': (
                'run_count',
                'success_count',
                'failure_count',
                'success_rate_display',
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

    autocomplete_fields = ['template', 'tour', 'created_by']

    actions = ['activate_scheduled', 'deactivate_scheduled', 'execute_now']

    def template_link(self, obj):
        """Muestra link al template."""
        return format_html(
            '<a href="/admin/reports/reporttemplate/{}/change/">{}</a>',
            obj.template.id,
            obj.template.name
        )
    template_link.short_description = 'Template'

    def is_active_badge(self, obj):
        """Muestra badge de activo/inactivo."""
        if obj.is_active:
            return format_html(
                '<span style="background-color: #28a745; color: white; '
                'padding: 3px 8px; border-radius: 3px;">Activo</span>'
            )
        return format_html(
            '<span style="background-color: #6c757d; color: white; '
            'padding: 3px 8px; border-radius: 3px;">Inactivo</span>'
        )
    is_active_badge.short_description = 'Estado'

    def success_rate_display(self, obj):
        """Muestra tasa de éxito."""
        if obj.run_count > 0:
            rate = (obj.success_count / obj.run_count) * 100
            color = '#28a745' if rate >= 80 else '#ffc107' if rate >= 50 else '#dc3545'
            return format_html(
                '<span style="color: {}; font-weight: bold;">{:.1f}%</span>',
                color,
                rate
            )
        return '-'
    success_rate_display.short_description = 'Tasa de Éxito'

    def recipients_display(self, obj):
        """Muestra destinatarios formateados."""
        if obj.recipients:
            return format_html(
                '<ul style="margin: 0; padding-left: 20px;">{}</ul>',
                ''.join([f'<li>{email}</li>' for email in obj.recipients])
            )
        return 'Sin destinatarios'
    recipients_display.short_description = 'Destinatarios'

    def activate_scheduled(self, request, queryset):
        """Activa programaciones."""
        count = queryset.update(is_active=True)
        self.message_user(request, f'{count} programación(es) activada(s).')
    activate_scheduled.short_description = 'Activar programaciones'

    def deactivate_scheduled(self, request, queryset):
        """Desactiva programaciones."""
        count = queryset.update(is_active=False)
        self.message_user(request, f'{count} programación(es) desactivada(s).')
    deactivate_scheduled.short_description = 'Desactivar programaciones'

    def execute_now(self, request, queryset):
        """Ejecuta programaciones inmediatamente."""
        count = 0
        errors = []

        for scheduled in queryset:
            try:
                scheduled.execute()
                count += 1
            except Exception as e:
                errors.append(f'{scheduled.name}: {str(e)}')

        if count > 0:
            self.message_user(request, f'{count} programación(es) ejecutada(s).')

        if errors:
            self.message_user(
                request,
                f'Errores: {", ".join(errors)}',
                level='error'
            )
    execute_now.short_description = 'Ejecutar ahora'


@admin.register(ReportShare)
class ReportShareAdmin(admin.ModelAdmin):
    """
    Admin para reportes compartidos.
    """

    list_display = [
        'report_link',
        'shared_by_display',
        'shared_with_display',
        'can_edit',
        'expires_at',
        'viewed_at',
        'is_expired_badge',
        'created_at',
    ]

    list_filter = [
        'can_edit',
        'expires_at',
        'viewed_at',
        'created_at',
    ]

    search_fields = [
        'report__name',
        'shared_by__email',
        'shared_with__email',
    ]

    readonly_fields = [
        'viewed_at',
        'created_at',
        'is_expired_badge',
    ]

    fieldsets = (
        ('Información', {
            'fields': (
                'report',
                'shared_by',
                'shared_with',
                'message',
            )
        }),
        ('Permisos', {
            'fields': (
                'can_edit',
                'expires_at',
            )
        }),
        ('Tracking', {
            'fields': (
                'viewed_at',
                'created_at',
                'is_expired_badge',
            )
        }),
    )

    autocomplete_fields = ['report', 'shared_by', 'shared_with']

    def report_link(self, obj):
        """Muestra link al reporte."""
        return format_html(
            '<a href="/admin/reports/report/{}/change/">{}</a>',
            obj.report.id,
            obj.report.name
        )
    report_link.short_description = 'Reporte'

    def shared_by_display(self, obj):
        """Muestra quien compartió."""
        return obj.shared_by.get_full_name()
    shared_by_display.short_description = 'Compartido por'

    def shared_with_display(self, obj):
        """Muestra destinatario."""
        return obj.shared_with.get_full_name()
    shared_with_display.short_description = 'Compartido con'

    def is_expired_badge(self, obj):
        """Muestra si expiró."""
        if obj.is_expired():
            return format_html(
                '<span style="background-color: #dc3545; color: white; '
                'padding: 3px 8px; border-radius: 3px;">Expirado</span>'
            )
        return format_html(
            '<span style="background-color: #28a745; color: white; '
            'padding: 3px 8px; border-radius: 3px;">Activo</span>'
        )
    is_expired_badge.short_description = 'Estado'
