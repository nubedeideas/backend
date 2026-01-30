"""
Modelos para el módulo de Contactos de Giras.

Gestiona contactos, roles, grupos y información de contacto para tours musicales.
"""

from django.db import models
from django.core.validators import URLValidator, EmailValidator
from apps.core.models import BaseModel, TimeStampedModel


class ContactRole(BaseModel):
    """
    Rol de un contacto.

    Define los diferentes roles que puede tener un contacto
    en el contexto de una gira musical.

    Ejemplos:
        - Promoter
        - Venue Manager
        - Agent
        - Tour Manager
        - Sound Engineer
        - Lighting Technician
        - Photographer
        - Press Contact
        - Label Representative
    """

    name = models.CharField(
        max_length=100,
        unique=True,
        verbose_name='Nombre',
        help_text='Nombre del rol'
    )

    slug = models.SlugField(
        max_length=100,
        unique=True,
        verbose_name='Slug',
        help_text='Slug para URLs'
    )

    description = models.TextField(
        blank=True,
        verbose_name='Descripción',
        help_text='Descripción del rol'
    )

    icon = models.CharField(
        max_length=50,
        blank=True,
        verbose_name='Icono',
        help_text='Nombre del icono (e.g., user, briefcase, users)'
    )

    color = models.CharField(
        max_length=7,
        default='#3B82F6',
        verbose_name='Color',
        help_text='Color hex para UI (e.g., #3B82F6)'
    )

    is_active = models.BooleanField(
        default=True,
        verbose_name='Activo',
        help_text='Si el rol está activo'
    )

    class Meta:
        db_table = 'contact_roles'
        verbose_name = 'Rol de Contacto'
        verbose_name_plural = 'Roles de Contactos'
        ordering = ['name']

    def __str__(self):
        return self.name


class ContactGroup(BaseModel):
    """
    Grupo de contactos.

    Agrupa contactos por categorías personalizadas.

    Ejemplos:
        - VIP Contacts
        - Venues USA
        - Media Contacts
        - Emergency Contacts
        - European Promoters
    """

    name = models.CharField(
        max_length=100,
        verbose_name='Nombre',
        help_text='Nombre del grupo'
    )

    slug = models.SlugField(
        max_length=100,
        unique=True,
        verbose_name='Slug',
        help_text='Slug para URLs'
    )

    description = models.TextField(
        blank=True,
        verbose_name='Descripción',
        help_text='Descripción del grupo'
    )

    color = models.CharField(
        max_length=7,
        default='#6B7280',
        verbose_name='Color',
        help_text='Color hex para UI'
    )

    # Relación con tour (opcional)
    tour = models.ForeignKey(
        'tours.Tour',
        on_delete=models.CASCADE,
        related_name='contact_groups',
        null=True,
        blank=True,
        verbose_name='Tour',
        help_text='Tour específico (opcional, None = grupo global)'
    )

    # Creado por
    created_by = models.ForeignKey(
        'authentication.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_contact_groups',
        verbose_name='Creado por',
        help_text='Usuario que creó el grupo'
    )

    class Meta:
        db_table = 'contact_groups'
        verbose_name = 'Grupo de Contactos'
        verbose_name_plural = 'Grupos de Contactos'
        ordering = ['name']
        indexes = [
            models.Index(fields=['tour', 'created_by']),
        ]

    def __str__(self):
        if self.tour:
            return f"{self.name} ({self.tour.name})"
        return self.name


