"""
Modelos para el módulo de Mensajería de Giras.

Gestiona conversaciones, mensajes y comunicación en tiempo real.
"""

from django.db import models
from django.utils import timezone
from apps.core.models import BaseModel, TimeStampedModel
import uuid as uuid_lib


class Conversation(BaseModel):
    """
    Conversación (chat) entre usuarios.

    Puede ser directa (1:1) o grupal (múltiples participantes).

    Atributos:
        conversation_type: Tipo de conversación
        title: Título de la conversación (opcional para directas)
        description: Descripción del grupo
        avatar_url: URL del avatar del grupo
        is_archived: Si está archivada
        last_message_at: Última actividad
        tour: Tour relacionado (opcional)
    """

    CONVERSATION_TYPES = [
        ('direct', 'Directa (1:1)'),
        ('group', 'Grupo'),
        ('channel', 'Canal (solo lectura para miembros)'),
    ]

    # Tipo de conversación
    conversation_type = models.CharField(
        max_length=20,
        choices=CONVERSATION_TYPES,
        default='direct',
        verbose_name='Tipo de Conversación'
    )

    # Información de grupo (opcional)
    title = models.CharField(
        max_length=255,
        blank=True,
        verbose_name='Título',
        help_text='Título de la conversación (opcional para directas)'
    )

    description = models.TextField(
        blank=True,
        verbose_name='Descripción',
        help_text='Descripción del grupo o canal'
    )

    avatar_url = models.URLField(
        blank=True,
        verbose_name='Avatar',
        help_text='URL del avatar del grupo'
    )

    # Estado
    is_archived = models.BooleanField(
        default=False,
        verbose_name='Archivada',
        help_text='Si la conversación está archivada'
    )

    # Última actividad
    last_message_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Último Mensaje',
        help_text='Fecha del último mensaje',
        db_index=True
    )

    # Relaciones
    tour = models.ForeignKey(
        'tours.Tour',
        on_delete=models.CASCADE,
        related_name='conversations',
        null=True,
        blank=True,
        verbose_name='Tour',
        help_text='Tour relacionado (opcional)'
    )

    created_by = models.ForeignKey(
        'authentication.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_conversations',
        verbose_name='Creado por'
    )

    class Meta:
        db_table = 'conversations'
        verbose_name = 'Conversación'
        verbose_name_plural = 'Conversaciones'
        ordering = ['-last_message_at', '-created_at']
        indexes = [
            models.Index(fields=['conversation_type', 'tour']),
            models.Index(fields=['last_message_at']),
        ]

    def __str__(self):
        if self.title:
            return f"{self.title} ({self.get_conversation_type_display()})"
        return f"Conversación {self.uuid}"

    def get_title_for_user(self, user):
        """
        Obtiene el título de la conversación para un usuario específico.
        En conversaciones directas, muestra el nombre del otro participante.

        Args:
            user: Usuario para quien se obtiene el título

        Returns:
            str: Título de la conversación
        """
        if self.title:
            return self.title

        if self.conversation_type == 'direct':
            # Buscar el otro participante
            other_member = self.members.exclude(user=user).first()
            if other_member:
                return other_member.user.get_full_name()

        return "Sin título"

    def get_member_count(self):
        """Retorna número de miembros."""
        return self.members.count()

    def get_unread_count_for_user(self, user):
        """
        Obtiene el número de mensajes no leídos para un usuario.

        Args:
            user: Usuario

        Returns:
            int: Número de mensajes no leídos
        """
        member = self.members.filter(user=user).first()
        if not member:
            return 0

        # Contar mensajes posteriores al último leído
        unread = self.messages.filter(
            created_at__gt=member.last_read_at if member.last_read_at else timezone.datetime.min
        ).exclude(
            sender=user
        ).count()

        return unread

    def add_member(self, user, role='member', added_by=None):
        """
        Agrega un miembro a la conversación.

        Args:
            user: Usuario a agregar
            role: Rol del miembro
            added_by: Usuario que lo agregó

        Returns:
            ConversationMember: Miembro creado
        """
        member, created = ConversationMember.objects.get_or_create(
            conversation=self,
            user=user,
            defaults={
                'role': role,
                'added_by': added_by,
            }
        )

        return member

    def remove_member(self, user):
        """Elimina un miembro de la conversación."""
        self.members.filter(user=user).delete()

    def mark_as_read_for_user(self, user):
        """
        Marca todos los mensajes como leídos para un usuario.

        Args:
            user: Usuario
        """
        member = self.members.filter(user=user).first()
        if member:
            member.last_read_at = timezone.now()
            member.save(update_fields=['last_read_at'])


