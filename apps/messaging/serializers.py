"""
Serializers para el módulo de Mensajería de Giras.
"""

from rest_framework import serializers
from apps.core.serializers import BaseModelSerializer
from .models import (
    Conversation,
    ConversationMember,
    Message,
    MessageAttachment,
    MessageReaction,
    MessageReadReceipt,
    TypingIndicator,
)


class ConversationMemberSerializer(serializers.ModelSerializer):
    """
    Serializer para miembros de conversación.
    """

    user_name = serializers.SerializerMethodField()
    user_email = serializers.CharField(source='user.email', read_only=True)
    user_avatar = serializers.SerializerMethodField()
    unread_count = serializers.SerializerMethodField()

    class Meta:
        model = ConversationMember
        fields = [
            'id',
            'user',
            'user_name',
            'user_email',
            'user_avatar',
            'role',
            'is_muted',
            'is_pinned',
            'last_read_at',
            'unread_count',
            'created_at',
        ]
        read_only_fields = ['id', 'created_at']

    def get_user_name(self, obj):
        """Retorna nombre del usuario."""
        return obj.user.get_full_name()

    def get_user_avatar(self, obj):
        """Retorna avatar del usuario."""
        # TODO: Implementar sistema de avatares
        return None

    def get_unread_count(self, obj):
        """Retorna mensajes no leídos."""
        return obj.get_unread_count()


class ConversationListSerializer(serializers.ModelSerializer):
    """
    Serializer simplificado para listas de conversaciones.
    """

    title = serializers.SerializerMethodField()
    member_count = serializers.SerializerMethodField()
    unread_count = serializers.SerializerMethodField()
    last_message_preview = serializers.SerializerMethodField()
    last_message_sender = serializers.SerializerMethodField()

    class Meta:
        model = Conversation
        fields = [
            'uuid',
            'conversation_type',
            'title',
            'avatar_url',
            'member_count',
            'unread_count',
            'last_message_at',
            'last_message_preview',
            'last_message_sender',
            'is_archived',
            'created_at',
        ]

    def get_title(self, obj):
        """Retorna título para el usuario actual."""
        request = self.context.get('request')
        if request and request.user:
            return obj.get_title_for_user(request.user)
        return obj.title or "Sin título"

    def get_member_count(self, obj):
        """Retorna número de miembros."""
        return obj.get_member_count()

    def get_unread_count(self, obj):
        """Retorna mensajes no leídos para el usuario actual."""
        request = self.context.get('request')
        if request and request.user:
            return obj.get_unread_count_for_user(request.user)
        return 0

    def get_last_message_preview(self, obj):
        """Retorna preview del último mensaje."""
        last_message = obj.messages.order_by('-created_at').first()
        if last_message:
            preview = last_message.content[:100] if last_message.content else '[Sin contenido]'
            return preview
        return None

    def get_last_message_sender(self, obj):
        """Retorna nombre del remitente del último mensaje."""
        last_message = obj.messages.order_by('-created_at').first()
        if last_message:
            return last_message.sender.get_full_name()
        return None


class ConversationSerializer(BaseModelSerializer):
    """
    Serializer completo para conversaciones.
    """

    title = serializers.SerializerMethodField()
    members = ConversationMemberSerializer(many=True, read_only=True)
    member_count = serializers.SerializerMethodField()
    unread_count = serializers.SerializerMethodField()
    tour_name = serializers.CharField(source='tour.name', read_only=True)
    created_by_name = serializers.SerializerMethodField()

    class Meta:
        model = Conversation
        exclude = ['id', 'deleted_at', 'is_deleted']
        read_only_fields = [
            'uuid',
            'last_message_at',
            'created_at',
            'updated_at',
        ]

    def get_title(self, obj):
        """Retorna título para el usuario actual."""
        request = self.context.get('request')
        if request and request.user:
            return obj.get_title_for_user(request.user)
        return obj.title or "Sin título"

    def get_member_count(self, obj):
        """Retorna número de miembros."""
        return obj.get_member_count()

    def get_unread_count(self, obj):
        """Retorna mensajes no leídos."""
        request = self.context.get('request')
        if request and request.user:
            return obj.get_unread_count_for_user(request.user)
        return 0

    def get_created_by_name(self, obj):
        """Retorna nombre del creador."""
        if obj.created_by:
            return obj.created_by.get_full_name()
        return None