class Contact(BaseModel):
    """
    Contacto principal.

    Representa una persona o empresa relacionada con las giras.

    Atributos:
        contact_type: Tipo de contacto (person, company)
        first_name: Nombre
        last_name: Apellido
        company_name: Nombre de empresa (si es company)
        role: Rol del contacto
        groups: Grupos a los que pertenece
        primary_email: Email principal
        primary_phone: Teléfono principal
        website: Sitio web
        address: Dirección física
        city: Ciudad
        state: Estado/provincia
        country: País
        postal_code: Código postal
        notes: Notas adicionales
        is_favorite: Si es contacto favorito
        is_emergency: Si es contacto de emergencia
    """

    CONTACT_TYPES = [
        ('person', 'Persona'),
        ('company', 'Empresa'),
    ]

    # Tipo de contacto
    contact_type = models.CharField(
        max_length=10,
        choices=CONTACT_TYPES,
        default='person',
        verbose_name='Tipo de Contacto',
        help_text='Tipo de contacto'
    )

    # Información personal
    first_name = models.CharField(
        max_length=150,
        blank=True,
        verbose_name='Nombre',
        help_text='Nombre (para personas)'
    )

    last_name = models.CharField(
        max_length=150,
        blank=True,
        verbose_name='Apellido',
        help_text='Apellido (para personas)'
    )

    company_name = models.CharField(
        max_length=255,
        blank=True,
        verbose_name='Nombre de Empresa',
        help_text='Nombre de empresa (para empresas)'
    )

    job_title = models.CharField(
        max_length=255,
        blank=True,
        verbose_name='Título/Puesto',
        help_text='Título o puesto de trabajo'
    )

    # Rol y grupos
    role = models.ForeignKey(
        ContactRole,
        on_delete=models.PROTECT,
        related_name='contacts',
        null=True,
        blank=True,
        verbose_name='Rol',
        help_text='Rol principal del contacto'
    )

    groups = models.ManyToManyField(
        ContactGroup,
        related_name='contacts',
        blank=True,
        verbose_name='Grupos',
        help_text='Grupos a los que pertenece'
    )

    # Información de contacto principal
    primary_email = models.EmailField(
        blank=True,
        verbose_name='Email Principal',
        help_text='Email principal de contacto',
        validators=[EmailValidator()]
    )

    primary_phone = models.CharField(
        max_length=50,
        blank=True,
        verbose_name='Teléfono Principal',
        help_text='Teléfono principal de contacto'
    )

    website = models.URLField(
        blank=True,
        verbose_name='Sitio Web',
        help_text='URL del sitio web'
    )

    # Dirección física
    address = models.CharField(
        max_length=500,
        blank=True,
        verbose_name='Dirección',
        help_text='Dirección física completa'
    )

    city = models.CharField(
        max_length=100,
        blank=True,
        verbose_name='Ciudad',
        help_text='Ciudad'
    )

    state = models.CharField(
        max_length=100,
        blank=True,
        verbose_name='Estado/Provincia',
        help_text='Estado o provincia'
    )

    country = models.CharField(
        max_length=100,
        blank=True,
        verbose_name='País',
        help_text='País'
    )

    postal_code = models.CharField(
        max_length=20,
        blank=True,
        verbose_name='Código Postal',
        help_text='Código postal'
    )

    # Información adicional
    notes = models.TextField(
        blank=True,
        verbose_name='Notas',
        help_text='Notas adicionales sobre el contacto'
    )

    # Metadata
    is_favorite = models.BooleanField(
        default=False,
        verbose_name='Favorito',
        help_text='Si es contacto favorito',
        db_index=True
    )

    is_emergency = models.BooleanField(
        default=False,
        verbose_name='Emergencia',
        help_text='Si es contacto de emergencia',
        db_index=True
    )

    # Relaciones con tours
    tours = models.ManyToManyField(
        'tours.Tour',
        through='ContactTourRelation',
        related_name='contacts',
        verbose_name='Tours',
        help_text='Tours asociados'
    )

    # Creado por
    created_by = models.ForeignKey(
        'authentication.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_contacts',
        verbose_name='Creado por',
        help_text='Usuario que creó el contacto'
    )

    # ==================== SINCRONIZACIÓN GOOGLE ====================

    # Fuente del contacto
    SOURCE_CHOICES = [
        ('manual', 'Creación manual'),
        ('google', 'Google People'),
        ('import', 'Importación CSV/Excel'),
    ]

    source = models.CharField(
        max_length=20,
        choices=SOURCE_CHOICES,
        default='manual',
        verbose_name='Fuente',
        help_text='Origen del contacto'
    )

    # ID de Google People (para tracking de sincronización)
    google_resource_name = models.CharField(
        max_length=255,
        blank=True,
        db_index=True,
        verbose_name='Google Resource Name',
        help_text='ID del contacto en Google People API (ej: people/c12345)'
    )

    google_etag = models.CharField(
        max_length=255,
        blank=True,
        verbose_name='Google ETag',
        help_text='ETag para detectar cambios en Google'
    )

    google_synced_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Última sincronización Google',
        help_text='Fecha de última sincronización con Google People'
    )

    google_raw_data = models.JSONField(
        default=dict,
        blank=True,
        verbose_name='Datos crudos de Google',
        help_text='Datos completos del contacto de Google People API'
    )

    class Meta:
        db_table = 'contacts'
        verbose_name = 'Contacto'
        verbose_name_plural = 'Contactos'
        ordering = ['last_name', 'first_name', 'company_name']
        indexes = [
            models.Index(fields=['contact_type']),
            models.Index(fields=['is_favorite']),
            models.Index(fields=['is_emergency']),
            models.Index(fields=['created_by']),
            models.Index(fields=['created_by', 'google_resource_name']),
            models.Index(fields=['source']),
        ]
        constraints = [
            # Un usuario no puede tener el mismo contacto de Google duplicado
            models.UniqueConstraint(
                fields=['created_by', 'google_resource_name'],
                condition=models.Q(google_resource_name__gt=''),
                name='unique_google_contact_per_user'
            ),
        ]

    def __str__(self):
        if self.contact_type == 'person':
            name = f"{self.first_name} {self.last_name}".strip()
            if self.company_name:
                return f"{name} ({self.company_name})"
            return name or 'Sin nombre'
        return self.company_name or 'Sin nombre de empresa'

    def get_full_name(self):
        """Retorna el nombre completo del contacto."""
        if self.contact_type == 'person':
            return f"{self.first_name} {self.last_name}".strip()
        return self.company_name

    def get_display_name(self):
        """Retorna el nombre para mostrar (incluye empresa si es persona)."""
        if self.contact_type == 'person':
            name = self.get_full_name()
            if self.company_name:
                return f"{name} - {self.company_name}"
            return name
        return self.company_name

    def get_full_address(self):
        """Retorna la dirección completa formateada."""
        parts = [
            self.address,
            self.city,
            self.state,
            self.postal_code,
            self.country
        ]
        return ', '.join(filter(None, parts))