class ConversationMember(TimeStampedModel):
    """
    Miembro de una conversación.

    Representa la participación de un usuario en una conversación.

    Atributos:
        conversation: Conversación
        user: Usuario miembro
        role: Rol en la conversación
        is_muted: Si tiene notificaciones silenciadas
        is_pinned: Si está fijada
        last_read_at: Última vez que leyó mensajes
        added_by: Usuario que lo agregó
    """

    ROLE_CHOICES = [
        ('admin', 'Administrador'),
        ('moderator', 'Moderador'),
        ('member', 'Miembro'),
    ]

    conversation = models.ForeignKey(
        Conversation,
        on_delete=models.CASCADE,
        related_name='members',
        verbose_name='Conversación'
    )

    user = models.ForeignKey(
        'authentication.User',
        on_delete=models.CASCADE,
        related_name='conversation_memberships',
        verbose_name='Usuario'
    )

    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default='member',
        verbose_name='Rol'
    )

    # Configuración del usuario
    is_muted = models.BooleanField(
        default=False,
        verbose_name='Silenciada',
        help_text='Si las notificaciones están silenciadas'
    )

    is_pinned = models.BooleanField(
        default=False,
        verbose_name='Fijada',
        help_text='Si la conversación está fijada'
    )

    # Lectura
    last_read_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Última Lectura',
        help_text='Última vez que leyó mensajes'
    )

    # Metadata
    added_by = models.ForeignKey(
        'authentication.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='added_conversation_members',
        verbose_name='Agregado por'
    )

    class Meta:
        db_table = 'conversation_members'
        verbose_name = 'Miembro de Conversación'
        verbose_name_plural = 'Miembros de Conversaciones'
        ordering = ['-created_at']
        unique_together = [['conversation', 'user']]

    def __str__(self):
        return f"{self.user.get_full_name()} en {self.conversation}"

    def get_unread_count(self):
        """Retorna número de mensajes no leídos."""
        if not self.last_read_at:
            return self.conversation.messages.exclude(sender=self.user).count()

        return self.conversation.messages.filter(
            created_at__gt=self.last_read_at
        ).exclude(
            sender=self.user
        ).count()