class ConversationCreateSerializer(serializers.ModelSerializer):
    """
    Serializer para crear conversaciones.
    """

    member_ids = serializers.ListField(
        child=serializers.UUIDField(),
        write_only=True,
        required=True,
        help_text='Lista de UUIDs de usuarios a agregar'
    )

    class Meta:
        model = Conversation
        fields = [
            'conversation_type',
            'title',
            'description',
            'avatar_url',
            'tour',
            'member_ids',
        ]

    def validate_member_ids(self, value):
        """Validar que haya al menos un miembro."""
        if not value:
            raise serializers.ValidationError('Debe agregar al menos un miembro')

        if len(value) > 100:
            raise serializers.ValidationError('Máximo 100 miembros por conversación')

        return value

    def validate(self, attrs):
        """Validación adicional."""
        conversation_type = attrs.get('conversation_type')
        member_ids = attrs.get('member_ids', [])

        # Conversaciones directas deben tener exactamente 1 otro miembro
        if conversation_type == 'direct' and len(member_ids) != 1:
            raise serializers.ValidationError({
                'member_ids': 'Las conversaciones directas deben tener exactamente 1 miembro'
            })

        # Grupos deben tener al menos 2 miembros
        if conversation_type in ['group', 'channel'] and len(member_ids) < 2:
            raise serializers.ValidationError({
                'member_ids': 'Los grupos deben tener al menos 2 miembros'
            })

        return attrs


class MessageAttachmentSerializer(serializers.ModelSerializer):
    """
    Serializer para adjuntos de mensajes.
    """

    file_size_mb = serializers.SerializerMethodField()

    class Meta:
        model = MessageAttachment
        fields = [
            'id',
            'file_url',
            'file_name',
            'file_type',
            'file_size',
            'file_size_mb',
            'thumbnail_url',
            'metadata',
            'created_at',
        ]
        read_only_fields = ['id', 'created_at']

    def get_file_size_mb(self, obj):
        """Retorna tamaño en MB."""
        return obj.get_file_size_mb()


class MessageReactionSerializer(serializers.ModelSerializer):
    """
    Serializer para reacciones a mensajes.
    """

    user_name = serializers.SerializerMethodField()

    class Meta:
        model = MessageReaction
        fields = [
            'id',
            'user',
            'user_name',
            'emoji',
            'created_at',
        ]
        read_only_fields = ['id', 'created_at']

    def get_user_name(self, obj):
        """Retorna nombre del usuario."""
        return obj.user.get_full_name()


class MessageReadReceiptSerializer(serializers.ModelSerializer):
    """
    Serializer para recibos de lectura.
    """

    user_name = serializers.SerializerMethodField()

    class Meta:
        model = MessageReadReceipt
        fields = [
            'id',
            'user',
            'user_name',
            'read_at',
        ]
        read_only_fields = ['id', 'read_at']

    def get_user_name(self, obj):
        """Retorna nombre del usuario."""
        return obj.user.get_full_name()


