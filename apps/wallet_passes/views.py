"""
ViewSets para el módulo de Wallet Passes de Giras.
"""

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Count, Q, Sum
from django.utils import timezone
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter

from apps.core.permissions import IsOwnerOrReadOnly, IsTourMemberOrReadOnly
from .models import WalletPassTemplate, WalletPass, WalletPassUpdate
from .serializers import (
    WalletPassTemplateSerializer,
    WalletPassTemplateListSerializer,
    WalletPassSerializer,
    WalletPassListSerializer,
    WalletPassCreateSerializer,
    WalletPassUpdateSerializer,
    WalletPassStatsSerializer,
)


class WalletPassTemplateViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestión de templates de pases digitales.

    Endpoints:
        GET    /api/wallet-passes/templates/             - Listar templates
        POST   /api/wallet-passes/templates/             - Crear template
        GET    /api/wallet-passes/templates/{uuid}/      - Detalle de template
        PUT    /api/wallet-passes/templates/{uuid}/      - Actualizar template
        PATCH  /api/wallet-passes/templates/{uuid}/      - Actualización parcial
        DELETE /api/wallet-passes/templates/{uuid}/      - Eliminar template
        POST   /api/wallet-passes/templates/{uuid}/toggle/ - Activar/desactivar
        GET    /api/wallet-passes/templates/{uuid}/passes/ - Pases del template
        GET    /api/wallet-passes/templates/stats/       - Estadísticas generales
    """

    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['pass_type', 'is_active', 'tour']
    search_fields = ['name', 'organization_name', 'description']
    ordering_fields = ['name', 'created_at', 'updated_at']
    ordering = ['-created_at']
    lookup_field = 'uuid'

    def get_queryset(self):
        """Filtra templates según permisos del usuario."""
        queryset = WalletPassTemplate.objects.all()

        # Filtrar por tour si se especifica
        tour_uuid = self.request.query_params.get('tour', None)
        if tour_uuid:
            queryset = queryset.filter(Q(tour__uuid=tour_uuid) | Q(tour__isnull=True))

        return queryset.select_related('tour', 'created_by').prefetch_related('passes')

    def get_serializer_class(self):
        """Retorna el serializer según la acción."""
        if self.action == 'list':
            return WalletPassTemplateListSerializer
        return WalletPassTemplateSerializer

    def perform_create(self, serializer):
        """Asigna el usuario creador al template."""
        serializer.save(created_by=self.request.user)

    @action(detail=True, methods=['post'])
    def toggle(self, request, uuid=None):
        """
        Activa o desactiva un template.

        POST /api/wallet-passes/templates/{uuid}/toggle/
        """
        template = self.get_object()
        template.is_active = not template.is_active
        template.save(update_fields=['is_active'])

        serializer = self.get_serializer(template)
        return Response({
            'message': f'Template {"activado" if template.is_active else "desactivado"} exitosamente',
            'template': serializer.data
        })

    @action(detail=True, methods=['get'])
    def passes(self, request, uuid=None):
        """
        Lista los pases generados con este template.

        GET /api/wallet-passes/templates/{uuid}/passes/
        Query params: ?status=active&page=1
        """
        template = self.get_object()
        passes = template.passes.all()

        # Filtrar por status si se especifica
        status_filter = request.query_params.get('status', None)
        if status_filter:
            passes = passes.filter(status=status_filter)

        # Paginar
        page = self.paginate_queryset(passes)
        if page is not None:
            serializer = WalletPassListSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = WalletPassListSerializer(passes, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def stats(self, request):
        """
        Estadísticas generales de templates.

        GET /api/wallet-passes/templates/stats/
        """
        queryset = self.get_queryset()

        stats = {
            'total_templates': queryset.count(),
            'active_templates': queryset.filter(is_active=True).count(),
            'templates_by_type': dict(
                queryset.values('pass_type').annotate(count=Count('id')).values_list('pass_type', 'count')
            ),
            'total_passes_generated': WalletPass.objects.filter(template__in=queryset).count(),
        }

        return Response(stats)


class WalletPassViewSet(viewsets.ModelViewSet):
    """
    ViewSet para gestión de pases digitales.

    Endpoints:
        GET    /api/wallet-passes/                   - Listar pases
        POST   /api/wallet-passes/                   - Crear pase
        GET    /api/wallet-passes/{uuid}/            - Detalle de pase
        PUT    /api/wallet-passes/{uuid}/            - Actualizar pase
        PATCH  /api/wallet-passes/{uuid}/            - Actualización parcial
        DELETE /api/wallet-passes/{uuid}/            - Eliminar pase
        GET    /api/wallet-passes/{uuid}/download/   - Descargar pase
        POST   /api/wallet-passes/{uuid}/redeem/     - Canjear pase
        POST   /api/wallet-passes/{uuid}/revoke/     - Revocar pase
        GET    /api/wallet-passes/{uuid}/verify/     - Verificar validez
        GET    /api/wallet-passes/my-passes/         - Mis pases
        GET    /api/wallet-passes/stats/             - Estadísticas
    """

    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['status', 'template', 'event', 'user']
    search_fields = ['serial_number', 'holder_name', 'holder_email']
    ordering_fields = ['issued_at', 'expires_at', 'download_count', 'scan_count']
    ordering = ['-issued_at']
    lookup_field = 'uuid'

    def get_queryset(self):
        """Filtra pases según permisos del usuario."""
        queryset = WalletPass.objects.all()

        # Filtrar por usuario si se especifica
        if not self.request.user.is_staff:
            queryset = queryset.filter(
                Q(user=self.request.user) | Q(template__created_by=self.request.user)
            )

        return queryset.select_related(
            'template', 'event', 'event__venue', 'event__tour', 'user'
        ).prefetch_related('updates')

    def get_serializer_class(self):
        """Retorna el serializer según la acción."""
        if self.action == 'list':
            return WalletPassListSerializer
        elif self.action == 'create':
            return WalletPassCreateSerializer
        return WalletPassSerializer

    def perform_create(self, serializer):
        """Crea el pase y registra la emisión."""
        wallet_pass = serializer.save()

        # Registrar emisión
        WalletPassUpdate.objects.create(
            wallet_pass=wallet_pass,
            update_type='issued',
            description='Pase emitido',
            created_by=self.request.user
        )

    @action(detail=False, methods=['get'])
    def my_passes(self, request):
        """
        Retorna los pases del usuario autenticado.

        GET /api/wallet-passes/my-passes/
        Query params: ?status=active
        """
        passes = WalletPass.objects.filter(user=request.user)

        # Filtrar por status si se especifica
        status_filter = request.query_params.get('status', None)
        if status_filter:
            passes = passes.filter(status=status_filter)

        # Ordenar por fecha de emisión
        passes = passes.order_by('-issued_at')

        # Paginar
        page = self.paginate_queryset(passes)
        if page is not None:
            serializer = WalletPassListSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = WalletPassListSerializer(passes, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['get'])
    def download(self, request, uuid=None):
        """
        Descarga el archivo del pase digital.

        GET /api/wallet-passes/{uuid}/download/

        Returns:
            JSON con información del pase y URL de descarga
            (En producción, esto generaría el archivo .pkpass o .pkpass)
        """
        wallet_pass = self.get_object()

        # Verificar que el pase esté activo
        if not wallet_pass.is_active():
            return Response(
                {'error': 'Este pase no está activo'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Incrementar contador de descargas
        wallet_pass.increment_download_count()

        # Registrar descarga
        WalletPassUpdate.objects.create(
            wallet_pass=wallet_pass,
            update_type='downloaded',
            description=f'Pase descargado (total: {wallet_pass.download_count})',
            created_by=request.user
        )

        # TODO: Implementar generación del archivo .pkpass para Apple Wallet
        # TODO: Implementar generación del archivo para Google Pay

        serializer = self.get_serializer(wallet_pass)
        return Response({
            'message': 'Pase listo para descargar',
            'pass': serializer.data,
            'download_url': f'/api/wallet-passes/{wallet_pass.uuid}/download-file/',
            # En producción, aquí iría la URL del archivo generado
        })

    @action(detail=True, methods=['post'])
    def redeem(self, request, uuid=None):
        """
        Marca el pase como canjeado/escaneado.

        POST /api/wallet-passes/{uuid}/redeem/
        Body (opcional):
            {
                "notes": "Notas adicionales sobre el canje"
            }
        """
        wallet_pass = self.get_object()

        # Verificar si puede ser canjeado
        if not wallet_pass.can_be_redeemed():
            return Response(
                {'error': 'Este pase no puede ser canjeado'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Canjear el pase
        try:
            wallet_pass.redeem()
            wallet_pass.increment_scan_count()

            # Registrar canje
            notes = request.data.get('notes', '')
            WalletPassUpdate.objects.create(
                wallet_pass=wallet_pass,
                update_type='redeemed',
                description=f'Pase canjeado. {notes}',
                metadata={'notes': notes},
                created_by=request.user
            )

            serializer = self.get_serializer(wallet_pass)
            return Response({
                'message': 'Pase canjeado exitosamente',
                'pass': serializer.data
            })

        except ValueError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=True, methods=['post'])
    def revoke(self, request, uuid=None):
        """
        Revoca un pase (lo marca como inválido).

        POST /api/wallet-passes/{uuid}/revoke/
        Body:
            {
                "reason": "Motivo de la revocación"
            }
        """
        wallet_pass = self.get_object()

        # Verificar que no esté ya revocado
        if wallet_pass.status == 'revoked':
            return Response(
                {'error': 'Este pase ya está revocado'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Revocar el pase
        reason = request.data.get('reason', 'Sin motivo especificado')
        wallet_pass.revoke()

        # Registrar revocación
        WalletPassUpdate.objects.create(
            wallet_pass=wallet_pass,
            update_type='revoked',
            description=f'Pase revocado. Motivo: {reason}',
            metadata={'reason': reason},
            created_by=request.user
        )

        serializer = self.get_serializer(wallet_pass)
        return Response({
            'message': 'Pase revocado exitosamente',
            'pass': serializer.data
        })

    @action(detail=True, methods=['get'])
    def verify(self, request, uuid=None):
        """
        Verifica la validez de un pase.

        GET /api/wallet-passes/{uuid}/verify/

        Returns:
            {
                "is_valid": true/false,
                "status": "active",
                "can_redeem": true/false,
                "is_expired": true/false,
                "details": {...}
            }
        """
        wallet_pass = self.get_object()

        # Incrementar contador de escaneos
        wallet_pass.increment_scan_count()

        # Registrar escaneo
        WalletPassUpdate.objects.create(
            wallet_pass=wallet_pass,
            update_type='scanned',
            description=f'Pase escaneado para verificación (total: {wallet_pass.scan_count})',
            created_by=request.user if request.user.is_authenticated else None
        )

        verification_data = {
            'is_valid': wallet_pass.is_active(),
            'status': wallet_pass.status,
            'can_redeem': wallet_pass.can_be_redeemed(),
            'is_expired': wallet_pass.is_expired(),
            'details': {
                'serial_number': wallet_pass.serial_number,
                'holder_name': wallet_pass.holder_name or wallet_pass.user.get_full_name() if wallet_pass.user else None,
                'event_title': wallet_pass.event.title,
                'event_date': wallet_pass.event.date,
                'venue': wallet_pass.event.venue.name if wallet_pass.event.venue else None,
                'issued_at': wallet_pass.issued_at,
                'expires_at': wallet_pass.expires_at,
                'scan_count': wallet_pass.scan_count,
            }
        }

        return Response(verification_data)

    @action(detail=False, methods=['get'])
    def stats(self, request):
        """
        Estadísticas generales de pases.

        GET /api/wallet-passes/stats/
        Query params: ?tour={uuid}&event={uuid}
        """
        queryset = self.get_queryset()

        # Filtrar por tour si se especifica
        tour_uuid = request.query_params.get('tour', None)
        if tour_uuid:
            queryset = queryset.filter(event__tour__uuid=tour_uuid)

        # Filtrar por evento si se especifica
        event_uuid = request.query_params.get('event', None)
        if event_uuid:
            queryset = queryset.filter(event__uuid=event_uuid)

        # Calcular estadísticas
        total_passes = queryset.count()

        passes_by_status = dict(
            queryset.values('status').annotate(count=Count('id')).values_list('status', 'count')
        )

        passes_by_event = dict(
            queryset.values('event__title').annotate(count=Count('id')).values_list('event__title', 'count')
        )

        total_downloads = queryset.aggregate(total=Sum('download_count'))['total'] or 0
        total_scans = queryset.aggregate(total=Sum('scan_count'))['total'] or 0
        total_redeemed = queryset.filter(status='redeemed').count()
        active_passes = queryset.filter(status='active', expires_at__gt=timezone.now()).count()
        expired_passes = queryset.filter(expires_at__lt=timezone.now()).count()

        redemption_rate = (total_redeemed / total_passes * 100) if total_passes > 0 else 0

        stats_data = {
            'total_passes': total_passes,
            'passes_by_status': passes_by_status,
            'passes_by_event': passes_by_event,
            'total_downloads': total_downloads,
            'total_scans': total_scans,
            'total_redeemed': total_redeemed,
            'redemption_rate': round(redemption_rate, 2),
            'active_passes': active_passes,
            'expired_passes': expired_passes,
        }

        serializer = WalletPassStatsSerializer(stats_data)
        return Response(serializer.data)


class WalletPassUpdateViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet de solo lectura para actualizaciones de pases.

    Endpoints:
        GET /api/wallet-passes/updates/         - Listar actualizaciones
        GET /api/wallet-passes/updates/{id}/    - Detalle de actualización
    """

    serializer_class = WalletPassUpdateSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, OrderingFilter]
    filterset_fields = ['wallet_pass', 'update_type']
    ordering = ['-created_at']

    def get_queryset(self):
        """Filtra actualizaciones según permisos del usuario."""
        queryset = WalletPassUpdate.objects.all()

        # Filtrar por usuario si no es staff
        if not self.request.user.is_staff:
            queryset = queryset.filter(
                Q(wallet_pass__user=self.request.user) |
                Q(created_by=self.request.user)
            )

        return queryset.select_related('wallet_pass', 'created_by')
