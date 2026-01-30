"""
Modelos para el módulo de Notificaciones de Giras.

Gestiona notificaciones, templates y reglas de envío para comunicación
con miembros del equipo y contactos.
"""

from django.db import models
from django.core.validators import EmailValidator
from django.utils import timezone
from apps.core.models import BaseModel, TimeStampedModel
import json


class NotificationTemplate(BaseModel):
    """
    Template de notificación.

    Define plantillas reutilizables para notificaciones.

    Atributos:
        name: Nombre del template
        slug: Slug único
        subject: Asunto (para emails)
        body: Cuerpo del mensaje (soporta variables)
        notification_type: Tipo de notificación
        channel: Canal de envío
        is_active: Si está activo
        variables: Variables disponibles en el template
    """

    NOTIFICATION_TYPES = [
        ('event_reminder', 'Recordatorio de Evento'),
        ('event_cancelled', 'Evento Cancelado'),
        ('event_updated', 'Evento Actualizado'),
        ('flight_reminder', 'Recordatorio de Vuelo'),
        ('tour_update', 'Actualización de Tour'),
        ('task_assigned', 'Tarea Asignada'),
        ('announcement', 'Anuncio'),
        ('alert', 'Alerta'),
        ('custom', 'Personalizado'),
    ]

    CHANNELS = [
        ('email', 'Email'),
        ('sms', 'SMS'),
        ('push', 'Push Notification'),
        ('in_app', 'In-App'),
        ('telegram', 'Telegram'),
    ]

    name = models.CharField(
        max_length=255,
        verbose_name='Nombre',
        help_text='Nombre descriptivo del template'
    )

    slug = models.SlugField(
        max_length=255,
        unique=True,
        verbose_name='Slug',
        help_text='Identificador único del template'
    )

    subject = models.CharField(
        max_length=500,
        blank=True,
        verbose_name='Asunto',
        help_text='Asunto del mensaje (para emails)'
    )

    body = models.TextField(
        verbose_name='Cuerpo',
        help_text='Cuerpo del mensaje (soporta variables: {{variable}})'
    )

    notification_type = models.CharField(
        max_length=50,
        choices=NOTIFICATION_TYPES,
        default='custom',
        verbose_name='Tipo',
        help_text='Tipo de notificación',
        db_index=True
    )

    channel = models.CharField(
        max_length=20,
        choices=CHANNELS,
        default='email',
        verbose_name='Canal',
        help_text='Canal de envío'
    )

    is_active = models.BooleanField(
        default=True,
        verbose_name='Activo',
        help_text='Si el template está activo'
    )

    variables = models.JSONField(
        default=list,
        blank=True,
        verbose_name='Variables',
        help_text='Lista de variables disponibles en el template'
    )

    # Creado por
    created_by = models.ForeignKey(
        'authentication.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_notification_templates',
        verbose_name='Creado por'
    )

    class Meta:
        db_table = 'notification_templates'
        verbose_name = 'Template de Notificación'
        verbose_name_plural = 'Templates de Notificaciones'
        ordering = ['name']
        indexes = [
            models.Index(fields=['notification_type', 'channel']),
        ]

    def __str__(self):
        return f"{self.name} ({self.get_channel_display()})"

    def render(self, context):
        """
        Renderiza el template con el contexto proporcionado.

        Args:
            context: Dict con valores para las variables

        Returns:
            dict: {'subject': rendered_subject, 'body': rendered_body}
        """
        rendered_subject = self.subject
        rendered_body = self.body

        for key, value in context.items():
            placeholder = f"{{{{{key}}}}}"
            rendered_subject = rendered_subject.replace(placeholder, str(value))
            rendered_body = rendered_body.replace(placeholder, str(value))

        return {
            'subject': rendered_subject,
            'body': rendered_body
        }


