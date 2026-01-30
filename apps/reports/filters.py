"""
Filtros para el módulo de Reportes de Giras.
"""

from django_filters import rest_framework as filters
from django.db.models import Q
from .models import ReportTemplate, Report, ScheduledReport


class ReportTemplateFilter(filters.FilterSet):
    """
    Filtros para templates de reportes.
    """

    # Búsqueda por nombre
    name = filters.CharFilter(lookup_expr='icontains')

    # Filtrar por tipo de reporte
    report_type = filters.ChoiceFilter(choices=ReportTemplate.REPORT_TYPES)

    # Filtrar por formato de exportación
    export_format = filters.ChoiceFilter(choices=ReportTemplate.EXPORT_FORMATS)

    # Filtrar por público/privado
    is_public = filters.BooleanFilter()

    # Filtrar favoritos
    is_favorite = filters.BooleanFilter()

    # Filtrar por tour
    tour = filters.UUIDFilter(field_name='tour__uuid')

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

    # Filtrar por templates con reportes generados
    has_reports = filters.BooleanFilter(method='filter_has_reports')

    class Meta:
        model = ReportTemplate
        fields = [
            'name',
            'report_type',
            'export_format',
            'is_public',
            'is_favorite',
            'tour',
            'created_by',
            'created_after',
            'created_before',
            'has_reports',
        ]

    def filter_has_reports(self, queryset, name, value):
        """Filtra templates que tienen reportes generados."""
        if value:
            return queryset.filter(reports__isnull=False).distinct()
        else:
            return queryset.filter(reports__isnull=True)


class ReportFilter(filters.FilterSet):
    """
    Filtros para reportes.
    """

    # Búsqueda por nombre
    name = filters.CharFilter(lookup_expr='icontains')

    # Filtrar por template
    template = filters.UUIDFilter(field_name='template__uuid')

    # Filtrar por tipo de reporte
    report_type = filters.ChoiceFilter(choices=ReportTemplate.REPORT_TYPES)

    # Filtrar por estado
    status = filters.ChoiceFilter(choices=Report.STATUS_CHOICES)

    # Filtrar por múltiples estados
    status_in = filters.MultipleChoiceFilter(
        field_name='status',
        choices=Report.STATUS_CHOICES
    )

    # Filtrar por formato de exportación
    export_format = filters.ChoiceFilter(choices=ReportTemplate.EXPORT_FORMATS)

    # Filtrar por tour
    tour = filters.UUIDFilter(field_name='tour__uuid')

    # Filtrar por generador
    generated_by = filters.UUIDFilter(field_name='generated_by__uuid')

    # Filtrar por rango de fechas de creación
    created_after = filters.DateTimeFilter(
        field_name='created_at',
        lookup_expr='gte'
    )
    created_before = filters.DateTimeFilter(
        field_name='created_at',
        lookup_expr='lte'
    )

    # Filtrar por rango de fechas de generación
    generated_after = filters.DateTimeFilter(
        field_name='generated_at',
        lookup_expr='gte'
    )
    generated_before = filters.DateTimeFilter(
        field_name='generated_at',
        lookup_expr='lte'
    )

    # Filtrar reportes completados
    is_completed = filters.BooleanFilter(method='filter_is_completed')

    # Filtrar reportes con errores
    has_error = filters.BooleanFilter(method='filter_has_error')

    # Filtrar reportes descargables
    is_downloadable = filters.BooleanFilter(method='filter_is_downloadable')

    # Filtrar por número mínimo de descargas
    min_downloads = filters.NumberFilter(
        field_name='download_count',
        lookup_expr='gte'
    )

    # Filtrar por número mínimo de vistas
    min_views = filters.NumberFilter(
        field_name='view_count',
        lookup_expr='gte'
    )

    # Filtrar por tamaño mínimo de archivo (en MB)
    min_file_size_mb = filters.NumberFilter(method='filter_min_file_size')

    # Filtrar por tamaño máximo de archivo (en MB)
    max_file_size_mb = filters.NumberFilter(method='filter_max_file_size')

    class Meta:
        model = Report
        fields = [
            'name',
            'template',
            'report_type',
            'status',
            'status_in',
            'export_format',
            'tour',
            'generated_by',
            'created_after',
            'created_before',
            'generated_after',
            'generated_before',
            'is_completed',
            'has_error',
            'is_downloadable',
            'min_downloads',
            'min_views',
            'min_file_size_mb',
            'max_file_size_mb',
        ]

    def filter_is_completed(self, queryset, name, value):
        """Filtra reportes completados."""
        if value:
            return queryset.filter(status='completed')
        else:
            return queryset.exclude(status='completed')

    def filter_has_error(self, queryset, name, value):
        """Filtra reportes con errores."""
        if value:
            return queryset.filter(status='failed').exclude(error_message='')
        else:
            return queryset.exclude(status='failed')

    def filter_is_downloadable(self, queryset, name, value):
        """Filtra reportes que pueden descargarse."""
        if value:
            return queryset.filter(status='completed', file_url__isnull=False).exclude(file_url='')
        else:
            return queryset.filter(
                Q(status__in=['pending', 'processing', 'failed']) |
                Q(file_url__isnull=True) |
                Q(file_url='')
            )

    def filter_min_file_size(self, queryset, name, value):
        """Filtra por tamaño mínimo de archivo en MB."""
        if value:
            bytes_value = value * 1024 * 1024  # Convertir MB a bytes
            return queryset.filter(file_size__gte=bytes_value)
        return queryset

    def filter_max_file_size(self, queryset, name, value):
        """Filtra por tamaño máximo de archivo en MB."""
        if value:
            bytes_value = value * 1024 * 1024  # Convertir MB a bytes
            return queryset.filter(file_size__lte=bytes_value)
        return queryset


