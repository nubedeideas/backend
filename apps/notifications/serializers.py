"""
Serializers para el módulo de Notificaciones de Giras.
"""

from rest_framework import serializers
from apps.core.serializers import BaseModelSerializer
from .models import (
    Notification,
    NotificationTemplate,
    NotificationRecipient,
    NotificationRule
)


class NotificationTemplateSerializer(BaseModelSerializer):
    """
    Serializer para NotificationTemplate.
    """

    created_by_name = serializers.SerializerMethodField()

    class Meta:
        model = NotificationTemplate
        exclude = ['id', 'deleted_at', 'is_deleted']
        read_only_fields = ['uuid', 'created_at', 'updated_at', 'slug']

    def get_created_by_name(self, obj):
        """Retorna nombre del creador."""
        if obj.created_by:
            return obj.created_by.get_full_name()
        return None


class NotificationTemplateListSerializer(serializers.ModelSerializer):
    """
    Serializer simplificado de templates para listas.
    """

    class Meta:
        model = NotificationTemplate
        fields = [
            'uuid',
            'name',
            'slug',
            'notification_type',
            'channel',
            'is_active'
        ]


class NotificationRecipientSerializer(serializers.ModelSerializer):
    """
    Serializer para NotificationRecipient.
    """

    contact_uuid = serializers.UUIDField(source='contact.uuid', read_only=True)
    contact_name = serializers.SerializerMethodField()
    contact_email = serializers.SerializerMethodField()
    contact_phone = serializers.SerializerMethodField()
    recipient_display = serializers.SerializerMethodField()

    class Meta:
        model = NotificationRecipient
        fields = [
            'id',
            'contact',
            'contact_uuid',
            'contact_name',
            'contact_email',
            'contact_phone',
            'email',
            'phone',
            'status',
            'sent_at',
            'delivered_at',
            'read_at',
            'error_message',
            'recipient_display',
            'created_at'
        ]
        read_only_fields = ['id', 'created_at']

    def get_contact_name(self, obj):
        """Retorna nombre del contacto."""
        return obj.get_recipient_name()

    def get_contact_email(self, obj):
        """Retorna email efectivo del destinatario."""
        return obj.get_recipient_email()

    def get_contact_phone(self, obj):
        """Retorna teléfono efectivo del destinatario."""
        return obj.get_recipient_phone()

    def get_recipient_display(self, obj):
        """Retorna representación del destinatario."""
        return obj.get_recipient_identifier()


class NotificationSerializer(BaseModelSerializer):
    """
    Serializer completo para Notification.
    """

    # Relaciones anidadas
    template = NotificationTemplateListSerializer(read_only=True)
    recipients = NotificationRecipientSerializer(many=True, read_only=True)

    # Campos calculados
    sender_name = serializers.SerializerMethodField()
    tour_name = serializers.CharField(source='tour.name', read_only=True)
    event_title = serializers.CharField(source='event.title', read_only=True)
    recipient_count = serializers.SerializerMethodField()
    sent_count = serializers.SerializerMethodField()
    failed_count = serializers.SerializerMethodField()

    class Meta:
        model = Notification
        exclude = ['id', 'deleted_at', 'is_deleted']
        read_only_fields = ['uuid', 'created_at', 'updated_at', 'sent_at']

    def get_sender_name(self, obj):
        """Retorna nombre del enviador."""
        if obj.sender:
            return obj.sender.get_full_name()
        return None

    def get_recipient_count(self, obj):
        """Retorna total de destinatarios."""
        return obj.get_recipient_count()

    def get_sent_count(self, obj):
        """Retorna destinatarios enviados."""
        return obj.get_sent_count()

    def get_failed_count(self, obj):
        """Retorna destinatarios fallidos."""
        return obj.get_failed_count()


class NotificationListSerializer(serializers.ModelSerializer):
    """
    Serializer simplificado de notificaciones para listas.
    """

    sender_name = serializers.SerializerMethodField()
    recipient_count = serializers.SerializerMethodField()

    class Meta:
        model = Notification
        fields = [
            'uuid',
            'title',
            'notification_type',
            'channel',
            'priority',
            'status',
            'sender_name',
            'recipient_count',
            'scheduled_for',
            'sent_at',
            'created_at'
        ]

    def get_sender_name(self, obj):
        """Retorna nombre del enviador."""
        if obj.sender:
            return obj.sender.get_full_name()
        return None

    def get_recipient_count(self, obj):
        """Retorna total de destinatarios."""
        return obj.recipients.count()


