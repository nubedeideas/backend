"""
Modelos para el módulo de Wallet Passes de Giras.

Gestiona pases digitales para eventos (Apple Wallet, Google Pay).
"""

from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from apps.core.models import BaseModel
import uuid as uuid_lib
import secrets


class WalletPassTemplate(BaseModel):
    """
    Template para Wallet Pass.

    Define el diseño y configuración de un tipo de pase digital.

    Atributos:
        name: Nombre del template
        pass_type: Tipo de pase
        description: Descripción
        organization_name: Nombre de la organización
        background_color: Color de fondo (hex)
        foreground_color: Color de texto (hex)
        label_color: Color de etiquetas (hex)
        logo_text: Texto del logo
        strip_image: URL de imagen de encabezado
        icon_image: URL del icono
        logo_image: URL del logo
        barcode_format: Formato del código de barras
        max_distance: Distancia máxima para notificación de ubicación
        is_active: Si está activo
    """

    PASS_TYPES = [
        ('event_ticket', 'Ticket de Evento'),
        ('boarding_pass', 'Pase de Abordaje'),
        ('generic', 'Genérico'),
        ('coupon', 'Cupón'),
        ('store_card', 'Tarjeta de Tienda'),
    ]

    BARCODE_FORMATS = [
        ('qr', 'QR Code'),
        ('pdf417', 'PDF417'),
        ('aztec', 'Aztec'),
        ('code128', 'Code 128'),
    ]

    # Información básica
    name = models.CharField(
        max_length=255,
        verbose_name='Nombre',
        help_text='Nombre descriptivo del template'
    )

    pass_type = models.CharField(
        max_length=20,
        choices=PASS_TYPES,
        default='event_ticket',
        verbose_name='Tipo de Pase',
        help_text='Tipo de pase digital'
    )

    description = models.TextField(
        blank=True,
        verbose_name='Descripción',
        help_text='Descripción del template'
    )

    # Organización
    organization_name = models.CharField(
        max_length=255,
        verbose_name='Nombre de Organización',
        help_text='Nombre de la organización (aparece en el pase)'
    )

    # Diseño y colores
    background_color = models.CharField(
        max_length=7,
        default='#000000',
        verbose_name='Color de Fondo',
        help_text='Color hex (e.g., #000000)'
    )

    foreground_color = models.CharField(
        max_length=7,
        default='#FFFFFF',
        verbose_name='Color de Texto',
        help_text='Color hex del texto principal'
    )

    label_color = models.CharField(
        max_length=7,
        default='#999999',
        verbose_name='Color de Etiquetas',
        help_text='Color hex de las etiquetas'
    )

    # Imágenes
    logo_text = models.CharField(
        max_length=100,
        blank=True,
        verbose_name='Texto del Logo',
        help_text='Texto que aparece junto al logo'
    )

    strip_image = models.URLField(
        blank=True,
        verbose_name='Imagen de Encabezado',
        help_text='URL de imagen de encabezado (strip)'
    )

    icon_image = models.URLField(
        blank=True,
        verbose_name='Icono',
        help_text='URL del icono del pase'
    )

    logo_image = models.URLField(
        blank=True,
        verbose_name='Logo',
        help_text='URL del logo'
    )

    # Configuración de código de barras
    barcode_format = models.CharField(
        max_length=20,
        choices=BARCODE_FORMATS,
        default='qr',
        verbose_name='Formato de Código',
        help_text='Formato del código de barras'
    )

    # Configuración de ubicación
    max_distance = models.IntegerField(
        default=100,
        validators=[MinValueValidator(10), MaxValueValidator(1000)],
        verbose_name='Distancia Máxima (m)',
        help_text='Distancia máxima para notificación de ubicación'
    )

    # Campos personalizables
    custom_fields = models.JSONField(
        default=dict,
        blank=True,
        verbose_name='Campos Personalizados',
        help_text='Configuración de campos adicionales'
    )

    # Metadata
    is_active = models.BooleanField(
        default=True,
        verbose_name='Activo',
        help_text='Si el template está activo'
    )

    # Relaciones
    tour = models.ForeignKey(
        'tours.Tour',
        on_delete=models.CASCADE,
        related_name='wallet_pass_templates',
        null=True,
        blank=True,
        verbose_name='Tour',
        help_text='Tour específico (opcional)'
    )

    created_by = models.ForeignKey(
        'authentication.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_wallet_pass_templates',
        verbose_name='Creado por'
    )

    class Meta:
        db_table = 'wallet_pass_templates'
        verbose_name = 'Template de Pase Digital'
        verbose_name_plural = 'Templates de Pases Digitales'
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.get_pass_type_display()})"


