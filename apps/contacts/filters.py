"""
Filtros para el módulo de Contactos.
"""

import django_filters
from django.db.models import Q
from .models import Contact, ContactGroup, ContactRole


class ContactFilter(django_filters.FilterSet):
    """
    Filtro para contactos.

    Ejemplo de uso:
        GET /api/contacts/?search=john&country=USA&is_favorite=true
    """

    # Búsqueda de texto
    search = django_filters.CharFilter(
        method='filter_search',
        label='Búsqueda',
        help_text='Busca en nombre, empresa, email, teléfono'
    )

    # Filtros de tipo
    contact_type = django_filters.ChoiceFilter(
        choices=Contact.CONTACT_TYPES,
        label='Tipo de Contacto'
    )

    # Filtros de rol y grupo
    role = django_filters.UUIDFilter(
        field_name='role__uuid',
        label='Rol UUID'
    )

    role_slug = django_filters.CharFilter(
        field_name='role__slug',
        lookup_expr='iexact',
        label='Rol Slug'
    )

    group = django_filters.UUIDFilter(
        field_name='groups__uuid',
        label='Grupo UUID'
    )

    # Filtros geográficos
    city = django_filters.CharFilter(
        lookup_expr='iexact',
        label='Ciudad'
    )

    country = django_filters.CharFilter(
        lookup_expr='iexact',
        label='País'
    )

    # Filtros booleanos
    is_favorite = django_filters.BooleanFilter(
        label='Favorito'
    )

    is_emergency = django_filters.BooleanFilter(
        label='Emergencia'
    )

    has_email = django_filters.BooleanFilter(
        method='filter_has_email',
        label='Con Email'
    )

    has_phone = django_filters.BooleanFilter(
        method='filter_has_phone',
        label='Con Teléfono'
    )

    class Meta:
        model = Contact
        fields = [
            'search',
            'contact_type',
            'role',
            'role_slug',
            'group',
            'city',
            'country',
            'is_favorite',
            'is_emergency',
            'has_email',
            'has_phone',
        ]

    def filter_search(self, queryset, name, value):
        """Búsqueda de texto en múltiples campos."""
        return queryset.filter(
            Q(first_name__icontains=value) |
            Q(last_name__icontains=value) |
            Q(company_name__icontains=value) |
            Q(job_title__icontains=value) |
            Q(primary_email__icontains=value) |
            Q(primary_phone__icontains=value) |
            Q(notes__icontains=value)
        )

    def filter_has_email(self, queryset, name, value):
        """Filtra contactos con email."""
        if value:
            return queryset.exclude(primary_email='')
        else:
            return queryset.filter(primary_email='')

    def filter_has_phone(self, queryset, name, value):
        """Filtra contactos con teléfono."""
        if value:
            return queryset.exclude(primary_phone='')
        else:
            return queryset.filter(primary_phone='')
