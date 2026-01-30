"""
Modelos para el módulo de Integraciones de Giras.

Gestiona la sincronización con servicios externos de Google:
- Google Calendar: CalendarSubscription, ImportedEvent
- Google People: ContactSubscription
"""

from django.db import models
from django.db.models import Q
from apps.core.models import BaseModel


class CalendarSubscription(BaseModel):
    """
    Suscripción a un calendario de Google.

    Un usuario puede tener múltiples suscripciones a diferentes calendarios.
    Múltiples Tours pueden alimentarse del mismo calendario mediante ruteo
    automático por fechas.

    Atributos:
        user: Usuario propietario de la suscripción
        calendar_id: ID del calendario en Google (ej: 'primary', 'email@gmail.com')
        calendar_name: Nombre descriptivo del calendario
        sync_token: Token para sincronización incremental de Google
        webhook_*: Datos del webhook para push notifications
    """

    user = models.ForeignKey(
        'authentication.User',
        on_delete=models.CASCADE,
        related_name='calendar_subscriptions',
        verbose_name='Usuario',
        help_text='Usuario propietario de la suscripción'
    )

    # Identificación del calendario
    calendar_id = models.CharField(
        max_length=255,
        default='primary',
        verbose_name='ID del Calendario',
        help_text='ID del calendario de Google (ej: primary, email@gmail.com)'
    )

    calendar_name = models.CharField(
        max_length=255,
        blank=True,
        verbose_name='Nombre del Calendario',
        help_text='Nombre descriptivo del calendario'
    )

    # Sincronización incremental
    sync_token = models.TextField(
        blank=True,
        null=True,
        verbose_name='Sync Token',
        help_text='Token para sincronización incremental de Google Calendar API'
    )

    last_synced_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Última sincronización',
        help_text='Fecha y hora de la última sincronización exitosa'
    )

    # Webhook (push notifications)
    webhook_channel_id = models.CharField(
        max_length=255,
        blank=True,
        verbose_name='Webhook Channel ID',
        help_text='ID del canal de webhook de Google'
    )

    webhook_resource_id = models.CharField(
        max_length=255,
        blank=True,
        verbose_name='Webhook Resource ID',
        help_text='ID del recurso de webhook de Google'
    )

    webhook_expiration = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Expiración del Webhook',
        help_text='Fecha de expiración del webhook (máximo 7 días)'
    )

    # Estado
    is_active = models.BooleanField(
        default=True,
        verbose_name='Activo',
        help_text='Si la suscripción está activa'
    )

    sync_enabled = models.BooleanField(
        default=True,
        verbose_name='Sincronización habilitada',
        help_text='Si la sincronización automática está habilitada'
    )

    last_error = models.TextField(
        blank=True,
        verbose_name='Último error',
        help_text='Mensaje del último error de sincronización'
    )

    error_count = models.PositiveIntegerField(
        default=0,
        verbose_name='Contador de errores',
        help_text='Número de errores consecutivos'
    )

    class Meta:
        db_table = 'calendar_subscriptions'
        verbose_name = 'Suscripción de Calendario'
        verbose_name_plural = 'Suscripciones de Calendario'
        unique_together = [['user', 'calendar_id']]
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'is_active']),
            models.Index(fields=['sync_enabled', 'is_active']),
        ]

    def __str__(self):
        return f"{self.calendar_name or self.calendar_id} ({self.user.email})"

    def has_valid_webhook(self):
        """Verifica si el webhook está configurado y no ha expirado."""
        from django.utils import timezone
        if not self.webhook_channel_id or not self.webhook_expiration:
            return False
        return self.webhook_expiration > timezone.now()