class WalletPass(BaseModel):
    """
    Pase digital individual.

    Representa un pase generado para un usuario/evento específico.

    Atributos:
        template: Template usado
        event: Evento relacionado
        user: Usuario dueño del pase
        pass_type_identifier: Identificador único del tipo de pase
        serial_number: Número de serie único
        authentication_token: Token de autenticación
        barcode_message: Mensaje del código de barras
        status: Estado del pase
        issued_at: Fecha de emisión
        expires_at: Fecha de expiración
        last_updated: Última actualización
        redeemed_at: Fecha de canje
        download_count: Número de descargas
        metadata: Datos adicionales
    """

    STATUS_CHOICES = [
        ('active', 'Activo'),
        ('redeemed', 'Canjeado'),
        ('expired', 'Expirado'),
        ('revoked', 'Revocado'),
        ('cancelled', 'Cancelado'),
    ]

    # Relaciones
    template = models.ForeignKey(
        WalletPassTemplate,
        on_delete=models.PROTECT,
        related_name='passes',
        verbose_name='Template',
        help_text='Template usado para este pase'
    )

    event = models.ForeignKey(
        'events.Event',
        on_delete=models.CASCADE,
        related_name='wallet_passes',
        verbose_name='Evento',
        help_text='Evento relacionado'
    )

    user = models.ForeignKey(
        'authentication.User',
        on_delete=models.CASCADE,
        related_name='wallet_passes',
        null=True,
        blank=True,
        verbose_name='Usuario',
        help_text='Usuario dueño del pase'
    )

    # Identificadores únicos
    pass_type_identifier = models.CharField(
        max_length=255,
        db_index=True,
        verbose_name='Identificador de Tipo',
        help_text='Identificador del tipo de pase'
    )

    serial_number = models.CharField(
        max_length=255,
        unique=True,
        db_index=True,
        verbose_name='Número de Serie',
        help_text='Número de serie único del pase'
    )

    authentication_token = models.CharField(
        max_length=255,
        unique=True,
        db_index=True,
        verbose_name='Token de Autenticación',
        help_text='Token para autenticación'
    )

    # Código de barras
    barcode_message = models.CharField(
        max_length=500,
        verbose_name='Mensaje del Código',
        help_text='Mensaje codificado en el código de barras'
    )

    # Estado
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='active',
        verbose_name='Estado',
        help_text='Estado del pase',
        db_index=True
    )

    # Fechas
    issued_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Emitido en',
        help_text='Fecha de emisión'
    )

    expires_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Expira en',
        help_text='Fecha de expiración',
        db_index=True
    )

    last_updated = models.DateTimeField(
        auto_now=True,
        verbose_name='Última Actualización',
        help_text='Última actualización del pase'
    )

    redeemed_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Canjeado en',
        help_text='Fecha de canje'
    )

    # Estadísticas
    download_count = models.PositiveIntegerField(
        default=0,
        verbose_name='Número de Descargas',
        help_text='Número de veces que se descargó'
    )

    scan_count = models.PositiveIntegerField(
        default=0,
        verbose_name='Número de Escaneos',
        help_text='Número de veces que se escaneó'
    )

    # Datos del pase
    holder_name = models.CharField(
        max_length=255,
        blank=True,
        verbose_name='Nombre del Titular',
        help_text='Nombre que aparece en el pase'
    )

    holder_email = models.EmailField(
        blank=True,
        verbose_name='Email del Titular',
        help_text='Email del titular'
    )

    seat_info = models.CharField(
        max_length=100,
        blank=True,
        verbose_name='Información de Asiento',
        help_text='Información de asiento/sección'
    )

    # Metadata
    metadata = models.JSONField(
        default=dict,
        blank=True,
        verbose_name='Metadata',
        help_text='Datos adicionales del pase'
    )

    class Meta:
        db_table = 'wallet_passes'
        verbose_name = 'Pase Digital'
        verbose_name_plural = 'Pases Digitales'
        ordering = ['-issued_at']
        indexes = [
            models.Index(fields=['serial_number', 'authentication_token']),
            models.Index(fields=['event', 'user']),
            models.Index(fields=['status', 'expires_at']),
        ]
        unique_together = [['serial_number', 'authentication_token']]

    def __str__(self):
        return f"{self.serial_number} - {self.event.title}"

    def save(self, *args, **kwargs):
        """Override save para generar tokens únicos."""
        if not self.serial_number:
            self.serial_number = self._generate_serial_number()

        if not self.authentication_token:
            self.authentication_token = self._generate_auth_token()

        if not self.pass_type_identifier:
            self.pass_type_identifier = f"pass.{self.template.organization_name.lower().replace(' ', '')}.event"

        if not self.barcode_message:
            self.barcode_message = self.serial_number

        super().save(*args, **kwargs)

    def _generate_serial_number(self):
        """Genera número de serie único."""
        return f"WP-{uuid_lib.uuid4().hex[:12].upper()}"

    def _generate_auth_token(self):
        """Genera token de autenticación único."""
        return secrets.token_urlsafe(32)

    def is_active(self):
        """Verifica si el pase está activo."""
        if self.status != 'active':
            return False

        if self.expires_at and self.expires_at < timezone.now():
            return False

        return True

    def is_expired(self):
        """Verifica si el pase expiró."""
        if self.expires_at and self.expires_at < timezone.now():
            return True
        return False

    def can_be_redeemed(self):
        """Verifica si el pase puede ser canjeado."""
        return self.status == 'active' and self.is_active() and not self.redeemed_at

    def redeem(self):
        """Marca el pase como canjeado."""
        if not self.can_be_redeemed():
            raise ValueError("Este pase no puede ser canjeado")

        self.status = 'redeemed'
        self.redeemed_at = timezone.now()
        self.save(update_fields=['status', 'redeemed_at'])

    def revoke(self):
        """Revoca el pase."""
        self.status = 'revoked'
        self.save(update_fields=['status'])

    def increment_download_count(self):
        """Incrementa el contador de descargas."""
        self.download_count += 1
        self.save(update_fields=['download_count'])

    def increment_scan_count(self):
        """Incrementa el contador de escaneos."""
        self.scan_count += 1
        self.save(update_fields=['scan_count'])


