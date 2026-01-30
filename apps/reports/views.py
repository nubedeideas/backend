"""
ViewSets para el módulo de Reportes de Giras.
"""

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Count, Q, Avg, Sum
from django.utils import timezone
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter

from apps.core.permissions import IsOwnerOrReadOnly, IsTourMemberOrReadOnly
from .models import ReportTemplate, Report, ScheduledReport, ReportShare
from .serializers import (
    ReportTemplateSerializer,
    ReportTemplateListSerializer,
    ReportTemplateCreateSerializer,
    ReportSerializer,
    ReportListSerializer,
    ReportCreateSerializer,
    ReportStatsSerializer,
    ScheduledReportSerializer,
    ScheduledReportListSerializer,
    ScheduledReportCreateSerializer,
    ReportShareSerializer,
    ReportShareCreateSerializer,
)


class ReportTemplateViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestión de templates de reportes.

    Endpoints:
        GET    /api/reports/templates/              - Listar templates
        POST   /api/reports/templates/              - Crear template
        GET    /api/reports/templates/{uuid}/       - Detalle de template
        PUT    /api/reports/templates/{uuid}/       - Actualizar template
        PATCH  /api/reports/templates/{uuid}/       - Actualización parcial
        DELETE /api/reports/templates/{uuid}/       - Eliminar template
        POST   /api/reports/templates/{uuid}/generate/ - Generar reporte
        POST   /api/reports/templates/{uuid}/duplicate/ - Duplicar template
        POST   /api/reports/templates/{uuid}/toggle-favorite/ - Marcar/desmarcar favorito
        GET    /api/reports/templates/favorites/    - Templates favoritos
        GET    /api/reports/templates/my-templates/ - Mis templates
    """

    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['report_type', 'export_format', 'is_public', 'is_favorite', 'tour']
    search_fields = ['name', 'description']
    ordering_fields = ['name', 'report_type', 'created_at', 'updated_at']
    ordering = ['-created_at']
    lookup_field = 'uuid'

    def get_queryset(self):
        """Filtra templates según permisos del usuario."""
        queryset = ReportTemplate.objects.all()

        # Filtrar por visibilidad (públicos o creados por el usuario)
        if not self.request.user.is_staff:
            queryset = queryset.filter(
                Q(is_public=True) | Q(created_by=self.request.user)
            )

        return queryset.select_related('tour', 'created_by').prefetch_related('reports')

    def get_serializer_class(self):
        """Retorna el serializer según la acción."""
        if self.action == 'list':
            return ReportTemplateListSerializer
        elif self.action == 'create':
            return ReportTemplateCreateSerializer
        return ReportTemplateSerializer

    def perform_create(self, serializer):
        """Asigna el usuario creador al template."""
        serializer.save(created_by=self.request.user)

    @action(detail=True, methods=['post'])
    def generate(self, request, uuid=None):
        """
        Genera un reporte basado en este template.

        POST /api/reports/templates/{uuid}/generate/
        Body (opcional):
            {
                "name": "Nombre del reporte",
                "filters": {"custom": "filters"}
            }
        """
        template = self.get_object()

        # Obtener parámetros opcionales
        name = request.data.get('name')
        custom_filters = request.data.get('filters', {})

        # Generar reporte
        report = template.generate_report(
            user=request.user,
            custom_filters=custom_filters
        )

        # Actualizar nombre si se proporcionó
        if name:
            report.name = name
            report.save(update_fields=['name'])

        # TODO: Aquí se dispararía el proceso de generación asíncrono (Celery)
        # Por ahora, simulamos que está en procesamiento
        report.mark_as_processing()

        serializer = ReportSerializer(report)
        return Response({
            'message': 'Reporte en generación',
            'report': serializer.data
        }, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def duplicate(self, request, uuid=None):
        """
        Duplica un template existente.

        POST /api/reports/templates/{uuid}/duplicate/
        Body (opcional):
            {
                "name": "Nombre del nuevo template"
            }
        """
        template = self.get_object()

        # Crear copia
        new_template = ReportTemplate.objects.create(
            name=request.data.get('name', f"{template.name} (Copia)"),
            description=template.description,
            report_type=template.report_type,
            filters=template.filters,
            columns=template.columns,
            aggregations=template.aggregations,
            grouping=template.grouping,
            sorting=template.sorting,
            export_format=template.export_format,
            chart_config=template.chart_config,
            is_public=False,  # Las copias son privadas por defecto
            tour=template.tour,
            created_by=request.user
        )

        serializer = self.get_serializer(new_template)
        return Response({
            'message': 'Template duplicado exitosamente',
            'template': serializer.data
        }, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def toggle_favorite(self, request, uuid=None):
        """
        Marca o desmarca un template como favorito.

        POST /api/reports/templates/{uuid}/toggle-favorite/
        """
        template = self.get_object()
        template.is_favorite = not template.is_favorite
        template.save(update_fields=['is_favorite'])

        serializer = self.get_serializer(template)
        return Response({
            'message': f'Template {"marcado" if template.is_favorite else "desmarcado"} como favorito',
            'template': serializer.data
        })

    @action(detail=False, methods=['get'])
    def favorites(self, request):
        """
        Lista templates marcados como favoritos.

        GET /api/reports/templates/favorites/
        """
        templates = self.get_queryset().filter(is_favorite=True)

        page = self.paginate_queryset(templates)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(templates, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def my_templates(self, request):
        """
        Lista templates creados por el usuario actual.

        GET /api/reports/templates/my-templates/
        """
        templates = ReportTemplate.objects.filter(created_by=request.user)

        page = self.paginate_queryset(templates)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(templates, many=True)
        return Response(serializer.data)


class ReportViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestión de reportes.

    Endpoints:
        GET    /api/reports/                  - Listar reportes
        POST   /api/reports/                  - Crear reporte
        GET    /api/reports/{uuid}/           - Detalle de reporte
        PUT    /api/reports/{uuid}/           - Actualizar reporte
        PATCH  /api/reports/{uuid}/           - Actualización parcial
        DELETE /api/reports/{uuid}/           - Eliminar reporte
        GET    /api/reports/{uuid}/download/  - Descargar archivo
        POST   /api/reports/{uuid}/regenerate/ - Regenerar reporte
        POST   /api/reports/{uuid}/share/     - Compartir reporte
        GET    /api/reports/my-reports/       - Mis reportes
        GET    /api/reports/shared-with-me/   - Reportes compartidos conmigo
        GET    /api/reports/recent/           - Reportes recientes
        GET    /api/reports/stats/            - Estadísticas
    """

    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['status', 'report_type', 'export_format', 'template', 'tour']
    search_fields = ['name']
    ordering_fields = ['name', 'created_at', 'generated_at', 'download_count']
    ordering = ['-created_at']
    lookup_field = 'uuid'

    def get_queryset(self):
        """Filtra reportes según permisos del usuario."""
        queryset = Report.objects.all()

        # Filtrar por usuario si no es staff
        if not self.request.user.is_staff:
            queryset = queryset.filter(
                Q(generated_by=self.request.user) |
                Q(shares__shared_with=self.request.user)
            ).distinct()

        return queryset.select_related(
            'template', 'tour', 'generated_by'
        ).prefetch_related('shares')

    def get_serializer_class(self):
        """Retorna el serializer según la acción."""
        if self.action == 'list':
            return ReportListSerializer
        elif self.action == 'create':
            return ReportCreateSerializer
        return ReportSerializer

    def perform_create(self, serializer):
        """Crea el reporte y lo marca como pendiente."""
        report = serializer.save(
            generated_by=self.request.user,
            status='pending'
        )

        # TODO: Disparar generación asíncrona con Celery
        report.mark_as_processing()

    @action(detail=True, methods=['get'])
    def download(self, request, uuid=None):
        """
        Descarga el archivo del reporte.

        GET /api/reports/{uuid}/download/
        """
        report = self.get_object()

        # Verificar que esté completado
        if report.status != 'completed':
            return Response(
                {'error': 'El reporte aún no está completado'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Verificar que tenga archivo
        if not report.file_url:
            return Response(
                {'error': 'El reporte no tiene archivo disponible'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Incrementar contador de descargas
        report.increment_download_count()

        # TODO: En producción, generar URL firmada de S3 o similar
        return Response({
            'message': 'Archivo listo para descargar',
            'file_url': report.file_url,
            'file_size': report.file_size,
            'export_format': report.export_format,
        })

    @action(detail=True, methods=['post'])
    def regenerate(self, request, uuid=None):
        """
        Regenera un reporte existente con datos actualizados.

        POST /api/reports/{uuid}/regenerate/
        """
        report = self.get_object()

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
            generated_by=request.user,
            status='pending'
        )

        # TODO: Disparar generación asíncrona
        new_report.mark_as_processing()

        serializer = self.get_serializer(new_report)
        return Response({
            'message': 'Reporte en regeneración',
            'report': serializer.data
        }, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def share(self, request, uuid=None):
        """
        Comparte un reporte con otros usuarios.

        POST /api/reports/{uuid}/share/
        Body:
            {
                "shared_with": "uuid-del-usuario",
                "message": "Mensaje opcional",
                "can_edit": false,
                "expires_at": "2024-12-31T23:59:59Z"
            }
        """
        report = self.get_object()

        # Validar que el reporte esté completado
        if report.status != 'completed':
            return Response(
                {'error': 'Solo se pueden compartir reportes completados'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Crear share
        serializer = ReportShareCreateSerializer(
            data=request.data,
            context={'request': request}
        )
        serializer.is_valid(raise_exception=True)

        share = serializer.save(
            report=report,
            shared_by=request.user
        )

        # TODO: Enviar notificación al destinatario

        share_serializer = ReportShareSerializer(share)
        return Response({
            'message': 'Reporte compartido exitosamente',
            'share': share_serializer.data
        }, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['get'])
    def my_reports(self, request):
        """
        Lista reportes generados por el usuario actual.

        GET /api/reports/my-reports/
        Query params: ?status=completed&report_type=financial
        """
        reports = Report.objects.filter(generated_by=request.user)

        # Filtrar por status si se especifica
        status_filter = request.query_params.get('status')
        if status_filter:
            reports = reports.filter(status=status_filter)

        # Filtrar por tipo si se especifica
        type_filter = request.query_params.get('report_type')
        if type_filter:
            reports = reports.filter(report_type=type_filter)

        # Ordenar
        reports = reports.order_by('-created_at')

        page = self.paginate_queryset(reports)
        if page is not None:
            serializer = ReportListSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = ReportListSerializer(reports, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def shared_with_me(self, request):
        """
        Lista reportes compartidos con el usuario actual.

        GET /api/reports/shared-with-me/
        """
        # Obtener reportes compartidos que no hayan expirado
        shares = ReportShare.objects.filter(
            shared_with=request.user
        ).filter(
            Q(expires_at__isnull=True) | Q(expires_at__gt=timezone.now())
        ).select_related('report')

        reports = [share.report for share in shares]

        page = self.paginate_queryset(reports)
        if page is not None:
            serializer = ReportListSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = ReportListSerializer(reports, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def recent(self, request):
        """
        Lista reportes recientes (últimos 30 días).

        GET /api/reports/recent/
        """
        from datetime import timedelta

        thirty_days_ago = timezone.now() - timedelta(days=30)
        reports = self.get_queryset().filter(
            created_at__gte=thirty_days_ago,
            status='completed'
        ).order_by('-generated_at')[:20]

        serializer = ReportListSerializer(reports, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def stats(self, request):
        """
        Estadísticas generales de reportes.

        GET /api/reports/stats/
        Query params: ?tour={uuid}
        """
        queryset = self.get_queryset()

        # Filtrar por tour si se especifica
        tour_uuid = request.query_params.get('tour')
        if tour_uuid:
            queryset = queryset.filter(tour__uuid=tour_uuid)

        # Calcular estadísticas
        total_reports = queryset.count()

        reports_by_type = dict(
            queryset.values('report_type').annotate(count=Count('id')).values_list('report_type', 'count')
        )

        reports_by_status = dict(
            queryset.values('status').annotate(count=Count('id')).values_list('status', 'count')
        )

        total_downloads = queryset.aggregate(total=Sum('download_count'))['total'] or 0
        total_views = queryset.aggregate(total=Sum('view_count'))['total'] or 0

        avg_generation_time = queryset.filter(
            generation_time__isnull=False
        ).aggregate(avg=Avg('generation_time'))['avg'] or 0

        # Templates más usados
        most_used_templates = list(
            queryset.filter(template__isnull=False)
            .values('template__name', 'template__uuid')
            .annotate(count=Count('id'))
            .order_by('-count')[:5]
        )

        # Reportes recientes
        recent_reports = ReportListSerializer(
            queryset.filter(status='completed').order_by('-generated_at')[:10],
            many=True
        ).data

        stats_data = {
            'total_reports': total_reports,
            'reports_by_type': reports_by_type,
            'reports_by_status': reports_by_status,
            'total_downloads': total_downloads,
            'total_views': total_views,
            'avg_generation_time': round(avg_generation_time, 2),
            'most_used_templates': most_used_templates,
            'recent_reports': recent_reports,
        }

        serializer = ReportStatsSerializer(stats_data)
        return Response(serializer.data)


class ScheduledReportViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestión de reportes programados.

    Endpoints:
        GET    /api/reports/scheduled/              - Listar programados
        POST   /api/reports/scheduled/              - Crear programado
        GET    /api/reports/scheduled/{uuid}/       - Detalle de programado
        PUT    /api/reports/scheduled/{uuid}/       - Actualizar programado
        PATCH  /api/reports/scheduled/{uuid}/       - Actualización parcial
        DELETE /api/reports/scheduled/{uuid}/       - Eliminar programado
        POST   /api/reports/scheduled/{uuid}/execute/ - Ejecutar manualmente
        POST   /api/reports/scheduled/{uuid}/toggle/ - Activar/desactivar
    """

    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['frequency', 'is_active', 'template', 'tour']
    search_fields = ['name', 'description']
    ordering_fields = ['name', 'next_run', 'created_at']
    ordering = ['next_run']
    lookup_field = 'uuid'

    def get_queryset(self):
        """Filtra reportes programados según permisos del usuario."""
        queryset = ScheduledReport.objects.all()

        # Filtrar por usuario si no es staff
        if not self.request.user.is_staff:
            queryset = queryset.filter(created_by=self.request.user)

        return queryset.select_related('template', 'tour', 'created_by')

    def get_serializer_class(self):
        """Retorna el serializer según la acción."""
        if self.action == 'list':
            return ScheduledReportListSerializer
        elif self.action == 'create':
            return ScheduledReportCreateSerializer
        return ScheduledReportSerializer

    def perform_create(self, serializer):
        """Crea el reporte programado y calcula próxima ejecución."""
        scheduled_report = serializer.save(created_by=self.request.user)

        # Calcular próxima ejecución
        scheduled_report.next_run = scheduled_report.calculate_next_run()
        scheduled_report.save(update_fields=['next_run'])

    @action(detail=True, methods=['post'])
    def execute(self, request, uuid=None):
        """
        Ejecuta manualmente un reporte programado.

        POST /api/reports/scheduled/{uuid}/execute/
        """
        scheduled_report = self.get_object()

        try:
            # Ejecutar
            report = scheduled_report.execute()

            return Response({
                'message': 'Reporte ejecutado exitosamente',
                'report': ReportSerializer(report).data
            })

        except Exception as e:
            return Response(
                {'error': f'Error al ejecutar reporte: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=True, methods=['post'])
    def toggle(self, request, uuid=None):
        """
        Activa o desactiva un reporte programado.

        POST /api/reports/scheduled/{uuid}/toggle/
        """
        scheduled_report = self.get_object()
        scheduled_report.is_active = not scheduled_report.is_active
        scheduled_report.save(update_fields=['is_active'])

        serializer = self.get_serializer(scheduled_report)
        return Response({
            'message': f'Reporte programado {"activado" if scheduled_report.is_active else "desactivado"}',
            'scheduled_report': serializer.data
        })


class ReportShareViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet de solo lectura para reportes compartidos.

    Endpoints:
        GET /api/reports/shares/         - Listar compartidos
        GET /api/reports/shares/{id}/    - Detalle de compartido
    """

    serializer_class = ReportShareSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_fields = ['report', 'shared_by', 'shared_with']
    ordering = ['-created_at']

    def get_queryset(self):
        """Filtra compartidos según permisos del usuario."""
        queryset = ReportShare.objects.all()

        # Solo ver los que involucran al usuario
        if not self.request.user.is_staff:
            queryset = queryset.filter(
                Q(shared_by=self.request.user) |
                Q(shared_with=self.request.user)
            )

        return queryset.select_related('report', 'shared_by', 'shared_with')