class ImportedEvent(BaseModel):
    """
    Evento importado de Google Calendar.

    Actúa como staging area para eventos sincronizados. El usuario
    ve estos eventos en una vista previa y selecciona cuáles importar
    como Event o Activity.

    El sistema de ruteo automáticamente asigna eventos a Tours basándose
    en las fechas del evento y los rangos de fechas de los Tours.

    Atributos:
        subscription: Suscripción de calendario origen
        tour: Tour asignado por ruteo (puede ser null si ambiguo)
        google_event_id: ID del evento en Google Calendar
        import_status: Estado del proceso de importación
    """

    IMPORT_STATUS_CHOICES = [
        ('pending', 'Pendiente'),
        ('assigned', 'Asignado a Tour'),
        ('ambiguous', 'Ambiguo (múltiples Tours)'),
        ('no_match', 'Sin coincidencia'),
        ('imported', 'Importado'),
        ('ignored', 'Ignorado'),
    ]

    # Relaciones
    subscription = models.ForeignKey(
        CalendarSubscription,
        on_delete=models.CASCADE,
        related_name='imported_events',
        verbose_name='Suscripción',
        help_text='Suscripción de calendario origen'
    )

    tour = models.ForeignKey(
        'tours.Tour',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='imported_events',
        verbose_name='Tour',
        help_text='Tour asignado por ruteo (null si ambiguo o sin match)'
    )

    # Datos de Google Calendar
    google_event_id = models.CharField(
        max_length=255,
        db_index=True,
        verbose_name='Google Event ID',
        help_text='ID único del evento en Google Calendar'
    )

    google_calendar_id = models.CharField(
        max_length=255,
        verbose_name='Google Calendar ID',
        help_text='ID del calendario origen'
    )

    # Contenido del evento
    summary = models.CharField(
        max_length=500,
        verbose_name='Título',
        help_text='Título/resumen del evento'
    )

    description = models.TextField(
        blank=True,
        verbose_name='Descripción',
        help_text='Descripción del evento'
    )

    location = models.CharField(
        max_length=500,
        blank=True,
        verbose_name='Ubicación',
        help_text='Ubicación del evento'
    )

    # Fechas
    start_datetime = models.DateTimeField(
        db_index=True,
        verbose_name='Fecha/hora de inicio',
        help_text='Fecha y hora de inicio del evento'
    )

    end_datetime = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Fecha/hora de fin',
        help_text='Fecha y hora de fin del evento'
    )

    all_day = models.BooleanField(
        default=False,
        verbose_name='Todo el día',
        help_text='Si es un evento de todo el día'
    )

    timezone = models.CharField(
        max_length=50,
        default='UTC',
        verbose_name='Zona horaria',
        help_text='Zona horaria del evento'
    )

    # Metadatos de Google
    google_created_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Creado en Google',
        help_text='Fecha de creación en Google Calendar'
    )

    google_updated_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Actualizado en Google',
        help_text='Fecha de última actualización en Google Calendar'
    )

    google_etag = models.CharField(
        max_length=255,
        blank=True,
        verbose_name='ETag',
        help_text='ETag para detectar cambios'
    )

    google_html_link = models.URLField(
        blank=True,
        verbose_name='Link de Google',
        help_text='URL del evento en Google Calendar'
    )

    google_ical_uid = models.CharField(
        max_length=255,
        blank=True,
        verbose_name='iCal UID',
        help_text='UID único para iCalendar'
    )

    # Recurrencia
    is_recurring = models.BooleanField(
        default=False,
        verbose_name='Es recurrente',
        help_text='Si el evento es parte de una serie recurrente'
    )

    recurring_event_id = models.CharField(
        max_length=255,
        blank=True,
        verbose_name='ID del evento recurrente',
        help_text='ID del evento padre si es recurrente'
    )

    recurrence_rule = models.TextField(
        blank=True,
        verbose_name='Regla de recurrencia',
        help_text='Regla RRULE de recurrencia'
    )

    # Propiedades extendidas de Google
    extended_properties = models.JSONField(
        default=dict,
        blank=True,
        verbose_name='Propiedades extendidas',
        help_text='Propiedades extendidas del evento (incluye tour_id, giras_gpass)'
    )

    # Estado de importación
    import_status = models.CharField(
        max_length=20,
        choices=IMPORT_STATUS_CHOICES,
        default='pending',
        db_index=True,
        verbose_name='Estado de importación',
        help_text='Estado actual del proceso de importación'
    )

    # Resultado de importación
    imported_as_type = models.CharField(
        max_length=20,
        blank=True,
        choices=[('event', 'Event'), ('activity', 'Activity')],
        verbose_name='Importado como',
        help_text='Tipo de objeto creado al importar'
    )

    imported_event = models.ForeignKey(
        'events.Event',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='google_import',
        verbose_name='Event creado',
        help_text='Event creado a partir de este evento importado'
    )

    imported_activity = models.ForeignKey(
        'events.Activity',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='google_import',
        verbose_name='Activity creada',
        help_text='Activity creada a partir de este evento importado'
    )

    # Tracking
    last_synced_at = models.DateTimeField(
        auto_now=True,
        verbose_name='Última sincronización',
        help_text='Fecha de última sincronización de este evento'
    )

    giras_processed = models.BooleanField(
        default=False,
        verbose_name='Procesado por Giras',
        help_text='True si ya se marcó con giras_gpass en Google Calendar'
    )

    class Meta:
        db_table = 'imported_events'
        verbose_name = 'Evento Importado'
        verbose_name_plural = 'Eventos Importados'
        unique_together = [['subscription', 'google_event_id']]
        ordering = ['start_datetime']
        indexes = [
            models.Index(fields=['import_status', 'start_datetime']),
            models.Index(fields=['tour', 'import_status']),
            models.Index(fields=['subscription', 'import_status']),
        ]

    def __str__(self):
        return f"{self.summary} ({self.start_datetime.strftime('%Y-%m-%d')})"

    def get_tour_id_from_extended_properties(self):
        """Obtiene el tour_id de las propiedades extendidas si existe."""
        private_props = self.extended_properties.get('private', {})
        return private_props.get('tour_id')

    def is_marked_in_google(self):
        """Verifica si el evento ya está marcado con giras_gpass en Google."""
        private_props = self.extended_properties.get('private', {})
        return private_props.get('giras_gpass') == 'true'