class Notification(BaseModel):
    """
    Notificación principal.

    Representa una notificación enviada o programada.

    Atributos:
        title: Título de la notificación
        message: Mensaje de la notificación
        notification_type: Tipo de notificación
        channel: Canal de envío
        priority: Prioridad
        status: Estado de la notificación
        tour: Tour relacionado (opcional, puede derivarse de evento/actividad)
        event: Evento relacionado (opcional)
        activity: Actividad relacionada (opcional, ej: vuelo, reunión)
        template: Template de notificación usado
        sender: Usuario que envía
        scheduled_for: Fecha programada de envío
        sent_at: Fecha de envío real
        metadata: Datos adicionales
    """

    PRIORITY_CHOICES = [
        ('low', 'Baja'),
        ('normal', 'Normal'),
        ('high', 'Alta'),
        ('urgent', 'Urgente'),
    ]

    STATUS_CHOICES = [
        ('draft', 'Borrador'),
        ('scheduled', 'Programada'),
        ('sending', 'Enviando'),
        ('sent', 'Enviada'),
        ('failed', 'Fallida'),
        ('cancelled', 'Cancelada'),
    ]

    # Información básica
    title = models.CharField(
        max_length=500,
        verbose_name='Título',
        help_text='Título de la notificación'
    )

    message = models.TextField(
        verbose_name='Mensaje',
        help_text='Contenido de la notificación'
    )

    notification_type = models.CharField(
        max_length=50,
        choices=NotificationTemplate.NOTIFICATION_TYPES,
        default='custom',
        verbose_name='Tipo',
        help_text='Tipo de notificación',
        db_index=True
    )

    channel = models.CharField(
        max_length=20,
        choices=NotificationTemplate.CHANNELS,
        default='email',
        verbose_name='Canal',
        help_text='Canal de envío'
    )

    priority = models.CharField(
        max_length=10,
        choices=PRIORITY_CHOICES,
        default='normal',
        verbose_name='Prioridad',
        help_text='Prioridad de la notificación'
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='draft',
        verbose_name='Estado',
        help_text='Estado de la notificación',
        db_index=True
    )

    # Relaciones
    tour = models.ForeignKey(
        'tours.Tour',
        on_delete=models.CASCADE,
        related_name='notifications',
        null=True,
        blank=True,
        verbose_name='Tour',
        help_text='Tour relacionado (opcional). Puede derivarse del evento o actividad.'
    )

    event = models.ForeignKey(
        'events.Event',
        on_delete=models.CASCADE,
        related_name='notifications',
        null=True,
        blank=True,
        verbose_name='Evento',
        help_text='Evento relacionado (opcional)'
    )

    activity = models.ForeignKey(
        'events.Activity',
        on_delete=models.CASCADE,
        related_name='notifications',
        null=True,
        blank=True,
        verbose_name='Actividad',
        help_text='Actividad relacionada (opcional, ej: vuelo, reunión)'
    )

    template = models.ForeignKey(
        NotificationTemplate,
        on_delete=models.SET_NULL,
        related_name='notifications',
        null=True,
        blank=True,
        verbose_name='Template',
        help_text='Template usado (opcional)'
    )

    sender = models.ForeignKey(
        'authentication.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='sent_notifications',
        verbose_name='Enviado por'
    )

    # Programación
    scheduled_for = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Programada para',
        help_text='Fecha y hora programada de envío',
        db_index=True
    )

    sent_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Enviada en',
        help_text='Fecha y hora real de envío'
    )

    # Metadata
    metadata = models.JSONField(
        default=dict,
        blank=True,
        verbose_name='Metadata',
        help_text='Datos adicionales'
    )

    class Meta:
        db_table = 'notifications'
        verbose_name = 'Notificación'
        verbose_name_plural = 'Notificaciones'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', 'scheduled_for']),
            models.Index(fields=['notification_type', 'channel']),
            models.Index(fields=['tour', 'status']),
            models.Index(fields=['activity', 'status']),
        ]

    def __str__(self):
        return f"{self.title} ({self.get_status_display()})"

    def is_scheduled(self):
        """Verifica si la notificación está programada."""
        return self.status == 'scheduled' and self.scheduled_for is not None

    def is_sent(self):
        """Verifica si la notificación fue enviada."""
        return self.status == 'sent' and self.sent_at is not None

    def can_be_sent(self):
        """Verifica si la notificación puede ser enviada."""
        return self.status in ['draft', 'scheduled', 'failed']

    def can_be_cancelled(self):
        """Verifica si la notificación puede ser cancelada."""
        return self.status in ['draft', 'scheduled']

    def mark_as_sent(self):
        """Marca la notificación como enviada."""
        self.status = 'sent'
        self.sent_at = timezone.now()
        self.save(update_fields=['status', 'sent_at'])

    def mark_as_failed(self):
        """Marca la notificación como fallida."""
        self.status = 'failed'
        self.save(update_fields=['status'])

    def get_recipient_count(self):
        """Retorna el número de destinatarios."""
        return self.recipients.count()

    def get_sent_count(self):
        """Retorna el número de destinatarios que recibieron la notificación."""
        return self.recipients.filter(sent_at__isnull=False).count()

    def get_failed_count(self):
        """Retorna el número de destinatarios con fallo."""
        return self.recipients.filter(status='failed').count()