class ScheduledReportFilter(filters.FilterSet):
    """
    Filtros para reportes programados.
    """

    # Búsqueda por nombre
    name = filters.CharFilter(lookup_expr='icontains')

    # Filtrar por template
    template = filters.UUIDFilter(field_name='template__uuid')

    # Filtrar por frecuencia
    frequency = filters.ChoiceFilter(choices=ScheduledReport.FREQUENCY_CHOICES)

    # Filtrar activos/inactivos
    is_active = filters.BooleanFilter()

    # Filtrar por tour
    tour = filters.UUIDFilter(field_name='tour__uuid')

    # Filtrar por creador
    created_by = filters.UUIDFilter(field_name='created_by__uuid')

    # Filtrar por próxima ejecución
    next_run_after = filters.DateTimeFilter(
        field_name='next_run',
        lookup_expr='gte'
    )
    next_run_before = filters.DateTimeFilter(
        field_name='next_run',
        lookup_expr='lte'
    )

    # Filtrar programados que deben ejecutarse pronto
    due_soon_hours = filters.NumberFilter(method='filter_due_soon')

    # Filtrar por tasa de éxito
    min_success_rate = filters.NumberFilter(method='filter_min_success_rate')

    class Meta:
        model = ScheduledReport
        fields = [
            'name',
            'template',
            'frequency',
            'is_active',
            'tour',
            'created_by',
            'next_run_after',
            'next_run_before',
            'due_soon_hours',
            'min_success_rate',
        ]

    def filter_due_soon(self, queryset, name, value):
        """
        Filtra programados que deben ejecutarse pronto.

        Args:
            value: Número de horas
        """
        from django.utils import timezone
        from datetime import timedelta

        if value:
            now = timezone.now()
            threshold = now + timedelta(hours=value)

            return queryset.filter(
                is_active=True,
                next_run__isnull=False,
                next_run__lte=threshold,
                next_run__gte=now
            )

        return queryset

    def filter_min_success_rate(self, queryset, name, value):
        """
        Filtra por tasa mínima de éxito.

        Args:
            value: Porcentaje (0-100)
        """
        if value:
            # Filtrar programados con suficientes ejecuciones
            valid_scheduled = []

            for scheduled in queryset.filter(run_count__gt=0):
                success_rate = (scheduled.success_count / scheduled.run_count) * 100
                if success_rate >= value:
                    valid_scheduled.append(scheduled.id)

            return queryset.filter(id__in=valid_scheduled)

        return queryset
