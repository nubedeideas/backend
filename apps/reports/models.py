"""
Modelos para el módulo de Reportes de Giras.

Gestiona generación, programación y exportación de reportes.
"""

from django.db import models
from django.core.validators import MinValueValidator
from django.utils import timezone
from apps.core.models import BaseModel, TimeStampedModel
import json


class ReportTemplate(BaseModel):
    """
    Template de reporte reutilizable.

    Define la configuración de un reporte que puede ser generado múltiples veces.

    Atributos:
        name: Nombre del template
        description: Descripción
        report_type: Tipo de reporte
        filters: Filtros del reporte (JSON)
        columns: Columnas a incluir (JSON)
        aggregations: Agregaciones a calcular (JSON)
        grouping: Agrupación de datos (JSON)
        sorting: Ordenamiento (JSON)
        export_format: Formato de exportación por defecto
        chart_config: Configuración de gráficos (JSON)
        is_public: Si es visible para todos
        is_favorite: Si es marcado como favorito
    """

    REPORT_TYPES = [
        ('financial', 'Reporte Financiero'),
        ('events', 'Reporte de Eventos'),
        ('attendance', 'Reporte de Asistencia'),
        ('contacts', 'Reporte de Contactos'),
        ('notifications', 'Reporte de Notificaciones'),
        ('wallet_passes', 'Reporte de Pases Digitales'),
        ('tour_summary', 'Resumen de Tour'),
        ('venue_performance', 'Desempeño de Venues'),
        ('merchandise', 'Reporte de Merchandising'),
        ('custom', 'Reporte Personalizado'),
    ]

    EXPORT_FORMATS = [
        ('pdf', 'PDF'),
        ('csv', 'CSV'),
        ('excel', 'Excel (XLSX)'),
        ('json', 'JSON'),
    ]

    # Información básica
    name = models.CharField(
        max_length=255,
        verbose_name='Nombre',
        help_text='Nombre descriptivo del template'
    )

    description = models.TextField(
        blank=True,
        verbose_name='Descripción',
        help_text='Descripción del reporte'
    )

    report_type = models.CharField(
        max_length=30,
        choices=REPORT_TYPES,
        verbose_name='Tipo de Reporte',
        help_text='Tipo de reporte a generar'
    )

    # Configuración del reporte
    filters = models.JSONField(
        default=dict,
        blank=True,
        verbose_name='Filtros',
        help_text='Configuración de filtros del reporte'
    )

    columns = models.JSONField(
        default=list,
        blank=True,
        verbose_name='Columnas',
        help_text='Columnas a incluir en el reporte'
    )

    aggregations = models.JSONField(
        default=dict,
        blank=True,
        verbose_name='Agregaciones',
        help_text='Agregaciones a calcular (sum, avg, count, etc.)'
    )

    grouping = models.JSONField(
        default=dict,
        blank=True,
        verbose_name='Agrupación',
        help_text='Configuración de agrupación de datos'
    )

    sorting = models.JSONField(
        default=dict,
        blank=True,
        verbose_name='Ordenamiento',
        help_text='Configuración de ordenamiento'
    )

    export_format = models.CharField(
        max_length=20,
        choices=EXPORT_FORMATS,
        default='pdf',
        verbose_name='Formato de Exportación',
        help_text='Formato por defecto para exportar'
    )

    chart_config = models.JSONField(
        default=dict,
        blank=True,
        verbose_name='Configuración de Gráficos',
        help_text='Configuración de gráficos y visualizaciones'
    )

    # Configuración de acceso
    is_public = models.BooleanField(
        default=False,
        verbose_name='Público',
        help_text='Si el template es visible para todos'
    )

    is_favorite = models.BooleanField(
        default=False,
        verbose_name='Favorito',
        help_text='Marcado como favorito'
    )

    # Relaciones
    tour = models.ForeignKey(
        'tours.Tour',
        on_delete=models.CASCADE,
        related_name='report_templates',
        null=True,
        blank=True,
        verbose_name='Tour',
        help_text='Tour específico (opcional)'
    )

    created_by = models.ForeignKey(
        'authentication.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_report_templates',
        verbose_name='Creado por'
    )

    class Meta:
        db_table = 'report_templates'
        verbose_name = 'Template de Reporte'
        verbose_name_plural = 'Templates de Reportes'
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.get_report_type_display()})"

    def generate_report(self, user=None, custom_filters=None):
        """
        Genera un reporte basado en este template.

        Args:
            user: Usuario que genera el reporte
            custom_filters: Filtros adicionales

        Returns:
            Report: Instancia del reporte generado
        """
        # Combinar filtros del template con filtros custom
        combined_filters = {**self.filters}
        if custom_filters:
            combined_filters.update(custom_filters)

        report = Report.objects.create(
            template=self,
            name=f"{self.name} - {timezone.now().strftime('%Y-%m-%d %H:%M')}",
            report_type=self.report_type,
            filters=combined_filters,
            columns=self.columns,
            aggregations=self.aggregations,
            grouping=self.grouping,
            sorting=self.sorting,
            export_format=self.export_format,
            chart_config=self.chart_config,
            tour=self.tour,
            generated_by=user,
            status='pending'
        )

        return report


