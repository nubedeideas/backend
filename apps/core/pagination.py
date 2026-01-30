"""
Paginación personalizada para el proyecto Giras.

Define clases de paginación customizadas para la API.
"""

from rest_framework.pagination import PageNumberPagination, CursorPagination
from rest_framework.response import Response
from collections import OrderedDict


class StandardResultsSetPagination(PageNumberPagination):
    """
    Paginación estándar para la mayoría de endpoints.

    Características:
        - 20 items por página por defecto
        - Cliente puede especificar page_size (máximo 100)
        - Incluye metadatos útiles en la respuesta
    """

    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100
    page_query_param = 'page'

    def get_paginated_response(self, data):
        """
        Respuesta paginada con metadatos customizados.

        Args:
            data: Datos paginados

        Returns:
            Response con metadatos de paginación
        """
        return Response(OrderedDict([
            ('count', self.page.paginator.count),
            ('next', self.get_next_link()),
            ('previous', self.get_previous_link()),
            ('page_size', self.page_size),
            ('total_pages', self.page.paginator.num_pages),
            ('current_page', self.page.number),
            ('results', data)
        ]))


class LargeResultsSetPagination(PageNumberPagination):
    """
    Paginación para listados grandes.

    Características:
        - 50 items por página por defecto
        - Útil para exports o reportes
    """

    page_size = 50
    page_size_query_param = 'page_size'
    max_page_size = 200
    page_query_param = 'page'


class SmallResultsSetPagination(PageNumberPagination):
    """
    Paginación para listados pequeños.

    Características:
        - 10 items por página por defecto
        - Útil para dropdowns o selects
    """

    page_size = 10
    page_size_query_param = 'page_size'
    max_page_size = 50
    page_query_param = 'page'


class TimelinePagination(CursorPagination):
    """
    Paginación basada en cursor para feeds/timelines.

    Características:
        - Paginación eficiente para grandes datasets
        - Ordenado por fecha de creación (más reciente primero)
        - Previene problemas con items duplicados o faltantes
    """

    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100
    ordering = '-created_at'
    cursor_query_param = 'cursor'

    def get_paginated_response(self, data):
        """
        Respuesta paginada con cursor.

        Args:
            data: Datos paginados

        Returns:
            Response con next/previous cursors
        """
        return Response(OrderedDict([
            ('next', self.get_next_link()),
            ('previous', self.get_previous_link()),
            ('results', data)
        ]))


class NoPagination(PageNumberPagination):
    """
    Sin paginación (retorna todos los resultados).

    ⚠️ USAR CON CUIDADO: Solo para datasets pequeños.

    Ejemplo de uso:
        ```python
        class CategoryViewSet(viewsets.ReadOnlyModelViewSet):
            pagination_class = NoPagination  # Solo si hay pocas categorías
        ```
    """

    page_size = None