class WalletPassUpdate(models.Model):
    """
    Registro de actualizaciones de pases.

    Mantiene un historial de cambios en los pases.

    Atributos:
        wallet_pass: Pase actualizado
        update_type: Tipo de actualización
        description: Descripción del cambio
        created_at: Fecha de actualización
        created_by: Usuario que actualizó
    """

    UPDATE_TYPES = [
        ('issued', 'Emitido'),
        ('downloaded', 'Descargado'),
        ('scanned', 'Escaneado'),
        ('redeemed', 'Canjeado'),
        ('revoked', 'Revocado'),
        ('expired', 'Expirado'),
        ('updated', 'Actualizado'),
    ]

    wallet_pass = models.ForeignKey(
        WalletPass,
        on_delete=models.CASCADE,
        related_name='updates',
        verbose_name='Pase'
    )

    update_type = models.CharField(
        max_length=20,
        choices=UPDATE_TYPES,
        verbose_name='Tipo de Actualización'
    )

    description = models.TextField(
        blank=True,
        verbose_name='Descripción',
        help_text='Descripción del cambio'
    )

    metadata = models.JSONField(
        default=dict,
        blank=True,
        verbose_name='Metadata',
        help_text='Datos adicionales de la actualización'
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Fecha'
    )

    created_by = models.ForeignKey(
        'authentication.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='wallet_pass_updates',
        verbose_name='Actualizado por'
    )

    class Meta:
        db_table = 'wallet_pass_updates'
        verbose_name = 'Actualización de Pase'
        verbose_name_plural = 'Actualizaciones de Pases'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.wallet_pass.serial_number} - {self.get_update_type_display()}"