class Message(BaseModel):
    """
    Mensaje en una conversación.

    Atributos:
        conversation: Conversación
        sender: Usuario que envió el mensaje
        content: Contenido del mensaje
        message_type: Tipo de mensaje
        parent_message: Mensaje padre (para hilos)
        is_edited: Si fue editado
        edited_at: Fecha de edición
        is_deleted: Si fue eliminado (soft delete)
    """

    MESSAGE_TYPES = [
        ('text', 'Texto'),
        ('image', 'Imagen'),
        ('video', 'Video'),
        ('audio', 'Audio'),
        ('file', 'Archivo'),
        ('location', 'Ubicación'),
        ('system', 'Sistema'),
    ]

    conversation = models.ForeignKey(
        Conversation,
        on_delete=models.CASCADE,
        related_name='messages',
        verbose_name='Conversación'
    )

    sender = models.ForeignKey(
        'authentication.User',
        on_delete=models.CASCADE,
        related_name='sent_messages',
        verbose_name='Remitente'
    )

    content = models.TextField(
        verbose_name='Contenido',
        help_text='Contenido del mensaje'
    )

    message_type = models.CharField(
        max_length=20,
        choices=MESSAGE_TYPES,
        default='text',
        verbose_name='Tipo de Mensaje'
    )

    # Hilos (threading)
    parent_message = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='replies',
        verbose_name='Mensaje Padre',
        help_text='Mensaje al que responde'
    )

    # Metadata
    metadata = models.JSONField(
        default=dict,
        blank=True,
        verbose_name='Metadata',
        help_text='Datos adicionales (ubicación, duración de audio, etc.)'
    )

    # Edición
    is_edited = models.BooleanField(
        default=False,
        verbose_name='Editado',
        help_text='Si el mensaje fue editado'
    )

    edited_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Editado en'
    )

    class Meta:
        db_table = 'messages'
        verbose_name = 'Mensaje'
        verbose_name_plural = 'Mensajes'
        ordering = ['created_at']
        indexes = [
            models.Index(fields=['conversation', 'created_at']),
            models.Index(fields=['sender', 'created_at']),
        ]

    def __str__(self):
        preview = self.content[:50] if self.content else '[Sin contenido]'
        return f"{self.sender.get_full_name()}: {preview}..."

    def save(self, *args, **kwargs):
        """Override save para actualizar la conversación."""
        is_new = self._state.adding

        super().save(*args, **kwargs)

        # Actualizar última actividad de la conversación
        if is_new:
            self.conversation.last_message_at = self.created_at
            self.conversation.save(update_fields=['last_message_at'])

    def mark_as_edited(self):
        """Marca el mensaje como editado."""
        self.is_edited = True
        self.edited_at = timezone.now()
        self.save(update_fields=['is_edited', 'edited_at'])

    def get_reply_count(self):
        """Retorna número de respuestas."""
        return self.replies.count()

    def get_reaction_counts(self):
        """
        Retorna conteo de reacciones agrupadas por emoji.

        Returns:
            dict: {emoji: count}
        """
        from django.db.models import Count

        reactions = self.reactions.values('emoji').annotate(
            count=Count('id')
        )

        return {r['emoji']: r['count'] for r in reactions}


class MessageAttachment(TimeStampedModel):
    """
    Archivo adjunto a un mensaje.

    Atributos:
        message: Mensaje
        file_url: URL del archivo
        file_name: Nombre del archivo
        file_type: Tipo de archivo
        file_size: Tamaño del archivo
        thumbnail_url: URL del thumbnail (para imágenes/videos)
    """

    FILE_TYPES = [
        ('image', 'Imagen'),
        ('video', 'Video'),
        ('audio', 'Audio'),
        ('document', 'Documento'),
        ('other', 'Otro'),
    ]

    message = models.ForeignKey(
        Message,
        on_delete=models.CASCADE,
        related_name='attachments',
        verbose_name='Mensaje'
    )

    file_url = models.URLField(
        verbose_name='URL del Archivo',
        help_text='URL del archivo adjunto'
    )

    file_name = models.CharField(
        max_length=255,
        verbose_name='Nombre del Archivo'
    )

    file_type = models.CharField(
        max_length=20,
        choices=FILE_TYPES,
        default='other',
        verbose_name='Tipo de Archivo'
    )

    file_size = models.PositiveIntegerField(
        null=True,
        blank=True,
        verbose_name='Tamaño del Archivo',
        help_text='Tamaño en bytes'
    )

    thumbnail_url = models.URLField(
        blank=True,
        verbose_name='URL del Thumbnail',
        help_text='URL del thumbnail (para imágenes/videos)'
    )

    # Metadata
    metadata = models.JSONField(
        default=dict,
        blank=True,
        verbose_name='Metadata',
        help_text='Datos adicionales (dimensiones, duración, etc.)'
    )

    class Meta:
        db_table = 'message_attachments'
        verbose_name = 'Adjunto de Mensaje'
        verbose_name_plural = 'Adjuntos de Mensajes'
        ordering = ['created_at']

    def __str__(self):
        return f"{self.file_name} ({self.get_file_type_display()})"

    def get_file_size_mb(self):
        """Retorna tamaño en MB."""
        if self.file_size:
            return round(self.file_size / (1024 * 1024), 2)
        return None


