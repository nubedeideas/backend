"""
Serializers para el módulo de Reportes de Giras.
"""

from rest_framework import serializers
from apps.core.serializers import BaseModelSerializer
from .models import ReportTemplate, Report, ScheduledReport, ReportShare


class ReportTemplateSerializer(BaseModelSerializer):
    """
    Serializer para ReportTemplate.
    """

    tour_name = serializers.CharField(source='tour.name', read_only=True)
    created_by_name = serializers.SerializerMethodField()
    report_count = serializers.SerializerMethodField()

    class Meta:
        model = ReportTemplate
        exclude = ['id', 'deleted_at', 'is_deleted']
        read_only_fields = ['uuid', 'created_at', 'updated_at']

    def get_created_by_name(self, obj):
        """Retorna nombre del creador."""
        if obj.created_by:
            return obj.created_by.get_full_name()
        return None

    def get_report_count(self, obj):
        """Retorna número de reportes generados."""
        return obj.reports.count()


class ReportTemplateListSerializer(serializers.ModelSerializer):
    """
    Serializer simplificado de templates para listas.
    """

    report_count = serializers.SerializerMethodField()
    last_generated = serializers.SerializerMethodField()

    class Meta:
        model = ReportTemplate
        fields = [
            'uuid',
            'name',
            'report_type',
            'export_format',
            'is_public',
            'is_favorite',
            'report_count',
            'last_generated',
            'created_at',
        ]

    def get_report_count(self, obj):
        """Retorna número de reportes."""
        return obj.reports.count()

    def get_last_generated(self, obj):
        """Retorna fecha del último reporte generado."""
        last_report = obj.reports.filter(status='completed').order_by('-generated_at').first()
        if last_report:
            return last_report.generated_at
        return None


class ReportTemplateCreateSerializer(serializers.ModelSerializer):
    """
    Serializer para crear templates.
    """

    class Meta:
        model = ReportTemplate
        fields = [
            'name',
            'description',
            'report_type',
            'filters',
            'columns',
            'aggregations',
            'grouping',
            'sorting',
            'export_format',
            'chart_config',
            'is_public',
            'is_favorite',
            'tour',
        ]

    def validate_columns(self, value):
        """Validar que columns sea una lista."""
        if not isinstance(value, list):
            raise serializers.ValidationError('Columns debe ser una lista')
        return value

    def validate_filters(self, value):
        """Validar que filters sea un diccionario."""
        if not isinstance(value, dict):
            raise serializers.ValidationError('Filters debe ser un diccionario')
        return value


class ReportSerializer(BaseModelSerializer):
    """
    Serializer completo para Report.
    """

    # Relaciones anidadas
    template_name = serializers.CharField(source='template.name', read_only=True)
    tour_name = serializers.CharField(source='tour.name', read_only=True)
    generated_by_name = serializers.SerializerMethodField()

    # Campos calculados
    file_size_mb = serializers.SerializerMethodField()
    is_downloadable = serializers.SerializerMethodField()

    class Meta:
        model = Report
        exclude = ['id', 'deleted_at', 'is_deleted']
        read_only_fields = [
            'uuid',
            'status',
            'generated_at',
            'file_url',
            'file_size',
            'row_count',
            'generation_time',
            'download_count',
            'view_count',
            'error_message',
            'created_at',
            'updated_at',
        ]

    def get_generated_by_name(self, obj):
        """Retorna nombre del generador."""
        if obj.generated_by:
            return obj.generated_by.get_full_name()
        return None

    def get_file_size_mb(self, obj):
        """Retorna tamaño del archivo en MB."""
        if obj.file_size:
            return round(obj.file_size / (1024 * 1024), 2)
        return None

    def get_is_downloadable(self, obj):
        """Indica si el reporte puede descargarse."""
        return obj.status == 'completed' and bool(obj.file_url)


class ReportListSerializer(serializers.ModelSerializer):
    """
    Serializer simplificado de reportes para listas.
    """

    template_name = serializers.CharField(source='template.name', read_only=True)
    generated_by_name = serializers.SerializerMethodField()
    file_size_mb = serializers.SerializerMethodField()

    class Meta:
        model = Report
        fields = [
            'uuid',
            'name',
            'report_type',
            'status',
            'template_name',
            'export_format',
            'generated_at',
            'generated_by_name',
            'file_size_mb',
            'row_count',
            'download_count',
            'created_at',
        ]

    def get_generated_by_name(self, obj):
        """Retorna nombre del generador."""
        if obj.generated_by:
            return obj.generated_by.get_full_name()
        return None

    def get_file_size_mb(self, obj):
        """Retorna tamaño en MB."""
        if obj.file_size:
            return round(obj.file_size / (1024 * 1024), 2)
        return None


class ReportCreateSerializer(serializers.ModelSerializer):
    """
    Serializer para crear reportes.
    """

    class Meta:
        model = Report
        fields = [
            'template',
            'name',
            'report_type',
            'filters',
            'columns',
            'aggregations',
            'grouping',
            'sorting',
            'export_format',
            'chart_config',
            'tour',
        ]

    def validate(self, attrs):
        """Validación adicional."""
        # Si se usa un template, heredar su configuración
        template = attrs.get('template')
        if template:
            if not attrs.get('columns'):
                attrs['columns'] = template.columns
            if not attrs.get('aggregations'):
                attrs['aggregations'] = template.aggregations
            if not attrs.get('grouping'):
                attrs['grouping'] = template.grouping
            if not attrs.get('sorting'):
                attrs['sorting'] = template.sorting

        return attrs


