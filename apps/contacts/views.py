"""
Views para el módulo de Contactos de Giras.
"""

from django.db.models import Count, Q
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from apps.core.views import BaseViewSet
from .models import Contact, ContactRole, ContactGroup, ContactEmail, ContactPhone, ContactSocialMedia
from .serializers import (
    ContactSerializer,
    ContactListSerializer,
    ContactCreateSerializer,
    ContactWithDetailsSerializer,
    ContactStatsSerializer,
    ContactRoleSerializer,
    ContactRoleListSerializer,
    ContactGroupSerializer,
    ContactGroupListSerializer,
    ContactEmailSerializer,
    ContactPhoneSerializer,
    ContactSocialMediaSerializer,
)


class ContactViewSet(BaseViewSet):
    """
    ViewSet para gestión de contactos.

    Endpoints:
        - GET    /api/contacts/                   - Listar contactos
        - POST   /api/contacts/                   - Crear contacto
        - GET    /api/contacts/{uuid}/            - Detalle de contacto
        - PUT    /api/contacts/{uuid}/            - Actualizar contacto
        - PATCH  /api/contacts/{uuid}/            - Actualización parcial
        - DELETE /api/contacts/{uuid}/            - Eliminar contacto
        - POST   /api/contacts/{uuid}/add-to-tour/ - Añadir contacto a tour
        - POST   /api/contacts/{uuid}/add-email/  - Añadir email
        - POST   /api/contacts/{uuid}/add-phone/  - Añadir teléfono
        - GET    /api/contacts/favorites/         - Contactos favoritos
        - GET    /api/contacts/emergency/         - Contactos de emergencia
        - GET    /api/contacts/stats/             - Estadísticas
    """

    queryset = Contact.objects.select_related('role', 'created_by').prefetch_related('groups', 'emails', 'phones', 'social_media').all()
    permission_classes = [IsAuthenticated]
    lookup_field = 'uuid'

    def get_serializer_class(self):
        """Retorna el serializer apropiado según la acción."""
        if self.action == 'list':
            return ContactListSerializer
        elif self.action == 'create':
            return ContactCreateSerializer
        elif self.action == 'stats':
            return ContactStatsSerializer
        return ContactSerializer

    def get_queryset(self):
        """Filtra contactos según permisos del usuario."""
        queryset = super().get_queryset()

        # Los usuarios ven sus propios contactos o los de tours donde son miembros
        if not self.request.user.is_staff:
            queryset = queryset.filter(
                Q(created_by=self.request.user) |
                Q(tours__members__user=self.request.user)
            ).distinct()

        return queryset

    @action(detail=True, methods=['post'])
    def add_to_tour(self, request, uuid=None):
        """
        Añade el contacto a un tour.

        Body:
            {
                "tour_uuid": "tour-uuid",
                "role_uuid": "role-uuid" (opcional),
                "notes": "notas" (opcional),
                "is_primary": false
            }
        """
        contact = self.get_object()
        tour_uuid = request.data.get('tour_uuid')
        role_uuid = request.data.get('role_uuid')
        notes = request.data.get('notes', '')
        is_primary = request.data.get('is_primary', False)

        if not tour_uuid:
            return Response(
                {'error': 'tour_uuid requerido'},
                status=status.HTTP_400_BAD_REQUEST
            )

        from apps.tours.models import Tour
        from .models import ContactTourRelation

        try:
            tour = Tour.objects.get(uuid=tour_uuid)

            # Verificar que el usuario es miembro del tour
            if not request.user.is_staff:
                if not tour.members.filter(user=request.user).exists():
                    return Response(
                        {'error': 'No tienes permiso para añadir contactos a este tour'},
                        status=status.HTTP_403_FORBIDDEN
                    )

            # Obtener role si se proporcionó
            role = None
            if role_uuid:
                role = ContactRole.objects.get(uuid=role_uuid)

            # Crear o actualizar relación
            relation, created = ContactTourRelation.objects.get_or_create(
                contact=contact,
                tour=tour,
                defaults={
                    'role': role,
                    'notes': notes,
                    'is_primary': is_primary
                }
            )

            if not created:
                relation.role = role
                relation.notes = notes
                relation.is_primary = is_primary
                relation.save()

            return Response({
                'message': 'Contacto añadido al tour exitosamente',
                'created': created
            })

        except Tour.DoesNotExist:
            return Response(
                {'error': 'Tour no encontrado'},
                status=status.HTTP_404_NOT_FOUND
            )
        except ContactRole.DoesNotExist:
            return Response(
                {'error': 'Rol no encontrado'},
                status=status.HTTP_404_NOT_FOUND
            )

    @action(detail=True, methods=['post'])
    def add_email(self, request, uuid=None):
        """
        Añade un email al contacto.

        Body:
            {
                "email": "email@example.com",
                "label": "work",
                "is_primary": false
            }
        """
        contact = self.get_object()

        serializer = ContactEmailSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = ContactEmail.objects.create(
            contact=contact,
            **serializer.validated_data
        )

        return Response(
            ContactEmailSerializer(email).data,
            status=status.HTTP_201_CREATED
        )

    @action(detail=True, methods=['post'])
    def add_phone(self, request, uuid=None):
        """
        Añade un teléfono al contacto.

        Body:
            {
                "phone": "+1234567890",
                "label": "mobile",
                "is_primary": false
            }
        """
        contact = self.get_object()

        serializer = ContactPhoneSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        phone = ContactPhone.objects.create(
            contact=contact,
            **serializer.validated_data
        )

        return Response(
            ContactPhoneSerializer(phone).data,
            status=status.HTTP_201_CREATED
        )

    @action(detail=False, methods=['get'])
    def favorites(self, request):
        """Lista contactos favoritos."""
        contacts = self.get_queryset().filter(is_favorite=True)
        serializer = ContactListSerializer(contacts, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def emergency(self, request):
        """Lista contactos de emergencia."""
        contacts = self.get_queryset().filter(is_emergency=True)
        serializer = ContactListSerializer(contacts, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def stats(self, request):
        """Obtiene estadísticas de contactos."""
        queryset = self.get_queryset()

        # Contactos por tipo
        contacts_by_type = {
            'Personas': queryset.filter(contact_type='person').count(),
            'Empresas': queryset.filter(contact_type='company').count(),
        }

        # Contactos por rol
        contacts_by_role = {}
        roles = ContactRole.objects.all()
        for role in roles:
            count = queryset.filter(role=role).count()
            if count > 0:
                contacts_by_role[role.name] = count

        # Contactos por país
        contacts_by_country = {}
        countries = queryset.values_list('country', flat=True).distinct()
        for country in countries:
            if country:
                count = queryset.filter(country=country).count()
                contacts_by_country[country] = count

        stats = {
            'total_contacts': queryset.count(),
            'contacts_by_type': contacts_by_type,
            'contacts_by_role': contacts_by_role,
            'contacts_by_country': contacts_by_country,
            'favorite_contacts': queryset.filter(is_favorite=True).count(),
            'emergency_contacts': queryset.filter(is_emergency=True).count(),
            'contacts_with_email': queryset.exclude(primary_email='').count(),
            'contacts_with_phone': queryset.exclude(primary_phone='').count(),
        }

        serializer = ContactStatsSerializer(stats)
        return Response(serializer.data)


class ContactRoleViewSet(BaseViewSet):
    """
    ViewSet para roles de contactos.

    Endpoints:
        - GET    /api/contacts/roles/            - Listar roles
        - POST   /api/contacts/roles/            - Crear rol
        - GET    /api/contacts/roles/{uuid}/     - Detalle de rol
        - PUT    /api/contacts/roles/{uuid}/     - Actualizar rol
        - DELETE /api/contacts/roles/{uuid}/     - Eliminar rol
    """

    queryset = ContactRole.objects.all()
    serializer_class = ContactRoleSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = 'uuid'

    def get_serializer_class(self):
        """Retorna el serializer apropiado."""
        if self.action == 'list':
            return ContactRoleListSerializer
        return ContactRoleSerializer


class ContactGroupViewSet(BaseViewSet):
    """
    ViewSet para grupos de contactos.

    Endpoints:
        - GET    /api/contacts/groups/           - Listar grupos
        - POST   /api/contacts/groups/           - Crear grupo
        - GET    /api/contacts/groups/{uuid}/    - Detalle de grupo
        - PUT    /api/contacts/groups/{uuid}/    - Actualizar grupo
        - DELETE /api/contacts/groups/{uuid}/    - Eliminar grupo
        - GET    /api/contacts/groups/{uuid}/contacts/ - Contactos del grupo
    """

    queryset = ContactGroup.objects.select_related('tour', 'created_by').all()
    permission_classes = [IsAuthenticated]
    lookup_field = 'uuid'

    def get_serializer_class(self):
        """Retorna el serializer apropiado."""
        if self.action == 'list':
            return ContactGroupListSerializer
        return ContactGroupSerializer

    def get_queryset(self):
        """Filtra grupos según permisos del usuario."""
        queryset = super().get_queryset()

        # Filtrar grupos globales o de tours donde el usuario es miembro
        if not self.request.user.is_staff:
            queryset = queryset.filter(
                Q(tour__isnull=True) |
                Q(tour__members__user=self.request.user) |
                Q(created_by=self.request.user)
            ).distinct()

        return queryset

    @action(detail=True, methods=['get'])
    def contacts(self, request, uuid=None):
        """Lista contactos en este grupo."""
        group = self.get_object()
        contacts = group.contacts.all()

        serializer = ContactListSerializer(contacts, many=True)
        return Response(serializer.data)