class MessageReaction(TimeStampedModel):
    """
    Reacción (emoji) a un mensaje.

    Atributos:
        message: Mensaje
        user: Usuario que reaccionó
        emoji: Emoji de la reacción
    """

    message = models.ForeignKey(
        Message,
        on_delete=models.CASCADE,
        related_name='reactions',
        verbose_name='Mensaje'
    )

    user = models.ForeignKey(
        'authentication.User',
        on_delete=models.CASCADE,
        related_name='message_reactions',
        verbose_name='Usuario'
    )

    emoji = models.CharField(
        max_length=10,
        verbose_name='Emoji',
        help_text='Emoji de la reacción'
    )

    class Meta:
        db_table = 'message_reactions'
        verbose_name = 'Reacción a Mensaje'
        verbose_name_plural = 'Reacciones a Mensajes'
        ordering = ['-created_at']
        unique_together = [['message', 'user', 'emoji']]

    def __str__(self):
        return f"{self.user.get_full_name()} reaccionó {self.emoji} a mensaje"


class MessageReadReceipt(TimeStampedModel):
    """
    Recibo de lectura de un mensaje.

    Indica cuándo un usuario leyó un mensaje específico.

    Atributos:
        message: Mensaje
        user: Usuario que leyó
        read_at: Fecha de lectura
    """

    message = models.ForeignKey(
        Message,
        on_delete=models.CASCADE,
        related_name='read_receipts',
        verbose_name='Mensaje'
    )

    user = models.ForeignKey(
        'authentication.User',
        on_delete=models.CASCADE,
        related_name='message_read_receipts',
        verbose_name='Usuario'
    )

    read_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Leído en'
    )

    class Meta:
        db_table = 'message_read_receipts'
        verbose_name = 'Recibo de Lectura'
        verbose_name_plural = 'Recibos de Lectura'
        ordering = ['-read_at']
        unique_together = [['message', 'user']]

    def __str__(self):
        return f"{self.user.get_full_name()} leyó mensaje {self.message.id}"


class TypingIndicator(models.Model):
    """
    Indicador de escritura en tiempo real.

    Tabla temporal para WebSocket, se limpia periódicamente.

    Atributos:
        conversation: Conversación
        user: Usuario que está escribiendo
        started_at: Cuándo empezó a escribir
    """

    conversation = models.ForeignKey(
        Conversation,
        on_delete=models.CASCADE,
        related_name='typing_indicators',
        verbose_name='Conversación'
    )

    user = models.ForeignKey(
        'authentication.User',
        on_delete=models.CASCADE,
        related_name='typing_indicators',
        verbose_name='Usuario'
    )

    started_at = models.DateTimeField(
        auto_now=True,
        verbose_name='Empezó a escribir'
    )

    class Meta:
        db_table = 'typing_indicators'
        verbose_name = 'Indicador de Escritura'
        verbose_name_plural = 'Indicadores de Escritura'
        unique_together = [['conversation', 'user']]

    def __str__(self):
        return f"{self.user.get_full_name()} escribiendo en {self.conversation}"

    def is_recent(self, seconds=10):
        """
        Verifica si el indicador es reciente.

        Args:
            seconds: Segundos de antigüedad máxima

        Returns:
            bool: Si es reciente
        """
        from datetime import timedelta
        threshold = timezone.now() - timedelta(seconds=seconds)
        return self.started_at >= threshold