class ReportStatsSerializer(serializers.Serializer):
    """
    Serializer para estadísticas de reportes.
    """

    total_reports = serializers.IntegerField()
    reports_by_type = serializers.DictField()
    reports_by_status = serializers.DictField()
    total_downloads = serializers.IntegerField()
    total_views = serializers.IntegerField()
    avg_generation_time = serializers.FloatField()
    most_used_templates = serializers.ListField()
    recent_reports = serializers.ListField()


class ScheduledReportSerializer(BaseModelSerializer):
    """
    Serializer para ScheduledReport.
    """

    template_name = serializers.CharField(source='template.name', read_only=True)
    tour_name = serializers.CharField(source='tour.name', read_only=True)
    created_by_name = serializers.SerializerMethodField()
    next_run_in = serializers.SerializerMethodField()
    success_rate = serializers.SerializerMethodField()

    class Meta:
        model = ScheduledReport
        exclude = ['id', 'deleted_at', 'is_deleted']
        read_only_fields = [
            'uuid',
            'next_run',
            'last_run',
            'run_count',
            'success_count',
            'failure_count',
            'created_at',
            'updated_at',
        ]

    def get_created_by_name(self, obj):
        """Retorna nombre del creador."""
        if obj.created_by:
            return obj.created_by.get_full_name()
        return None

    def get_next_run_in(self, obj):
        """Retorna tiempo hasta la próxima ejecución."""
        if obj.next_run:
            from django.utils import timezone
            delta = obj.next_run - timezone.now()
            if delta.total_seconds() > 0:
                return {
                    'seconds': int(delta.total_seconds()),
                    'hours': round(delta.total_seconds() / 3600, 1),
                    'days': round(delta.total_seconds() / 86400, 1),
                }
        return None

    def get_success_rate(self, obj):
        """Retorna tasa de éxito."""
        if obj.run_count > 0:
            return round((obj.success_count / obj.run_count) * 100, 2)
        return 0.0


class ScheduledReportListSerializer(serializers.ModelSerializer):
    """
    Serializer simplificado de reportes programados para listas.
    """

    template_name = serializers.CharField(source='template.name', read_only=True)
    success_rate = serializers.SerializerMethodField()

    class Meta:
        model = ScheduledReport
        fields = [
            'uuid',
            'name',
            'template_name',
            'frequency',
            'is_active',
            'next_run',
            'last_run',
            'run_count',
            'success_rate',
            'created_at',
        ]

    def get_success_rate(self, obj):
        """Retorna tasa de éxito."""
        if obj.run_count > 0:
            return round((obj.success_count / obj.run_count) * 100, 2)
        return 0.0


class ScheduledReportCreateSerializer(serializers.ModelSerializer):
    """
    Serializer para crear reportes programados.
    """

    class Meta:
        model = ScheduledReport
        fields = [
            'template',
            'name',
            'description',
            'frequency',
            'schedule_config',
            'recipients',
            'is_active',
            'tour',
        ]

    def validate_recipients(self, value):
        """Validar que recipients sea una lista de emails."""
        if not isinstance(value, list):
            raise serializers.ValidationError('Recipients debe ser una lista')

        # Validar formato de emails
        from django.core.validators import validate_email
        from django.core.exceptions import ValidationError

        for email in value:
            try:
                validate_email(email)
            except ValidationError:
                raise serializers.ValidationError(f'Email inválido: {email}')

        return value


class ReportShareSerializer(serializers.ModelSerializer):
    """
    Serializer para ReportShare.
    """

    report_name = serializers.CharField(source='report.name', read_only=True)
    shared_by_name = serializers.SerializerMethodField()
    shared_with_name = serializers.SerializerMethodField()
    is_expired = serializers.SerializerMethodField()

    class Meta:
        model = ReportShare
        fields = [
            'id',
            'report',
            'report_name',
            'shared_by',
            'shared_by_name',
            'shared_with',
            'shared_with_name',
            'message',
            'can_edit',
            'expires_at',
            'viewed_at',
            'is_expired',
            'created_at',
        ]
        read_only_fields = ['id', 'created_at', 'viewed_at']

    def get_shared_by_name(self, obj):
        """Retorna nombre de quien compartió."""
        return obj.shared_by.get_full_name()

    def get_shared_with_name(self, obj):
        """Retorna nombre del destinatario."""
        return obj.shared_with.get_full_name()

    def get_is_expired(self, obj):
        """Indica si expiró."""
        return obj.is_expired()


class ReportShareCreateSerializer(serializers.ModelSerializer):
    """
    Serializer para compartir reportes.
    """

    class Meta:
        model = ReportShare
        fields = [
            'report',
            'shared_with',
            'message',
            'can_edit',
            'expires_at',
        ]

    def validate(self, attrs):
        """Validación adicional."""
        report = attrs.get('report')
        shared_with = attrs.get('shared_with')

        # Verificar que el reporte esté completado
        if report.status != 'completed':
            raise serializers.ValidationError({
                'report': 'Solo se pueden compartir reportes completados'
            })

        # Verificar que no se comparta consigo mismo
        request = self.context.get('request')
        if request and request.user == shared_with:
            raise serializers.ValidationError({
                'shared_with': 'No puedes compartir un reporte contigo mismo'
            })

        return attrs
