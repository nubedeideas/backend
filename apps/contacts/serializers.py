"""
Serializers para el módulo de Contactos de Giras.
"""

from rest_framework import serializers
from apps.core.serializers import BaseModelSerializer
from .models import (
    Contact,
    ContactRole,
    ContactGroup,
    ContactTourRelation,
    ContactEmail,
    ContactPhone,
    ContactSocialMedia
)


class ContactRoleSerializer(BaseModelSerializer):
    """
    Serializer para ContactRole.
    """

    class Meta:
        model = ContactRole
        exclude = ['id', 'deleted_at', 'is_deleted']
        read_only_fields = ['uuid', 'created_at', 'updated_at', 'slug']


class ContactRoleListSerializer(serializers.ModelSerializer):
    """
    Serializer simplificado de roles para listas.
    """

    class Meta:
        model = ContactRole
        fields = ['uuid', 'name', 'slug', 'icon', 'color']


class ContactGroupSerializer(BaseModelSerializer):
    """
    Serializer para ContactGroup.
    """

    tour_name = serializers.CharField(source='tour.name', read_only=True)
    created_by_name = serializers.SerializerMethodField()
    contact_count = serializers.SerializerMethodField()

    class Meta:
        model = ContactGroup
        exclude = ['id', 'deleted_at', 'is_deleted']
        read_only_fields = ['uuid', 'created_at', 'updated_at', 'slug']

    def get_created_by_name(self, obj):
        """Retorna nombre del creador."""
        if obj.created_by:
            return obj.created_by.get_full_name()
        return None

    def get_contact_count(self, obj):
        """Retorna número de contactos en el grupo."""
        return obj.contacts.count()


class ContactGroupListSerializer(serializers.ModelSerializer):
    """
    Serializer simplificado de grupos para listas.
    """

    class Meta:
        model = ContactGroup
        fields = ['uuid', 'name', 'slug', 'color']


class ContactEmailSerializer(serializers.ModelSerializer):
    """
    Serializer para ContactEmail.
    """

    class Meta:
        model = ContactEmail
        fields = ['id', 'email', 'label', 'is_primary', 'created_at']
        read_only_fields = ['id', 'created_at']


class ContactPhoneSerializer(serializers.ModelSerializer):
    """
    Serializer para ContactPhone.
    """

    class Meta:
        model = ContactPhone
        fields = ['id', 'phone', 'label', 'is_primary', 'created_at']
        read_only_fields = ['id', 'created_at']


class ContactSocialMediaSerializer(serializers.ModelSerializer):
    """
    Serializer para ContactSocialMedia.
    """

    class Meta:
        model = ContactSocialMedia
        fields = ['id', 'platform', 'username', 'url', 'created_at']
        read_only_fields = ['id', 'created_at']


class ContactTourRelationSerializer(serializers.ModelSerializer):
    """
    Serializer para ContactTourRelation.
    """

    tour_name = serializers.CharField(source='tour.name', read_only=True)
    role_name = serializers.CharField(source='role.name', read_only=True)

    class Meta:
        model = ContactTourRelation
        fields = [
            'tour',
            'tour_name',
            'role',
            'role_name',
            'notes',
            'is_primary',
            'created_at'
        ]
        read_only_fields = ['created_at']


class ContactSerializer(BaseModelSerializer):
    """
    Serializer completo para Contact.
    """

    # Relaciones anidadas
    role = ContactRoleListSerializer(read_only=True)
    groups = ContactGroupListSerializer(many=True, read_only=True)
    emails = ContactEmailSerializer(many=True, read_only=True)
    phones = ContactPhoneSerializer(many=True, read_only=True)
    social_media = ContactSocialMediaSerializer(many=True, read_only=True)
    tour_relations = ContactTourRelationSerializer(many=True, read_only=True)

    # IDs para escritura
    role_id = serializers.UUIDField(write_only=True, source='role.uuid', required=False)
    group_ids = serializers.ListField(
        child=serializers.UUIDField(),
        write_only=True,
        required=False
    )

    # Campos calculados
    full_name = serializers.SerializerMethodField()
    display_name = serializers.SerializerMethodField()
    full_address = serializers.SerializerMethodField()
    created_by_name = serializers.SerializerMethodField()

    class Meta:
        model = Contact
        exclude = ['id', 'deleted_at', 'is_deleted', 'tours']
        read_only_fields = ['uuid', 'created_at', 'updated_at']

    def get_full_name(self, obj):
        """Retorna nombre completo."""
        return obj.get_full_name()

    def get_display_name(self, obj):
        """Retorna nombre para mostrar."""
        return obj.get_display_name()

    def get_full_address(self, obj):
        """Retorna dirección completa."""
        return obj.get_full_address()

    def get_created_by_name(self, obj):
        """Retorna nombre del creador."""
        if obj.created_by:
            return obj.created_by.get_full_name()
        return None

    def create(self, validated_data):
        """Crea contacto resolviendo UUIDs."""
        # Resolver role UUID
        role_uuid = validated_data.pop('role', {}).get('uuid')
        if role_uuid:
            validated_data['role'] = ContactRole.objects.get(uuid=role_uuid)

        # Extraer group IDs
        group_ids = validated_data.pop('group_ids', [])

        # Crear contacto
        contact = Contact.objects.create(**validated_data)

        # Asociar grupos
        if group_ids:
            groups = ContactGroup.objects.filter(uuid__in=group_ids)
            contact.groups.set(groups)

        return contact

    def update(self, instance, validated_data):
        """Actualiza contacto resolviendo UUIDs."""
        # Resolver role UUID si se proporcionó
        if 'role' in validated_data:
            role_uuid = validated_data.pop('role', {}).get('uuid')
            if role_uuid:
                validated_data['role'] = ContactRole.objects.get(uuid=role_uuid)

        # Actualizar grupos si se proporcionaron
        group_ids = validated_data.pop('group_ids', None)
        if group_ids is not None:
            groups = ContactGroup.objects.filter(uuid__in=group_ids)
            instance.groups.set(groups)

        return super().update(instance, validated_data)