class MessageSerializer(BaseModelSerializer):
    """
    Serializer completo para mensajes.
    """

    sender_name = serializers.SerializerMethodField()
    sender_avatar = serializers.SerializerMethodField()
    attachments = MessageAttachmentSerializer(many=True, read_only=True)
    reactions = MessageReactionSerializer(many=True, read_only=True)
    reaction_counts = serializers.SerializerMethodField()
    reply_count = serializers.SerializerMethodField()
    read_receipts = MessageReadReceiptSerializer(many=True, read_only=True)

    class Meta:
        model = Message
        exclude = ['id', 'deleted_at', 'is_deleted']
        read_only_fields = [
            'uuid',
            'sender',
            'is_edited',
            'edited_at',
            'created_at',
            'updated_at',
        ]

    def get_sender_name(self, obj):
        """Retorna nombre del remitente."""
        return obj.sender.get_full_name()

    def get_sender_avatar(self, obj):
        """Retorna avatar del remitente."""
        # TODO: Implementar sistema de avatares
        return None

    def get_reaction_counts(self, obj):
        """Retorna conteo de reacciones."""
        return obj.get_reaction_counts()

    def get_reply_count(self, obj):
        """Retorna número de respuestas."""
        return obj.get_reply_count()


class MessageListSerializer(serializers.ModelSerializer):
    """
    Serializer simplificado para listas de mensajes.
    """

    sender_name = serializers.SerializerMethodField()
    attachment_count = serializers.SerializerMethodField()
    reaction_count = serializers.SerializerMethodField()

    class Meta:
        model = Message
        fields = [
            'uuid',
            'conversation',
            'sender',
            'sender_name',
            'content',
            'message_type',
            'attachment_count',
            'reaction_count',
            'is_edited',
            'parent_message',
            'created_at',
        ]

    def get_sender_name(self, obj):
        """Retorna nombre del remitente."""
        return obj.sender.get_full_name()

    def get_attachment_count(self, obj):
        """Retorna número de adjuntos."""
        return obj.attachments.count()

    def get_reaction_count(self, obj):
        """Retorna número de reacciones."""
        return obj.reactions.count()


class MessageCreateSerializer(serializers.ModelSerializer):
    """
    Serializer para crear mensajes.
    """

    attachment_ids = serializers.ListField(
        child=serializers.IntegerField(),
        write_only=True,
        required=False,
        help_text='IDs de adjuntos pre-subidos'
    )

    class Meta:
        model = Message
        fields = [
            'conversation',
            'content',
            'message_type',
            'parent_message',
            'metadata',
            'attachment_ids',
        ]

    def validate_content(self, value):
        """Validar que el contenido no esté vacío."""
        if not value or not value.strip():
            raise serializers.ValidationError('El contenido no puede estar vacío')

        if len(value) > 10000:
            raise serializers.ValidationError('El contenido no puede exceder 10,000 caracteres')

        return value

    def validate(self, attrs):
        """Validación adicional."""
        conversation = attrs.get('conversation')
        request = self.context.get('request')

        # Verificar que el usuario sea miembro de la conversación
        if request and request.user:
            is_member = conversation.members.filter(user=request.user).exists()
            if not is_member:
                raise serializers.ValidationError({
                    'conversation': 'No eres miembro de esta conversación'
                })

        # Verificar permisos de escritura en canales
        if conversation.conversation_type == 'channel':
            member = conversation.members.filter(user=request.user).first()
            if member and member.role not in ['admin', 'moderator']:
                raise serializers.ValidationError({
                    'conversation': 'Solo administradores y moderadores pueden escribir en canales'
                })

        return attrs


class TypingIndicatorSerializer(serializers.ModelSerializer):
    """
    Serializer para indicadores de escritura.
    """

    user_name = serializers.SerializerMethodField()

    class Meta:
        model = TypingIndicator
        fields = [
            'conversation',
            'user',
            'user_name',
            'started_at',
        ]

    def get_user_name(self, obj):
        """Retorna nombre del usuario."""
        return obj.user.get_full_name()


class ConversationStatsSerializer(serializers.Serializer):
    """
    Serializer para estadísticas de conversaciones.
    """

    total_conversations = serializers.IntegerField()
    conversations_by_type = serializers.DictField()
    total_messages = serializers.IntegerField()
    messages_today = serializers.IntegerField()
    most_active_conversations = serializers.ListField()
    unread_total = serializers.IntegerField()
