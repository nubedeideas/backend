"""
Views y ViewSets base para el proyecto Giras.

Proporciona ViewSets base con funcionalidad común.
"""

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Q
import logging

logger = logging.getLogger(__name__)


class BaseViewSet(viewsets.ModelViewSet):
    """
    ViewSet base para todos los ViewSets del proyecto.

    Características:
        - Lookup por UUID (no por ID)
        - Soft delete integrado
        - Queryset filtering por defecto (excluye eliminados)
        - Logging automático de acciones

    Ejemplo de uso:
        ```python
        class TourViewSet(BaseViewSet):
            queryset = Tour.objects.all()
            serializer_class = TourSerializer
        ```
    """

    lookup_field = 'uuid'
    lookup_url_kwarg = 'uuid'

    def get_queryset(self):
        """
        Retorna el queryset base excluyendo objetos eliminados.

        Returns:
            QuerySet: Queryset filtrado
        """
        queryset = super().get_queryset()

        # Excluir objetos eliminados por defecto
        if hasattr(queryset.model, 'is_deleted'):
            queryset = queryset.filter(is_deleted=False)

        return queryset

    def perform_create(self, serializer):
        """
        Ejecuta la creación del objeto con logging.

        Args:
            serializer: Serializer con datos validados
        """
        instance = serializer.save()
        logger.info(
            f"{self.__class__.__name__}: Created {instance}",
            extra={
                'user': self.request.user.id if self.request.user.is_authenticated else None,
                'model': instance.__class__.__name__,
                'uuid': str(instance.uuid) if hasattr(instance, 'uuid') else None,
            }
        )

    def perform_update(self, serializer):
        """
        Ejecuta la actualización del objeto con logging.

        Args:
            serializer: Serializer con datos validados
        """
        instance = serializer.save()
        logger.info(
            f"{self.__class__.__name__}: Updated {instance}",
            extra={
                'user': self.request.user.id if self.request.user.is_authenticated else None,
                'model': instance.__class__.__name__,
                'uuid': str(instance.uuid) if hasattr(instance, 'uuid') else None,
            }
        )

    def perform_destroy(self, instance):
        """
        Ejecuta soft delete del objeto con logging.

        Args:
            instance: Instancia a eliminar
        """
        # Soft delete si el modelo lo soporta
        if hasattr(instance, 'delete'):
            instance.delete()  # Llama al método delete del BaseModel (soft delete)
        else:
            instance.delete(hard=True)

        logger.info(
            f"{self.__class__.__name__}: Deleted {instance}",
            extra={
                'user': self.request.user.id if self.request.user.is_authenticated else None,
                'model': instance.__class__.__name__,
                'uuid': str(instance.uuid) if hasattr(instance, 'uuid') else None,
            }
        )

    @action(detail=False, methods=['get'])
    def deleted(self, request):
        """
        Endpoint para listar objetos eliminados (soft deleted).

        Returns:
            Response: Lista de objetos eliminados

        URL: /api/resource/deleted/
        """
        queryset = self.get_queryset().model.objects.filter(is_deleted=True)

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)

        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def restore(self, request, uuid=None):
        """
        Endpoint para restaurar un objeto eliminado.

        Args:
            uuid: UUID del objeto a restaurar

        Returns:
            Response: Objeto restaurado

        URL: POST /api/resource/{uuid}/restore/
        """
        instance = self.get_queryset().model.objects.get(uuid=uuid, is_deleted=True)

        if hasattr(instance, 'restore'):
            instance.restore()
            logger.info(
                f"{self.__class__.__name__}: Restored {instance}",
                extra={'user': request.user.id, 'uuid': str(uuid)}
            )

            serializer = self.get_serializer(instance)
            return Response(serializer.data, status=status.HTTP_200_OK)

        return Response(
            {'error': 'Este objeto no puede ser restaurado'},
            status=status.HTTP_400_BAD_REQUEST
        )


class ReadOnlyBaseViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet base de solo lectura.

    Útil para recursos que no deben ser modificados via API.

    Ejemplo de uso:
        ```python
        class CategoryViewSet(ReadOnlyBaseViewSet):
            queryset = Category.objects.all()
            serializer_class = CategorySerializer
        ```
    """

    lookup_field = 'uuid'
    lookup_url_kwarg = 'uuid'

    def get_queryset(self):
        """
        Retorna el queryset excluyendo objetos eliminados.

        Returns:
            QuerySet: Queryset filtrado
        """
        queryset = super().get_queryset()

        if hasattr(queryset.model, 'is_deleted'):
            queryset = queryset.filter(is_deleted=False)

        return queryset


class BulkActionViewSet(BaseViewSet):
    """
    ViewSet con soporte para acciones masivas (bulk operations).

    Añade endpoints para operaciones en múltiples objetos.

    Ejemplo de uso:
        ```python
        class TourViewSet(BulkActionViewSet):
            queryset = Tour.objects.all()
            serializer_class = TourSerializer
        ```
    """

    @action(detail=False, methods=['post'])
    def bulk_delete(self, request):
        """
        Elimina múltiples objetos (soft delete).

        Request body:
            {
                "uuids": ["uuid1", "uuid2", "uuid3"]
            }

        Returns:
            Response: Número de objetos eliminados
        """
        uuids = request.data.get('uuids', [])

        if not uuids:
            return Response(
                {'error': 'Se requiere el campo "uuids"'},
                status=status.HTTP_400_BAD_REQUEST
            )

        queryset = self.get_queryset().filter(uuid__in=uuids)
        count = queryset.count()

        for instance in queryset:
            self.perform_destroy(instance)

        logger.info(
            f"{self.__class__.__name__}: Bulk deleted {count} objects",
            extra={'user': request.user.id, 'count': count}
        )

        return Response(
            {
                'message': f'{count} objetos eliminados exitosamente',
                'count': count
            },
            status=status.HTTP_200_OK
        )

    @action(detail=False, methods=['post'])
    def bulk_restore(self, request):
        """
        Restaura múltiples objetos eliminados.

        Request body:
            {
                "uuids": ["uuid1", "uuid2", "uuid3"]
            }

        Returns:
            Response: Número de objetos restaurados
        """
        uuids = request.data.get('uuids', [])

        if not uuids:
            return Response(
                {'error': 'Se requiere el campo "uuids"'},
                status=status.HTTP_400_BAD_REQUEST
            )

        queryset = self.get_queryset().model.objects.filter(
            uuid__in=uuids,
            is_deleted=True
        )
        count = queryset.count()

        for instance in queryset:
            if hasattr(instance, 'restore'):
                instance.restore()

        logger.info(
            f"{self.__class__.__name__}: Bulk restored {count} objects",
            extra={'user': request.user.id, 'count': count}
        )

        return Response(
            {
                'message': f'{count} objetos restaurados exitosamente',
                'count': count
            },
            status=status.HTTP_200_OK
        )


class OwnerFilterMixin:
    """
    Mixin que filtra el queryset por owner.

    Solo muestra objetos del usuario autenticado.

    Ejemplo de uso:
        ```python
        class TourViewSet(OwnerFilterMixin, BaseViewSet):
            queryset = Tour.objects.all()
            serializer_class = TourSerializer
        ```
    """

    def get_queryset(self):
        """
        Filtra queryset por owner.

        Returns:
            QuerySet: Queryset filtrado por owner
        """
        queryset = super().get_queryset()

        if hasattr(queryset.model, 'owner'):
            queryset = queryset.filter(owner=self.request.user)

        return queryset


class SearchFilterMixin:
    """
    Mixin que añade búsqueda full-text al queryset.

    Busca en los campos especificados en search_fields.

    Ejemplo de uso:
        ```python
        class TourViewSet(SearchFilterMixin, BaseViewSet):
            queryset = Tour.objects.all()
            serializer_class = TourSerializer
            search_fields = ['name', 'description', 'artist_name']
        ```
    """

    search_fields = []

    def get_queryset(self):
        """
        Aplica búsqueda si hay parámetro 'search'.

        Returns:
            QuerySet: Queryset filtrado por búsqueda
        """
        queryset = super().get_queryset()
        search_query = self.request.query_params.get('search', None)

        if search_query and self.search_fields:
            # Construir Q objects para búsqueda en múltiples campos
            q_objects = Q()
            for field in self.search_fields:
                q_objects |= Q(**{f"{field}__icontains": search_query})

            queryset = queryset.filter(q_objects)

        return queryset