class Report(BaseModel):
    """
    Reporte generado.

    Representa una instancia de reporte generado con datos específicos.

    Atributos:
        template: Template usado (opcional)
        name: Nombre del reporte
        report_type: Tipo de reporte
        status: Estado de generación
        filters: Filtros aplicados
        data: Datos del reporte (JSON)
        summary: Resumen ejecutivo
        generated_at: Fecha de generación
        file_url: URL del archivo generado
        file_size: Tamaño del archivo
        error_message: Mensaje de error si falla
    """

    STATUS_CHOICES = [
        ('pending', 'Pendiente'),
        ('processing', 'Procesando'),
        ('completed', 'Completado'),
        ('failed', 'Fallido'),
    ]

    # Template (opcional - puede ser reporte ad-hoc)
    template = models.ForeignKey(
        ReportTemplate,
        on_delete=models.SET_NULL,
        related_name='reports',
        null=True,
        blank=True,
        verbose_name='Template',
        help_text='Template usado (opcional)'
    )

    # Información básica
    name = models.CharField(
        max_length=255,
        verbose_name='Nombre',
        help_text='Nombre del reporte'
    )

    report_type = models.CharField(
        max_length=30,
        choices=ReportTemplate.REPORT_TYPES,
        verbose_name='Tipo de Reporte'
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        verbose_name='Estado',
        db_index=True
    )

    # Configuración
    filters = models.JSONField(
        default=dict,
        blank=True,
        verbose_name='Filtros Aplicados'
    )

    columns = models.JSONField(
        default=list,
        blank=True,
        verbose_name='Columnas'
    )

    aggregations = models.JSONField(
        default=dict,
        blank=True,
        verbose_name='Agregaciones'
    )

    grouping = models.JSONField(
        default=dict,
        blank=True,
        verbose_name='Agrupación'
    )

    sorting = models.JSONField(
        default=dict,
        blank=True,
        verbose_name='Ordenamiento'
    )

    export_format = models.CharField(
        max_length=20,
        choices=ReportTemplate.EXPORT_FORMATS,
        default='pdf',
        verbose_name='Formato de Exportación'
    )

    chart_config = models.JSONField(
        default=dict,
        blank=True,
        verbose_name='Configuración de Gráficos'
    )

    # Datos generados
    data = models.JSONField(
        default=dict,
        blank=True,
        verbose_name='Datos del Reporte',
        help_text='Datos generados del reporte'
    )

    summary = models.JSONField(
        default=dict,
        blank=True,
        verbose_name='Resumen',
        help_text='Resumen ejecutivo y métricas clave'
    )

    # Fechas
    generated_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Generado en',
        help_text='Fecha de generación exitosa'
    )

    # Archivo
    file_url = models.URLField(
        blank=True,
        verbose_name='URL del Archivo',
        help_text='URL del archivo generado'
    )

    file_size = models.PositiveIntegerField(
        null=True,
        blank=True,
        verbose_name='Tamaño del Archivo',
        help_text='Tamaño en bytes'
    )

    # Estadísticas
    row_count = models.PositiveIntegerField(
        default=0,
        verbose_name='Número de Filas',
        help_text='Número de filas en el reporte'
    )

    generation_time = models.FloatField(
        null=True,
        blank=True,
        verbose_name='Tiempo de Generación',
        help_text='Tiempo en segundos'
    )

    download_count = models.PositiveIntegerField(
        default=0,
        verbose_name='Número de Descargas',
        help_text='Veces que se descargó'
    )

    view_count = models.PositiveIntegerField(
        default=0,
        verbose_name='Número de Vistas',
        help_text='Veces que se visualizó'
    )

    # Error handling
    error_message = models.TextField(
        blank=True,
        verbose_name='Mensaje de Error',
        help_text='Mensaje si la generación falla'
    )

    # Relaciones
    tour = models.ForeignKey(
        'tours.Tour',
        on_delete=models.CASCADE,
        related_name='reports',
        null=True,
        blank=True,
        verbose_name='Tour'
    )

    generated_by = models.ForeignKey(
        'authentication.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='generated_reports',
        verbose_name='Generado por'
    )

    class Meta:
        db_table = 'reports'
        verbose_name = 'Reporte'
        verbose_name_plural = 'Reportes'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', 'report_type']),
            models.Index(fields=['tour', 'report_type']),
            models.Index(fields=['generated_at']),
        ]

    def __str__(self):
        return f"{self.name} - {self.get_status_display()}"

    def mark_as_processing(self):
        """Marca el reporte como en procesamiento."""
        self.status = 'processing'
        self.save(update_fields=['status'])

    def mark_as_completed(self, data, summary, file_url=None, file_size=None, generation_time=None):
        """
        Marca el reporte como completado.

        Args:
            data: Datos del reporte
            summary: Resumen ejecutivo
            file_url: URL del archivo generado
            file_size: Tamaño del archivo
            generation_time: Tiempo de generación
        """
        self.status = 'completed'
        self.data = data
        self.summary = summary
        self.generated_at = timezone.now()
        self.row_count = len(data.get('rows', []))

        if file_url:
            self.file_url = file_url
        if file_size:
            self.file_size = file_size
        if generation_time:
            self.generation_time = generation_time

        self.save()

    def mark_as_failed(self, error_message):
        """Marca el reporte como fallido."""
        self.status = 'failed'
        self.error_message = error_message
        self.save()

    def increment_download_count(self):
        """Incrementa el contador de descargas."""
        self.download_count += 1
        self.save(update_fields=['download_count'])

    def increment_view_count(self):
        """Incrementa el contador de vistas."""
        self.view_count += 1
        self.save(update_fields=['view_count'])


