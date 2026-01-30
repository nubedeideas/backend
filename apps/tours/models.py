"""
Modelos para el módulo Tours de Giras.

Define los modelos relacionados con tours/giras musicales.
"""

from django.db import models
from django.contrib.auth import get_user_model
from django.core.validators import MinValueValidator, MaxValueValidator
from apps.core.models import BaseModel
from apps.core.validators import validate_spotify_url
import logging

logger = logging.getLogger(__name__)

User = get_user_model()


class Tour(BaseModel):
    """
    Modelo principal de Tour/Gira Musical.

    Representa una gira musical con todos sus datos principales,
    integración con Spotify y gestión de miembros.

    Campos principales:
        - owner: Tour Manager (creador del tour)
        - name: Nombre del tour
        - artist_name: Nombre del artista/banda
        - spotify_id: ID del artista en Spotify
        - start_date, end_date: Fechas de la gira
        - status: Estado del tour (draft, active, completed, cancelled)
        - budget: Presupuesto del tour
        - team_size: Tamaño del equipo

    Relaciones:
        - members: Miembros del tour (TourMember)
        - events: Eventos del tour (apps.events.Event)
        - contacts: Contactos del tour (apps.contacts.Contact)
    """

    # ==================== Relaciones ====================

    owner = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='owned_tours',
        verbose_name='Tour Manager',
        help_text='Tour Manager propietario de la gira'
    )

    # ==================== Información Básica ====================

    name = models.CharField(
        verbose_name='Nombre del Tour',
        max_length=200,
        db_index=True,
        help_text='Nombre de la gira (ej: World Tour 2024)'
    )
    description = models.TextField(
        verbose_name='Descripción',
        blank=True,
        max_length=2000,
        help_text='Descripción detallada del tour'
    )
    artist_name = models.CharField(
        verbose_name='Artista/Banda',
        max_length=200,
        db_index=True,
        help_text='Nombre del artista o banda'
    )
    genre = models.CharField(
        verbose_name='Género Musical',
        max_length=100,
        blank=True,
        help_text='Género musical principal'
    )

    # ==================== Integración Spotify ====================

    spotify_artist_id = models.CharField(
        verbose_name='Spotify Artist ID',
        max_length=100,
        blank=True,
        null=True,
        db_index=True,
        help_text='ID del artista en Spotify'
    )
    spotify_artist_url = models.URLField(
        verbose_name='Spotify Artist URL',
        blank=True,
        null=True,
        validators=[validate_spotify_url],
        help_text='URL del perfil del artista en Spotify'
    )
    spotify_image_url = models.URLField(
        verbose_name='Spotify Image URL',
        blank=True,
        null=True,
        help_text='URL de la imagen del artista desde Spotify'
    )
    spotify_followers = models.IntegerField(
        verbose_name='Seguidores en Spotify',
        blank=True,
        null=True,
        help_text='Número de seguidores en Spotify'
    )
    spotify_synced_at = models.DateTimeField(
        verbose_name='Última sincronización Spotify',
        blank=True,
        null=True,
        help_text='Fecha de última sincronización con Spotify'
    )

    # ==================== Fechas ====================

    start_date = models.DateField(
        verbose_name='Fecha de inicio',
        db_index=True,
        help_text='Fecha de inicio de la gira'
    )
    end_date = models.DateField(
        verbose_name='Fecha de fin',
        db_index=True,
        help_text='Fecha de finalización de la gira'
    )

    # ==================== Estado y Configuración ====================

    STATUS_CHOICES = [
        ('draft', 'Borrador'),
        ('active', 'Activa'),
        ('completed', 'Completada'),
        ('cancelled', 'Cancelada'),
    ]

    status = models.CharField(
        verbose_name='Estado',
        max_length=20,
        choices=STATUS_CHOICES,
        default='draft',
        db_index=True,
        help_text='Estado actual del tour'
    )

    # ==================== Información Financiera ====================

    budget = models.DecimalField(
        verbose_name='Presupuesto',
        max_digits=12,
        decimal_places=2,
        blank=True,
        null=True,
        validators=[MinValueValidator(0)],
        help_text='Presupuesto total del tour'
    )
    currency = models.CharField(
        verbose_name='Moneda',
        max_length=3,
        default='EUR',
        help_text='Moneda del presupuesto (ISO 4217)'
    )

    # ==================== Equipo ====================

    team_size = models.PositiveIntegerField(
        verbose_name='Tamaño del equipo',
        blank=True,
        null=True,
        validators=[MinValueValidator(1), MaxValueValidator(500)],
        help_text='Número total de personas en el equipo'
    )

    # ==================== Integración Google Sheets ====================

    google_sheet_id = models.CharField(
        verbose_name='Google Sheet ID',
        max_length=255,
        blank=True,
        null=True,
        db_index=True,
        help_text='ID de la Google Sheet asociada'
    )
    google_sheet_url = models.URLField(
        verbose_name='Google Sheet URL',
        blank=True,
        null=True,
        help_text='URL de la Google Sheet del tour'
    )
    google_sheet_synced_at = models.DateTimeField(
        verbose_name='Última sincronización Sheet',
        blank=True,
        null=True,
        help_text='Fecha de última sincronización con Google Sheets'
    )

    # ==================== Integración Google Calendar ====================

    default_calendar = models.ForeignKey(
        'integrations.CalendarSubscription',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='tours',
        verbose_name='Calendario por defecto',
        help_text='Suscripción de calendario principal para sincronizar eventos de este tour'
    )

    # ==================== Configuración de Notificaciones ====================

    enable_notifications = models.BooleanField(
        verbose_name='Notificaciones activas',
        default=True,
        help_text='Habilitar notificaciones automáticas para este tour'
    )
    notification_channels = models.JSONField(
        verbose_name='Canales de notificación',
        default=dict,
        blank=True,
        help_text='Configuración de canales de notificación (WhatsApp, Email, SMS)'
    )

    # ==================== Metadata ====================

    notes = models.TextField(
        verbose_name='Notas',
        blank=True,
        help_text='Notas internas del tour'
    )
    tags = models.JSONField(
        verbose_name='Etiquetas',
        default=list,
        blank=True,
        help_text='Etiquetas para organización (array de strings)'
    )
    settings = models.JSONField(
        verbose_name='Configuración',
        default=dict,
        blank=True,
        help_text='Configuración personalizada del tour'
    )

    class Meta:
        verbose_name = 'Tour'
        verbose_name_plural = 'Tours'
        db_table = 'tours'
        ordering = ['-start_date', '-created_at']
        indexes = [
            models.Index(fields=['owner', 'status']),
            models.Index(fields=['start_date', 'end_date']),
            models.Index(fields=['status', 'start_date']),
            models.Index(fields=['spotify_artist_id']),
        ]

    def __str__(self):
        """
        Representación en string del tour.

        Returns:
            str: Nombre del tour y artista
        """
        return f"{self.name} - {self.artist_name}"

    def clean(self):
        """
        Validación del modelo.

        Raises:
            ValidationError: Si la validación falla
        """
        from django.core.exceptions import ValidationError

        # Validar que end_date sea mayor a start_date
        if self.start_date and self.end_date:
            if self.end_date < self.start_date:
                raise ValidationError({
                    'end_date': 'La fecha de fin debe ser posterior a la fecha de inicio'
                })

        super().clean()

    def save(self, *args, **kwargs):
        """
        Sobrescribe save para ejecutar validaciones.
        """
        self.full_clean()
        super().save(*args, **kwargs)

    @property
    def duration_days(self):
        """
        Calcula la duración del tour en días.

        Returns:
            int: Número de días del tour
        """
        if self.start_date and self.end_date:
            return (self.end_date - self.start_date).days
        return 0

    @property
    def is_active(self):
        """
        Verifica si el tour está activo.

        Returns:
            bool: True si el tour está en estado 'active'
        """
        return self.status == 'active'

    @property
    def has_spotify_integration(self):
        """
        Verifica si el tour tiene integración con Spotify.

        Returns:
            bool: True si tiene Spotify ID
        """
        return bool(self.spotify_artist_id)

    @property
    def has_google_sheet(self):
        """
        Verifica si el tour tiene Google Sheet asociada.

        Returns:
            bool: True si tiene Google Sheet ID
        """
        return bool(self.google_sheet_id)

    @property
    def has_google_calendar(self):
        """
        Verifica si el tour tiene calendario de Google asociado.

        Returns:
            bool: True si tiene CalendarSubscription
        """
        return self.default_calendar_id is not None

    def activate(self):
        """
        Activa el tour cambiando su estado a 'active'.
        """
        self.status = 'active'
        self.save(update_fields=['status'])
        logger.info(f"Tour {self.uuid} activated")

    def complete(self):
        """
        Marca el tour como completado.
        """
        self.status = 'completed'
        self.save(update_fields=['status'])
        logger.info(f"Tour {self.uuid} completed")

    def cancel(self):
        """
        Cancela el tour.
        """
        self.status = 'cancelled'
        self.save(update_fields=['status'])
        logger.info(f"Tour {self.uuid} cancelled")

    def get_members_count(self):
        """
        Obtiene el número de miembros activos del tour.

        Returns:
            int: Número de miembros activos
        """
        return self.members.filter(is_active=True).count()

    def get_events_count(self):
        """
        Obtiene el número de eventos del tour.

        Returns:
            int: Número de eventos
        """
        return self.events.count() if hasattr(self, 'events') else 0