class ContactTourRelation(TimeStampedModel):
    """
    Relación entre contacto y tour.

    Permite asociar contactos con tours específicos
    y almacenar información adicional sobre la relación.

    Atributos:
        contact: Contacto
        tour: Tour
        role: Rol específico en este tour (puede diferir del rol principal)
        notes: Notas sobre la relación
        is_primary: Si es contacto principal para este tour
    """

    contact = models.ForeignKey(
        Contact,
        on_delete=models.CASCADE,
        related_name='tour_relations',
        verbose_name='Contacto'
    )

    tour = models.ForeignKey(
        'tours.Tour',
        on_delete=models.CASCADE,
        related_name='contact_relations',
        verbose_name='Tour'
    )

    role = models.ForeignKey(
        ContactRole,
        on_delete=models.PROTECT,
        related_name='tour_relations',
        null=True,
        blank=True,
        verbose_name='Rol en este Tour',
        help_text='Rol específico en este tour'
    )

    notes = models.TextField(
        blank=True,
        verbose_name='Notas',
        help_text='Notas sobre esta relación'
    )

    is_primary = models.BooleanField(
        default=False,
        verbose_name='Contacto Principal',
        help_text='Si es contacto principal para este tour'
    )

    class Meta:
        db_table = 'contact_tour_relations'
        verbose_name = 'Relación Contacto-Tour'
        verbose_name_plural = 'Relaciones Contacto-Tour'
        unique_together = [['contact', 'tour']]
        ordering = ['-is_primary', 'contact__last_name']

    def __str__(self):
        return f"{self.contact} - {self.tour}"