class ScheduledReport(BaseModel):
    """
    Reporte programado para generación automática.

    Atributos:
        template: Template a usar
        name: Nombre de la programación
        frequency: Frecuencia de generación
        schedule_config: Configuración de programación
        next_run: Próxima ejecución
        last_run: Última ejecución
        recipients: Destinatarios (emails)
        is_active: Si está activo
    """

    FREQUENCY_CHOICES = [
        ('daily', 'Diario'),
        ('weekly', 'Semanal'),
        ('biweekly', 'Quincenal'),
        ('monthly', 'Mensual'),
        ('quarterly', 'Trimestral'),
        ('custom', 'Personalizado'),
    ]

    # Template
    template = models.ForeignKey(
        ReportTemplate,
        on_delete=models.CASCADE,
        related_name='scheduled_reports',
        verbose_name='Template',
        help_text='Template a usar para generación'
    )

    # Información básica
    name = models.CharField(
        max_length=255,
        verbose_name='Nombre',
        help_text='Nombre de la programación'
    )

    description = models.TextField(
        blank=True,
        verbose_name='Descripción'
    )

    # Programación
    frequency = models.CharField(
        max_length=20,
        choices=FREQUENCY_CHOICES,
        default='monthly',
        verbose_name='Frecuencia'
    )

    schedule_config = models.JSONField(
        default=dict,
        blank=True,
        verbose_name='Configuración de Programación',
        help_text='Configuración detallada (día de la semana, hora, etc.)'
    )

    next_run = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Próxima Ejecución',
        db_index=True
    )

    last_run = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Última Ejecución'
    )

    # Destinatarios
    recipients = models.JSONField(
        default=list,
        blank=True,
        verbose_name='Destinatarios',
        help_text='Lista de emails de destinatarios'
    )

    # Estado
    is_active = models.BooleanField(
        default=True,
        verbose_name='Activo',
        help_text='Si la programación está activa'
    )

    # Estadísticas
    run_count = models.PositiveIntegerField(
        default=0,
        verbose_name='Número de Ejecuciones',
        help_text='Veces que se ha ejecutado'
    )

    success_count = models.PositiveIntegerField(
        default=0,
        verbose_name='Ejecuciones Exitosas'
    )

    failure_count = models.PositiveIntegerField(
        default=0,
        verbose_name='Ejecuciones Fallidas'
    )

    # Relaciones
    tour = models.ForeignKey(
        'tours.Tour',
        on_delete=models.CASCADE,
        related_name='scheduled_reports',
        null=True,
        blank=True,
        verbose_name='Tour'
    )

    created_by = models.ForeignKey(
        'authentication.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_scheduled_reports',
        verbose_name='Creado por'
    )

    class Meta:
        db_table = 'scheduled_reports'
        verbose_name = 'Reporte Programado'
        verbose_name_plural = 'Reportes Programados'
        ordering = ['next_run']

    def __str__(self):
        return f"{self.name} ({self.get_frequency_display()})"

    def calculate_next_run(self):
        """
        Calcula la próxima fecha de ejecución basada en la frecuencia.

        Returns:
            datetime: Próxima fecha de ejecución
        """
        from datetime import timedelta

        now = timezone.now()

        if self.frequency == 'daily':
            return now + timedelta(days=1)
        elif self.frequency == 'weekly':
            return now + timedelta(weeks=1)
        elif self.frequency == 'biweekly':
            return now + timedelta(weeks=2)
        elif self.frequency == 'monthly':
            return now + timedelta(days=30)
        elif self.frequency == 'quarterly':
            return now + timedelta(days=90)
        elif self.frequency == 'custom':
            # Usar configuración personalizada
            days = self.schedule_config.get('days', 30)
            return now + timedelta(days=days)

        return now + timedelta(days=30)

    def execute(self):
        """
        Ejecuta la generación del reporte programado.

        Returns:
            Report: Reporte generado
        """
        self.run_count += 1

        try:
            # Generar reporte
            report = self.template.generate_report(
                user=self.created_by,
                custom_filters={}
            )

            # Actualizar contadores
            self.success_count += 1
            self.last_run = timezone.now()
            self.next_run = self.calculate_next_run()

            self.save()

            # TODO: Enviar reporte a destinatarios por email

            return report

        except Exception as e:
            self.failure_count += 1
            self.last_run = timezone.now()
            self.save()
            raise e