class NotificationCreateSerializer(serializers.ModelSerializer):
    """
    Serializer para crear notificaciones.

    Permite especificar destinatarios como:
    - recipient_contacts: Lista de UUIDs de Contacts
    - recipient_emails: Lista de emails directos (sin Contact)
    - recipient_phones: Lista de teléfonos directos (sin Contact)
    """

    recipient_contacts = serializers.ListField(
        child=serializers.UUIDField(),
        write_only=True,
        required=False,
        help_text='Lista de UUIDs de Contacts destinatarios'
    )

    recipient_emails = serializers.ListField(
        child=serializers.EmailField(),
        write_only=True,
        required=False,
        help_text='Lista de emails destinatarios directos'
    )

    recipient_phones = serializers.ListField(
        child=serializers.CharField(max_length=50),
        write_only=True,
        required=False,
        help_text='Lista de teléfonos destinatarios directos (para SMS)'
    )

    class Meta:
        model = Notification
        fields = [
            'title',
            'message',
            'notification_type',
            'channel',
            'priority',
            'status',
            'tour',
            'event',
            'activity',
            'template',
            'scheduled_for',
            'metadata',
            'recipient_contacts',
            'recipient_emails',
            'recipient_phones'
        ]

    def validate(self, attrs):
        """Validación adicional."""
        # Validar que tenga al menos un destinatario
        has_recipients = (
            attrs.get('recipient_contacts') or
            attrs.get('recipient_emails') or
            attrs.get('recipient_phones')
        )

        if not has_recipients:
            raise serializers.ValidationError(
                'Debe especificar al menos un destinatario (contacts, emails o phones)'
            )

        # Validar canal vs destinatarios
        channel = attrs.get('channel')
        if channel == 'email' and not (attrs.get('recipient_contacts') or attrs.get('recipient_emails')):
            raise serializers.ValidationError({
                'recipient_emails': 'Se requieren destinatarios de email para canal email'
            })

        if channel == 'sms' and not (attrs.get('recipient_contacts') or attrs.get('recipient_phones')):
            raise serializers.ValidationError({
                'recipient_phones': 'Se requieren números de teléfono para canal SMS'
            })

        return attrs


class NotificationRuleSerializer(BaseModelSerializer):
    """
    Serializer para NotificationRule.
    """

    template_name = serializers.CharField(source='template.name', read_only=True)
    tour_name = serializers.CharField(source='tour.name', read_only=True)
    created_by_name = serializers.SerializerMethodField()

    class Meta:
        model = NotificationRule
        exclude = ['id', 'deleted_at', 'is_deleted']
        read_only_fields = ['uuid', 'created_at', 'updated_at']

    def get_created_by_name(self, obj):
        """Retorna nombre del creador."""
        if obj.created_by:
            return obj.created_by.get_full_name()
        return None


class NotificationRuleListSerializer(serializers.ModelSerializer):
    """
    Serializer simplificado de reglas para listas.
    """

    template_name = serializers.CharField(source='template.name', read_only=True)

    class Meta:
        model = NotificationRule
        fields = [
            'uuid',
            'name',
            'trigger',
            'template_name',
            'recipients_type',
            'is_active',
            'created_at'
        ]


class NotificationStatsSerializer(serializers.Serializer):
    """
    Serializer para estadísticas de notificaciones.
    """

    total_notifications = serializers.IntegerField()
    notifications_by_status = serializers.DictField()
    notifications_by_type = serializers.DictField()
    notifications_by_channel = serializers.DictField()
    total_recipients = serializers.IntegerField()
    sent_recipients = serializers.IntegerField()
    failed_recipients = serializers.IntegerField()
    delivery_rate = serializers.FloatField()


# =============================================================================
# SERIALIZERS PARA GESTIÓN DE CONTACTS EN NOTIFICACIONES
# =============================================================================

class AddContactsSerializer(serializers.Serializer):
    """
    Serializer para añadir Contacts a una Notificación.
    """

    contact_uuids = serializers.ListField(
        child=serializers.UUIDField(),
        required=True,
        min_length=1,
        help_text='Lista de UUIDs de Contacts a añadir'
    )
    email_override = serializers.EmailField(
        required=False,
        allow_blank=True,
        help_text='Email override para todos los contacts (opcional)'
    )
    phone_override = serializers.CharField(
        max_length=50,
        required=False,
        allow_blank=True,
        help_text='Teléfono override para todos los contacts (opcional)'
    )


class RemoveContactsSerializer(serializers.Serializer):
    """
    Serializer para eliminar Contacts de una Notificación.
    """

    contact_uuids = serializers.ListField(
        child=serializers.UUIDField(),
        required=True,
        min_length=1,
        help_text='Lista de UUIDs de Contacts a eliminar'
    )


class AddDirectRecipientsSerializer(serializers.Serializer):
    """
    Serializer para añadir destinatarios directos (sin Contact).
    """

    emails = serializers.ListField(
        child=serializers.EmailField(),
        required=False,
        default=list,
        help_text='Lista de emails a añadir'
    )
    phones = serializers.ListField(
        child=serializers.CharField(max_length=50),
        required=False,
        default=list,
        help_text='Lista de teléfonos a añadir'
    )

    def validate(self, attrs):
        """Valida que se proporcione al menos un destinatario."""
        if not attrs.get('emails') and not attrs.get('phones'):
            raise serializers.ValidationError(
                'Debe proporcionar al menos un email o teléfono'
            )
        return attrs


class ContactsOperationResultSerializer(serializers.Serializer):
    """
    Serializer para resultados de operaciones con contacts.
    """

    added = serializers.ListField(
        child=serializers.CharField(),
        required=False
    )
    removed = serializers.ListField(
        child=serializers.CharField(),
        required=False
    )
    skipped = serializers.ListField(
        child=serializers.CharField(),
        required=False
    )
    not_found = serializers.ListField(
        child=serializers.CharField(),
        required=False
    )
    cannot_remove = serializers.ListField(
        child=serializers.DictField(),
        required=False
    )
    total_recipients = serializers.IntegerField()


class RecipientsSummarySerializer(serializers.Serializer):
    """
    Serializer para resumen de destinatarios de una notificación.
    """

    total = serializers.IntegerField()
    by_status = serializers.DictField(child=serializers.IntegerField())
    contacts = serializers.IntegerField()
    direct_emails = serializers.IntegerField()
    direct_phones = serializers.IntegerField()