class ContactSubscription(BaseModel):
    """
    Suscripción a Google People (Contacts) por usuario.

    Gestiona el sync token para sincronización incremental.
    Los contactos se sincronizan directamente al modelo Contact
    de apps/contacts (no a un modelo intermedio).

    Atributos:
        user: Usuario propietario
        sync_token: Token para sincronización incremental
        last_synced_at: Fecha de última sincronización
    """

    user = models.OneToOneField(
        'authentication.User',
        on_delete=models.CASCADE,
        related_name='contact_subscription',
        verbose_name='Usuario',
        help_text='Usuario propietario de la suscripción'
    )

    # Sincronización
    sync_token = models.TextField(
        blank=True,
        null=True,
        verbose_name='Sync Token',
        help_text='Token para sincronización incremental de Google People API'
    )

    last_synced_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Última sincronización',
        help_text='Fecha y hora de la última sincronización exitosa'
    )

    # Estado
    is_active = models.BooleanField(
        default=True,
        verbose_name='Activo',
        help_text='Si la suscripción está activa'
    )

    sync_enabled = models.BooleanField(
        default=True,
        verbose_name='Sincronización habilitada',
        help_text='Si la sincronización automática está habilitada'
    )

    last_error = models.TextField(
        blank=True,
        verbose_name='Último error',
        help_text='Mensaje del último error de sincronización'
    )

    error_count = models.PositiveIntegerField(
        default=0,
        verbose_name='Contador de errores',
        help_text='Número de errores consecutivos'
    )

    class Meta:
        db_table = 'contact_subscriptions'
        verbose_name = 'Suscripción de Contactos'
        verbose_name_plural = 'Suscripciones de Contactos'
        indexes = [
            models.Index(fields=['is_active', 'sync_enabled']),
        ]

    def __str__(self):
        return f"Contactos de {self.user.email}"