class ContactEmail(TimeStampedModel):
    """
    Email adicional de un contacto.

    Permite múltiples emails por contacto con diferentes propósitos.

    Atributos:
        contact: Contacto dueño del email
        email: Dirección de email
        label: Etiqueta descriptiva
        is_primary: Si es el email principal
    """

    EMAIL_LABELS = [
        ('work', 'Trabajo'),
        ('personal', 'Personal'),
        ('booking', 'Booking'),
        ('press', 'Prensa'),
        ('other', 'Otro'),
    ]

    contact = models.ForeignKey(
        Contact,
        on_delete=models.CASCADE,
        related_name='emails',
        verbose_name='Contacto'
    )

    email = models.EmailField(
        verbose_name='Email',
        help_text='Dirección de email',
        validators=[EmailValidator()]
    )

    label = models.CharField(
        max_length=20,
        choices=EMAIL_LABELS,
        default='work',
        verbose_name='Etiqueta',
        help_text='Tipo de email'
    )

    is_primary = models.BooleanField(
        default=False,
        verbose_name='Principal',
        help_text='Si es el email principal'
    )

    class Meta:
        db_table = 'contact_emails'
        verbose_name = 'Email de Contacto'
        verbose_name_plural = 'Emails de Contacto'
        ordering = ['-is_primary', 'label']

    def __str__(self):
        return f"{self.email} ({self.get_label_display()})"


class ContactPhone(TimeStampedModel):
    """
    Teléfono adicional de un contacto.

    Permite múltiples teléfonos por contacto con diferentes propósitos.

    Atributos:
        contact: Contacto dueño del teléfono
        phone: Número de teléfono
        label: Etiqueta descriptiva
        is_primary: Si es el teléfono principal
    """

    PHONE_LABELS = [
        ('mobile', 'Móvil'),
        ('work', 'Trabajo'),
        ('home', 'Casa'),
        ('fax', 'Fax'),
        ('other', 'Otro'),
    ]

    contact = models.ForeignKey(
        Contact,
        on_delete=models.CASCADE,
        related_name='phones',
        verbose_name='Contacto'
    )

    phone = models.CharField(
        max_length=50,
        verbose_name='Teléfono',
        help_text='Número de teléfono'
    )

    label = models.CharField(
        max_length=20,
        choices=PHONE_LABELS,
        default='mobile',
        verbose_name='Etiqueta',
        help_text='Tipo de teléfono'
    )

    is_primary = models.BooleanField(
        default=False,
        verbose_name='Principal',
        help_text='Si es el teléfono principal'
    )

    class Meta:
        db_table = 'contact_phones'
        verbose_name = 'Teléfono de Contacto'
        verbose_name_plural = 'Teléfonos de Contacto'
        ordering = ['-is_primary', 'label']

    def __str__(self):
        return f"{self.phone} ({self.get_label_display()})"


class ContactSocialMedia(TimeStampedModel):
    """
    Red social de un contacto.

    Almacena perfiles de redes sociales del contacto.

    Atributos:
        contact: Contacto dueño del perfil
        platform: Plataforma social
        username: Nombre de usuario
        url: URL del perfil
    """

    SOCIAL_PLATFORMS = [
        ('twitter', 'Twitter / X'),
        ('instagram', 'Instagram'),
        ('facebook', 'Facebook'),
        ('linkedin', 'LinkedIn'),
        ('youtube', 'YouTube'),
        ('tiktok', 'TikTok'),
        ('spotify', 'Spotify'),
        ('website', 'Sitio Web'),
        ('other', 'Otro'),
    ]

    contact = models.ForeignKey(
        Contact,
        on_delete=models.CASCADE,
        related_name='social_media',
        verbose_name='Contacto'
    )

    platform = models.CharField(
        max_length=20,
        choices=SOCIAL_PLATFORMS,
        verbose_name='Plataforma',
        help_text='Plataforma de red social'
    )

    username = models.CharField(
        max_length=255,
        blank=True,
        verbose_name='Usuario',
        help_text='Nombre de usuario (sin @)'
    )

    url = models.URLField(
        verbose_name='URL',
        help_text='URL del perfil'
    )

    class Meta:
        db_table = 'contact_social_media'
        verbose_name = 'Red Social de Contacto'
        verbose_name_plural = 'Redes Sociales de Contacto'
        ordering = ['platform']
        unique_together = [['contact', 'platform', 'url']]

    def __str__(self):
        return f"{self.get_platform_display()}: {self.username or self.url}"