class NotificationRecipient(TimeStampedModel):
    """
    Destinatario de una notificación.

    Registra el envío individual a cada destinatario (Contact).

    Atributos:
        notification: Notificación enviada
        contact: Contacto destinatario (FK a contacts.Contact)
        email: Email override (si se quiere usar un email diferente al del contacto)
        phone: Teléfono override (si se quiere usar un teléfono diferente al del contacto)
        status: Estado del envío
        sent_at: Fecha de envío
        delivered_at: Fecha de entrega
        read_at: Fecha de lectura
        error_message: Mensaje de error si falló

    Métodos auxiliares:
        get_recipient_email(): Obtiene email (override o del contacto)
        get_recipient_phone(): Obtiene teléfono (override o del contacto)
        get_recipient_name(): Obtiene nombre del contacto
    """

    STATUS_CHOICES = [
        ('pending', 'Pendiente'),
        ('sent', 'Enviado'),
        ('delivered', 'Entregado'),
        ('read', 'Leído'),
        ('failed', 'Fallido'),
        ('bounced', 'Rebotado'),
    ]

    notification = models.ForeignKey(
        Notification,
        on_delete=models.CASCADE,
        related_name='recipients',
        verbose_name='Notificación'
    )

    # Destinatario (contacto o email/teléfono directo)
    contact = models.ForeignKey(
        'contacts.Contact',
        on_delete=models.CASCADE,
        related_name='received_notifications',
        null=True,
        blank=True,
        verbose_name='Contacto',
        help_text='Contacto destinatario de la notificación'
    )

    # Email/teléfono directo (usado si no hay contacto o para override)
    email = models.EmailField(
        blank=True,
        verbose_name='Email',
        help_text='Email del destinatario. Si hay contacto, se usa como override.',
        validators=[EmailValidator()]
    )

    phone = models.CharField(
        max_length=50,
        blank=True,
        verbose_name='Teléfono',
        help_text='Teléfono del destinatario. Si hay contacto, se usa como override.'
    )

    # Estado
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        verbose_name='Estado',
        db_index=True
    )

    sent_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Enviado en'
    )

    delivered_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Entregado en'
    )

    read_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Leído en'
    )

    error_message = models.TextField(
        blank=True,
        verbose_name='Mensaje de Error'
    )

    class Meta:
        db_table = 'notification_recipients'
        verbose_name = 'Destinatario'
        verbose_name_plural = 'Destinatarios'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['notification', 'status']),
            models.Index(fields=['contact', 'read_at']),
        ]

    def __str__(self):
        recipient = self.get_recipient_identifier()
        return f"{self.notification.title} → {recipient}"

    def get_recipient_identifier(self):
        """
        Obtiene el identificador del destinatario para mostrar.

        Returns:
            str: Email o nombre del contacto, o teléfono como fallback
        """
        if self.contact:
            return self.contact.primary_email or self.contact.get_display_name()
        return self.email or self.phone or 'Sin destinatario'

    def get_recipient_email(self):
        """
        Obtiene el email para envío de notificación.

        Prioridad:
        1. Campo email (override directo)
        2. primary_email del contacto
        3. None si no hay email disponible

        Returns:
            str or None: Email del destinatario
        """
        if self.email:
            return self.email
        if self.contact and self.contact.primary_email:
            return self.contact.primary_email
        return None

    def get_recipient_phone(self):
        """
        Obtiene el teléfono para envío de SMS/WhatsApp.

        Prioridad:
        1. Campo phone (override directo)
        2. primary_phone del contacto
        3. None si no hay teléfono disponible

        Returns:
            str or None: Teléfono del destinatario
        """
        if self.phone:
            return self.phone
        if self.contact and self.contact.primary_phone:
            return self.contact.primary_phone
        return None

    def get_recipient_name(self):
        """
        Obtiene el nombre del destinatario.

        Returns:
            str: Nombre del contacto o 'Destinatario' como fallback
        """
        if self.contact:
            return self.contact.get_display_name()
        return 'Destinatario'

    def mark_as_sent(self):
        """Marca como enviado."""
        self.status = 'sent'
        self.sent_at = timezone.now()
        self.save(update_fields=['status', 'sent_at'])

    def mark_as_delivered(self):
        """Marca como entregado."""
        self.status = 'delivered'
        self.delivered_at = timezone.now()
        self.save(update_fields=['status', 'delivered_at'])

    def mark_as_read(self):
        """Marca como leído."""
        self.status = 'read'
        self.read_at = timezone.now()
        self.save(update_fields=['status', 'read_at'])

    def mark_as_failed(self, error_message=''):
        """Marca como fallido."""
        self.status = 'failed'
        self.error_message = error_message
        self.save(update_fields=['status', 'error_message'])