class TourMember(BaseModel):
    """
    Modelo de Miembro del Tour.

    Representa la relación entre un usuario y un tour,
    incluyendo su rol y permisos.

    Roles disponibles:
        - tour_manager: Tour Manager (owner)
        - admin: Administrador
        - member: Miembro estándar
        - viewer: Solo lectura

    Permisos por rol:
        - tour_manager: Acceso total
        - admin: Puede editar tour, eventos, miembros
        - member: Puede ver y editar eventos
        - viewer: Solo puede ver
    """

    # ==================== Relaciones ====================

    tour = models.ForeignKey(
        Tour,
        on_delete=models.CASCADE,
        related_name='members',
        verbose_name='Tour',
        help_text='Tour al que pertenece'
    )
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='tour_memberships',
        verbose_name='Usuario',
        help_text='Usuario miembro del tour'
    )

    # ==================== Rol y Permisos ====================

    ROLE_CHOICES = [
        ('tour_manager', 'Tour Manager'),
        ('admin', 'Administrador'),
        ('member', 'Miembro'),
        ('viewer', 'Visualizador'),
    ]

    role = models.CharField(
        verbose_name='Rol',
        max_length=20,
        choices=ROLE_CHOICES,
        default='member',
        db_index=True,
        help_text='Rol del miembro en el tour'
    )

    # ==================== Estado ====================

    is_active = models.BooleanField(
        verbose_name='Activo',
        default=True,
        db_index=True,
        help_text='Indica si el miembro está activo en el tour'
    )
    joined_at = models.DateTimeField(
        verbose_name='Fecha de ingreso',
        auto_now_add=True,
        help_text='Fecha en que se unió al tour'
    )
    left_at = models.DateTimeField(
        verbose_name='Fecha de salida',
        blank=True,
        null=True,
        help_text='Fecha en que dejó el tour'
    )

    # ==================== Información Adicional ====================

    position = models.CharField(
        verbose_name='Posición/Cargo',
        max_length=100,
        blank=True,
        help_text='Posición o cargo en el tour (ej: Técnico de sonido)'
    )
    notes = models.TextField(
        verbose_name='Notas',
        blank=True,
        help_text='Notas sobre este miembro'
    )

    class Meta:
        verbose_name = 'Miembro del Tour'
        verbose_name_plural = 'Miembros del Tour'
        db_table = 'tour_members'
        ordering = ['role', '-joined_at']
        unique_together = ['tour', 'user']
        indexes = [
            models.Index(fields=['tour', 'is_active']),
            models.Index(fields=['user', 'is_active']),
            models.Index(fields=['role', 'is_active']),
        ]

    def __str__(self):
        """
        Representación en string del miembro.

        Returns:
            str: Usuario y rol en el tour
        """
        return f"{self.user.email} - {self.get_role_display()} en {self.tour.name}"

    def clean(self):
        """
        Validación del modelo.

        Raises:
            ValidationError: Si la validación falla
        """
        from django.core.exceptions import ValidationError

        # No permitir duplicados activos
        if self.is_active:
            existing = TourMember.objects.filter(
                tour=self.tour,
                user=self.user,
                is_active=True
            ).exclude(pk=self.pk)

            if existing.exists():
                raise ValidationError({
                    'user': 'Este usuario ya es miembro activo del tour'
                })

        super().clean()

    def save(self, *args, **kwargs):
        """
        Sobrescribe save para ejecutar validaciones.
        """
        self.full_clean()
        super().save(*args, **kwargs)

    @property
    def is_tour_manager(self):
        """
        Verifica si el miembro es tour manager.

        Returns:
            bool: True si es tour manager
        """
        return self.role == 'tour_manager'

    @property
    def is_admin(self):
        """
        Verifica si el miembro tiene permisos de admin.

        Returns:
            bool: True si es tour_manager o admin
        """
        return self.role in ['tour_manager', 'admin']

    @property
    def can_edit(self):
        """
        Verifica si el miembro puede editar contenido.

        Returns:
            bool: True si puede editar
        """
        return self.role in ['tour_manager', 'admin', 'member']

    @property
    def can_view_only(self):
        """
        Verifica si el miembro solo puede ver.

        Returns:
            bool: True si es viewer
        """
        return self.role == 'viewer'

    def deactivate(self):
        """
        Desactiva el miembro del tour.
        """
        from django.utils import timezone

        self.is_active = False
        self.left_at = timezone.now()
        self.save(update_fields=['is_active', 'left_at'])
        logger.info(f"TourMember {self.uuid} deactivated from tour {self.tour.uuid}")

    def reactivate(self):
        """
        Reactiva el miembro del tour.
        """
        self.is_active = True
        self.left_at = None
        self.save(update_fields=['is_active', 'left_at'])
        logger.info(f"TourMember {self.uuid} reactivated in tour {self.tour.uuid}")

    def change_role(self, new_role):
        """
        Cambia el rol del miembro.

        Args:
            new_role: Nuevo rol (debe estar en ROLE_CHOICES)

        Raises:
            ValueError: Si el rol no es válido
        """
        valid_roles = [choice[0] for choice in self.ROLE_CHOICES]

        if new_role not in valid_roles:
            raise ValueError(f"Rol inválido. Debe ser uno de: {valid_roles}")

        old_role = self.role
        self.role = new_role
        self.save(update_fields=['role'])

        logger.info(
            f"TourMember {self.uuid} role changed from {old_role} to {new_role}"
        )