class ContactListSerializer(serializers.ModelSerializer):
    """
    Serializer simplificado de contactos para listas.
    """

    full_name = serializers.SerializerMethodField()
    role_name = serializers.CharField(source='role.name', read_only=True)
    primary_contact = serializers.SerializerMethodField()

    class Meta:
        model = Contact
        fields = [
            'uuid',
            'contact_type',
            'full_name',
            'company_name',
            'job_title',
            'role_name',
            'primary_contact',
            'is_favorite',
            'is_emergency',
            'created_at'
        ]

    def get_full_name(self, obj):
        """Retorna nombre completo."""
        return obj.get_full_name()

    def get_primary_contact(self, obj):
        """Retorna email o teléfono principal."""
        return {
            'email': obj.primary_email,
            'phone': obj.primary_phone
        }


class ContactCreateSerializer(serializers.ModelSerializer):
    """
    Serializer para crear contactos.
    """

    class Meta:
        model = Contact
        fields = [
            'contact_type',
            'first_name',
            'last_name',
            'company_name',
            'job_title',
            'role',
            'primary_email',
            'primary_phone',
            'website',
            'address',
            'city',
            'state',
            'country',
            'postal_code',
            'notes',
            'is_favorite',
            'is_emergency'
        ]

    def validate(self, attrs):
        """Validación adicional."""
        contact_type = attrs.get('contact_type')

        if contact_type == 'person':
            if not attrs.get('first_name') and not attrs.get('last_name'):
                raise serializers.ValidationError({
                    'first_name': 'Nombre o apellido requerido para personas'
                })
        elif contact_type == 'company':
            if not attrs.get('company_name'):
                raise serializers.ValidationError({
                    'company_name': 'Nombre de empresa requerido para empresas'
                })

        return attrs


class ContactWithDetailsSerializer(BaseModelSerializer):
    """
    Serializer de contacto con emails, teléfonos y redes sociales.

    Para creación/actualización en batch.
    """

    role_id = serializers.UUIDField(write_only=True, source='role.uuid', required=False)
    group_ids = serializers.ListField(
        child=serializers.UUIDField(),
        write_only=True,
        required=False
    )

    emails = ContactEmailSerializer(many=True, required=False)
    phones = ContactPhoneSerializer(many=True, required=False)
    social_media = ContactSocialMediaSerializer(many=True, required=False)

    class Meta:
        model = Contact
        exclude = ['id', 'deleted_at', 'is_deleted', 'tours']

    def create(self, validated_data):
        """Crea contacto con todos los detalles."""
        emails_data = validated_data.pop('emails', [])
        phones_data = validated_data.pop('phones', [])
        social_media_data = validated_data.pop('social_media', [])

        # Resolver role
        role_uuid = validated_data.pop('role', {}).get('uuid')
        if role_uuid:
            validated_data['role'] = ContactRole.objects.get(uuid=role_uuid)

        # Grupos
        group_ids = validated_data.pop('group_ids', [])

        # Crear contacto
        contact = Contact.objects.create(**validated_data)

        # Asociar grupos
        if group_ids:
            groups = ContactGroup.objects.filter(uuid__in=group_ids)
            contact.groups.set(groups)

        # Crear emails
        for email_data in emails_data:
            ContactEmail.objects.create(contact=contact, **email_data)

        # Crear teléfonos
        for phone_data in phones_data:
            ContactPhone.objects.create(contact=contact, **phone_data)

        # Crear redes sociales
        for social_data in social_media_data:
            ContactSocialMedia.objects.create(contact=contact, **social_data)

        return contact


class ContactStatsSerializer(serializers.Serializer):
    """
    Serializer para estadísticas de contactos.
    """

    total_contacts = serializers.IntegerField()
    contacts_by_type = serializers.DictField()
    contacts_by_role = serializers.DictField()
    contacts_by_country = serializers.DictField()
    favorite_contacts = serializers.IntegerField()
    emergency_contacts = serializers.IntegerField()
    contacts_with_email = serializers.IntegerField()
    contacts_with_phone = serializers.IntegerField()