class ReportShare(TimeStampedModel):
    """
    Compartir reporte con usuarios.

    Atributos:
        report: Reporte compartido
        shared_by: Usuario que compartió
        shared_with: Usuario con quien se compartió
        message: Mensaje opcional
        can_edit: Si puede editar
        expires_at: Fecha de expiración
    """

    report = models.ForeignKey(
        Report,
        on_delete=models.CASCADE,
        related_name='shares',
        verbose_name='Reporte'
    )

    shared_by = models.ForeignKey(
        'authentication.User',
        on_delete=models.CASCADE,
        related_name='shared_reports',
        verbose_name='Compartido por'
    )

    shared_with = models.ForeignKey(
        'authentication.User',
        on_delete=models.CASCADE,
        related_name='received_reports',
        verbose_name='Compartido con'
    )

    message = models.TextField(
        blank=True,
        verbose_name='Mensaje',
        help_text='Mensaje opcional al compartir'
    )

    can_edit = models.BooleanField(
        default=False,
        verbose_name='Puede Editar',
        help_text='Si el destinatario puede editar el reporte'
    )

    expires_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Expira en',
        help_text='Fecha de expiración del acceso'
    )

    viewed_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Visto en',
        help_text='Fecha en que se visualizó'
    )

    class Meta:
        db_table = 'report_shares'
        verbose_name = 'Reporte Compartido'
        verbose_name_plural = 'Reportes Compartidos'
        ordering = ['-created_at']
        unique_together = [['report', 'shared_with']]

    def __str__(self):
        return f"{self.report.name} compartido con {self.shared_with.get_full_name()}"

    def is_expired(self):
        """Verifica si el compartido expiró."""
        if self.expires_at and self.expires_at < timezone.now():
            return True
        return False

    def mark_as_viewed(self):
        """Marca el reporte compartido como visto."""
        if not self.viewed_at:
            self.viewed_at = timezone.now()
            self.save(update_fields=['viewed_at'])
