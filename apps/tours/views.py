"""
Views y ViewSets para el módulo Tours.
"""

from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Count, Q, Prefetch
from django.utils import timezone
from apps.core.views import BaseViewSet, OwnerFilterMixin, SearchFilterMixin
from apps.core.permissions import IsOwner, IsTourMember, IsTourAdmin
from .models import Tour, TourMember
from .serializers import (
    TourSerializer,
    TourListSerializer,
    TourCreateSerializer,
    TourUpdateSerializer,
    TourStatsSerializer,
    TourStatusUpdateSerializer,
    TourMemberSerializer,
    TourInviteMemberSerializer
)
import logging

logger = logging.getLogger(__name__)


class TourViewSet(OwnerFilterMixin, SearchFilterMixin, BaseViewSet):
    """
    ViewSet para gestión de Tours.

    Endpoints:
        - GET    /api/tours/              - Listar tours del usuario
        - POST   /api/tours/              - Crear nuevo tour
        - GET    /api/tours/{uuid}/       - Obtener detalle de tour
        - PUT    /api/tours/{uuid}/       - Actualizar tour completo
        - PATCH  /api/tours/{uuid}/       - Actualizar parcial
        - DELETE /api/tours/{uuid}/       - Eliminar tour (soft delete)

    Acciones custom:
        - POST   /api/tours/{uuid}/activate/      - Activar tour
        - POST   /api/tours/{uuid}/complete/      - Completar tour
        - POST   /api/tours/{uuid}/cancel/        - Cancelar tour
        - GET    /api/tours/{uuid}/stats/         - Estadísticas del tour
        - POST   /api/tours/{uuid}/invite_member/ - Invitar miembro
        - GET    /api/tours/my_tours/             - Tours donde soy miembro

    Permisos:
        - list, create: Usuario autenticado
        - retrieve: Miembro del tour
        - update, destroy: Owner o admin del tour
    """

    queryset = Tour.objects.all()
    serializer_class = TourSerializer
    permission_classes = [IsAuthenticated]
    search_fields = ['name', 'artist_name', 'description', 'genre']
    filterset_fields = ['status', 'start_date', 'end_date']

    def get_queryset(self):
        """
        Retorna queryset optimizado según la acción.

        Returns:
            QuerySet: Queryset filtrado y optimizado
        """
        queryset = super().get_queryset()

        # Optimizar queries según acción
        if self.action == 'list':
            # Para listado, prefetch members y events
            queryset = queryset.select_related('owner')
            queryset = queryset.prefetch_related(
                Prefetch(
                    'members',
                    queryset=TourMember.objects.filter(is_active=True)
                )
            )
            # Agregar counts para evitar queries adicionales
            queryset = queryset.annotate(
                members_count_cache=Count('members', filter=Q(members__is_active=True)),
                events_count_cache=Count('events', filter=Q(events__is_deleted=False))
            )

        elif self.action == 'retrieve':
            # Para detalle, traer todo
            queryset = queryset.select_related('owner')
            queryset = queryset.prefetch_related(
                Prefetch(
                    'members',
                    queryset=TourMember.objects.select_related('user').filter(is_active=True)
                )
            )

        return queryset

    def get_serializer_class(self):
        """
        Retorna el serializer apropiado según la acción.

        Returns:
            Serializer: Clase del serializer
        """
        if self.action == 'list':
            return TourListSerializer
        elif self.action == 'create':
            return TourCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return TourUpdateSerializer
        elif self.action == 'stats':
            return TourStatsSerializer
        return TourSerializer

    def get_permissions(self):
        """
        Retorna permisos según la acción.

        Returns:
            list: Lista de permisos
        """
        if self.action in ['retrieve', 'stats']:
            # Para ver, debe ser miembro del tour
            return [IsAuthenticated(), IsTourMember()]
        elif self.action in ['update', 'partial_update', 'destroy',
                             'activate', 'complete', 'cancel']:
            # Para editar/eliminar, debe ser owner o admin
            return [IsAuthenticated(), IsTourAdmin()]
        elif self.action == 'invite_member':
            # Solo admin puede invitar
            return [IsAuthenticated(), IsTourAdmin()]

        return super().get_permissions()

    def perform_create(self, serializer):
        """
        Crea el tour y añade al owner como tour_manager.

        Args:
            serializer: Serializer con datos validados
        """
        tour = serializer.save(owner=self.request.user)

        # Crear TourMember para el owner
        TourMember.objects.create(
            tour=tour,
            user=self.request.user,
            role='tour_manager',
            position='Tour Manager'
        )

        logger.info(
            f"Tour created: {tour.uuid} by user {self.request.user.email}",
            extra={'tour_uuid': str(tour.uuid), 'user_id': self.request.user.id}
        )

    @action(detail=True, methods=['post'])
    def activate(self, request, uuid=None):
        """
        Activa el tour.

        URL: POST /api/tours/{uuid}/activate/

        Returns:
            Response: Tour actualizado
        """
        tour = self.get_object()

        if tour.status != 'draft':
            return Response(
                {'error': 'Solo se pueden activar tours en estado borrador'},
                status=status.HTTP_400_BAD_REQUEST
            )

        tour.activate()

        serializer = self.get_serializer(tour)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'])
    def complete(self, request, uuid=None):
        """
        Marca el tour como completado.

        URL: POST /api/tours/{uuid}/complete/

        Returns:
            Response: Tour actualizado
        """
        tour = self.get_object()

        if tour.status != 'active':
            return Response(
                {'error': 'Solo se pueden completar tours activos'},
                status=status.HTTP_400_BAD_REQUEST
            )

        tour.complete()

        serializer = self.get_serializer(tour)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'])
    def cancel(self, request, uuid=None):
        """
        Cancela el tour.

        URL: POST /api/tours/{uuid}/cancel/

        Returns:
            Response: Tour actualizado
        """
        tour = self.get_object()

        if tour.status in ['completed', 'cancelled']:
            return Response(
                {'error': 'No se puede cancelar un tour completado o ya cancelado'},
                status=status.HTTP_400_BAD_REQUEST
            )

        tour.cancel()

        serializer = self.get_serializer(tour)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @action(detail=True, methods=['get'])
    def stats(self, request, uuid=None):
        """
        Obtiene estadísticas del tour.

        URL: GET /api/tours/{uuid}/stats/

        Returns:
            Response: Estadísticas del tour
        """
        tour = self.get_object()

        # Calcular estadísticas
        members = tour.members.all()
        active_members = members.filter(is_active=True)

        # TODO: Filtrar eventos por fecha cuando exista el modelo Event
        stats_data = {
            'tour_uuid': tour.uuid,
            'tour_name': tour.name,
            'status': tour.status,
            'duration_days': tour.duration_days,
            'members_count': members.count(),
            'active_members_count': active_members.count(),
            'events_count': tour.get_events_count(),
            'upcoming_events_count': 0,  # TODO: Implementar cuando exista Event
            'past_events_count': 0,      # TODO: Implementar cuando exista Event
            'budget': tour.budget or 0,
            'currency': tour.currency,
            'has_spotify_integration': tour.has_spotify_integration,
            'has_google_sheet': tour.has_google_sheet,
        }

        serializer = TourStatsSerializer(stats_data)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'])
    def invite_member(self, request, uuid=None):
        """
        Invita un miembro al tour.

        URL: POST /api/tours/{uuid}/invite_member/

        Body:
            {
                "email": "user@example.com",
                "role": "member",
                "position": "Técnico de sonido",
                "notes": "..."
            }

        Returns:
            Response: TourMember creado
        """
        tour = self.get_object()

        serializer = TourInviteMemberSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data['email']
        role = serializer.validated_data.get('role', 'member')
        position = serializer.validated_data.get('position', '')
        notes = serializer.validated_data.get('notes', '')

        # Obtener usuario
        from django.contrib.auth import get_user_model
        User = get_user_model()
        user = User.objects.get(email=email)

        # Verificar si ya es miembro
        existing = TourMember.objects.filter(
            tour=tour,
            user=user,
            is_active=True
        ).first()

        if existing:
            return Response(
                {'error': 'Este usuario ya es miembro del tour'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Crear TourMember
        member = TourMember.objects.create(
            tour=tour,
            user=user,
            role=role,
            position=position,
            notes=notes
        )

        logger.info(
            f"Member {user.email} invited to tour {tour.uuid}",
            extra={'tour_uuid': str(tour.uuid), 'member_uuid': str(member.uuid)}
        )

        member_serializer = TourMemberSerializer(member)
        return Response(member_serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['get'])
    def my_tours(self, request):
        """
        Lista tours donde el usuario es miembro.

        URL: GET /api/tours/my_tours/

        Returns:
            Response: Lista de tours
        """
        # Obtener tours donde es miembro
        member_tours = TourMember.objects.filter(
            user=request.user,
            is_active=True
        ).values_list('tour_id', flat=True)

        queryset = Tour.objects.filter(id__in=member_tours)
        queryset = queryset.select_related('owner')
        queryset = queryset.annotate(
            members_count_cache=Count('members', filter=Q(members__is_active=True))
        )

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = TourListSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = TourListSerializer(queryset, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class TourMemberViewSet(BaseViewSet):
    """
    ViewSet para gestión de miembros del tour.

    Endpoints:
        - GET    /api/tours/members/              - Listar miembros
        - POST   /api/tours/members/              - Añadir miembro
        - GET    /api/tours/members/{uuid}/       - Detalle de miembro
        - PATCH  /api/tours/members/{uuid}/       - Actualizar miembro
        - DELETE /api/tours/members/{uuid}/       - Eliminar miembro

    Acciones custom:
        - POST /api/tours/members/{uuid}/deactivate/  - Desactivar miembro
        - POST /api/tours/members/{uuid}/reactivate/  - Reactivar miembro
        - POST /api/tours/members/{uuid}/change_role/ - Cambiar rol

    Permisos:
        - Solo admins del tour pueden gestionar miembros
    """

    queryset = TourMember.objects.all()
    serializer_class = TourMemberSerializer
    permission_classes = [IsAuthenticated, IsTourAdmin]
    filterset_fields = ['tour', 'role', 'is_active']

    def get_queryset(self):
        """
        Retorna queryset optimizado.

        Returns:
            QuerySet: Queryset filtrado
        """
        queryset = super().get_queryset()
        queryset = queryset.select_related('tour', 'user')

        # Filtrar por tour si se proporciona
        tour_uuid = self.request.query_params.get('tour_uuid')
        if tour_uuid:
            queryset = queryset.filter(tour__uuid=tour_uuid)

        return queryset

    @action(detail=True, methods=['post'])
    def deactivate(self, request, uuid=None):
        """
        Desactiva un miembro del tour.

        URL: POST /api/tours/members/{uuid}/deactivate/

        Returns:
            Response: Miembro actualizado
        """
        member = self.get_object()

        if member.role == 'tour_manager':
            return Response(
                {'error': 'No se puede desactivar al Tour Manager'},
                status=status.HTTP_400_BAD_REQUEST
            )

        member.deactivate()

        serializer = self.get_serializer(member)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'])
    def reactivate(self, request, uuid=None):
        """
        Reactiva un miembro del tour.

        URL: POST /api/tours/members/{uuid}/reactivate/

        Returns:
            Response: Miembro actualizado
        """
        member = self.get_object()
        member.reactivate()

        serializer = self.get_serializer(member)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'])
    def change_role(self, request, uuid=None):
        """
        Cambia el rol de un miembro.

        URL: POST /api/tours/members/{uuid}/change_role/

        Body:
            {
                "role": "admin"
            }

        Returns:
            Response: Miembro actualizado
        """
        member = self.get_object()
        new_role = request.data.get('role')

        if not new_role:
            return Response(
                {'error': 'Se requiere el campo "role"'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            member.change_role(new_role)
        except ValueError as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = self.get_serializer(member)
        return Response(serializer.data, status=status.HTTP_200_OK)