class NotificationRule(BaseModel):
    """
    Regla automática de notificación.

    Define reglas para enviar notificaciones automáticamente.

    Atributos:
        name: Nombre de la regla
        trigger: Evento disparador
        condition: Condición para enviar
        template: Template a usar
        recipients_type: Tipo de destinatarios
        is_active: Si está activa
        send_delay: Retraso antes de enviar
    """

    TRIGGERS = [
        ('event_created', 'Evento Creado'),
        ('event_updated', 'Evento Actualizado'),
        ('event_cancelled', 'Evento Cancelado'),
        ('event_starting_soon', 'Evento Pronto a Iniciar'),
        ('flight_reminder', 'Recordatorio de Vuelo'),
        ('tour_member_added', 'Miembro Añadido al Tour'),
        ('tour_status_changed', 'Estado de Tour Cambiado'),
    ]

    RECIPIENTS_TYPES = [
        ('tour_members', 'Miembros del Tour'),
        ('tour_admins', 'Admins del Tour'),
        ('event_contacts', 'Contactos del Evento'),
        ('custom', 'Personalizado'),
    ]

    name = models.CharField(
        max_length=255,
        verbose_name='Nombre',
        help_text='Nombre descriptivo de la regla'
    )

    description = models.TextField(
        blank=True,
        verbose_name='Descripción',
        help_text='Descripción de la regla'
    )

    trigger = models.CharField(
        max_length=50,
        choices=TRIGGERS,
        verbose_name='Disparador',
        help_text='Evento que dispara la notificación'
    )

    condition = models.JSONField(
        default=dict,
        blank=True,
        verbose_name='Condición',
        help_text='Condiciones adicionales (JSON)'
    )

    template = models.ForeignKey(
        NotificationTemplate,
        on_delete=models.PROTECT,
        related_name='rules',
        verbose_name='Template',
        help_text='Template a usar'
    )

    recipients_type = models.CharField(
        max_length=50,
        choices=RECIPIENTS_TYPES,
        default='tour_members',
        verbose_name='Tipo de Destinatarios',
        help_text='Quién recibe la notificación'
    )

    is_active = models.BooleanField(
        default=True,
        verbose_name='Activa',
        help_text='Si la regla está activa'
    )

    send_delay = models.IntegerField(
        default=0,
        verbose_name='Retraso (minutos)',
        help_text='Minutos de retraso antes de enviar'
    )

    # Tour específico (opcional, None = aplica a todos)
    tour = models.ForeignKey(
        'tours.Tour',
        on_delete=models.CASCADE,
        related_name='notification_rules',
        null=True,
        blank=True,
        verbose_name='Tour',
        help_text='Tour específico (None = aplica a todos)'
    )

    created_by = models.ForeignKey(
        'authentication.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_notification_rules',
        verbose_name='Creado por'
    )

    class Meta:
        db_table = 'notification_rules'
        verbose_name = 'Regla de Notificación'
        verbose_name_plural = 'Reglas de Notificaciones'
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.get_trigger_display()})"
