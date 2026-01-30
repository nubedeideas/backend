"""
Modelos para el módulo de Configuración de Giras.

Gestiona preferencias de usuario, configuraciones de aplicación y ajustes del sistema.
"""

from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from apps.core.models import BaseModel, TimeStampedModel


class UserPreference(BaseModel):
    """
    Preferencias individuales de usuario.

    Atributos:
        user: Usuario
        language: Idioma de la interfaz
        timezone: Zona horaria
        date_format: Formato de fecha
        time_format: Formato de hora
        theme: Tema visual
        notifications_enabled: Si las notificaciones están habilitadas
        email_notifications: Si recibe notificaciones por email
        push_notifications: Si recibe notificaciones push
        sms_notifications: Si recibe notificaciones SMS
        notification_sound: Si reproduce sonido en notificaciones
        desktop_notifications: Si muestra notificaciones de escritorio
    """

    LANGUAGE_CHOICES = [
        ('es', 'Español'),
        ('en', 'English'),
        ('pt', 'Português'),
    ]

    DATE_FORMAT_CHOICES = [
        ('DD/MM/YYYY', 'DD/MM/YYYY'),
        ('MM/DD/YYYY', 'MM/DD/YYYY'),
        ('YYYY-MM-DD', 'YYYY-MM-DD'),
    ]

    TIME_FORMAT_CHOICES = [
        ('12h', '12 horas (AM/PM)'),
        ('24h', '24 horas'),
    ]

    THEME_CHOICES = [
        ('light', 'Claro'),
        ('dark', 'Oscuro'),
        ('auto', 'Automático'),
    ]

    user = models.OneToOneField(
        'authentication.User',
        on_delete=models.CASCADE,
        related_name='preferences',
        verbose_name='Usuario'
    )

    # Configuración regional
    language = models.CharField(
        max_length=5,
        choices=LANGUAGE_CHOICES,
        default='es',
        verbose_name='Idioma'
    )

    timezone = models.CharField(
        max_length=50,
        default='America/Mexico_City',
        verbose_name='Zona Horaria',
        help_text='Zona horaria del usuario'
    )

    date_format = models.CharField(
        max_length=20,
        choices=DATE_FORMAT_CHOICES,
        default='DD/MM/YYYY',
        verbose_name='Formato de Fecha'
    )

    time_format = models.CharField(
        max_length=5,
        choices=TIME_FORMAT_CHOICES,
        default='24h',
        verbose_name='Formato de Hora'
    )

    # Apariencia
    theme = models.CharField(
        max_length=10,
        choices=THEME_CHOICES,
        default='light',
        verbose_name='Tema'
    )

    # Notificaciones
    notifications_enabled = models.BooleanField(
        default=True,
        verbose_name='Notificaciones Habilitadas'
    )

    email_notifications = models.BooleanField(
        default=True,
        verbose_name='Notificaciones por Email'
    )

    push_notifications = models.BooleanField(
        default=True,
        verbose_name='Notificaciones Push'
    )

    sms_notifications = models.BooleanField(
        default=False,
        verbose_name='Notificaciones SMS'
    )

    notification_sound = models.BooleanField(
        default=True,
        verbose_name='Sonido de Notificaciones'
    )

    desktop_notifications = models.BooleanField(
        default=True,
        verbose_name='Notificaciones de Escritorio'
    )

    # Privacidad
    profile_visibility = models.CharField(
        max_length=20,
        choices=[
            ('public', 'Público'),
            ('team', 'Solo equipo'),
            ('private', 'Privado'),
        ],
        default='team',
        verbose_name='Visibilidad del Perfil'
    )

    show_online_status = models.BooleanField(
        default=True,
        verbose_name='Mostrar Estado en Línea'
    )

    # Configuración de contenido
    items_per_page = models.PositiveIntegerField(
        default=25,
        validators=[MinValueValidator(10), MaxValueValidator(100)],
        verbose_name='Elementos por Página'
    )

    default_view = models.CharField(
        max_length=20,
        choices=[
            ('list', 'Lista'),
            ('grid', 'Cuadrícula'),
            ('calendar', 'Calendario'),
        ],
        default='list',
        verbose_name='Vista por Defecto'
    )

    # Configuración adicional (JSON)
    custom_settings = models.JSONField(
        default=dict,
        blank=True,
        verbose_name='Configuraciones Personalizadas'
    )

    class Meta:
        db_table = 'user_preferences'
        verbose_name = 'Preferencia de Usuario'
        verbose_name_plural = 'Preferencias de Usuarios'

    def __str__(self):
        return f"Preferencias de {self.user.get_full_name()}"


class AppSetting(BaseModel):
    """
    Configuración general de la aplicación.

    Configuraciones globales que afectan a toda la aplicación.

    Atributos:
        key: Clave única de la configuración
        value: Valor de la configuración
        value_type: Tipo de dato del valor
        category: Categoría de la configuración
        description: Descripción
        is_public: Si es visible para usuarios no admin
        is_editable: Si puede ser editada por admin
    """

    VALUE_TYPES = [
        ('string', 'Texto'),
        ('integer', 'Número Entero'),
        ('float', 'Número Decimal'),
        ('boolean', 'Booleano'),
        ('json', 'JSON'),
    ]

    CATEGORY_CHOICES = [
        ('general', 'General'),
        ('security', 'Seguridad'),
        ('email', 'Email'),
        ('notifications', 'Notificaciones'),
        ('storage', 'Almacenamiento'),
        ('api', 'API'),
        ('features', 'Características'),
    ]

    key = models.CharField(
        max_length=100,
        unique=True,
        db_index=True,
        verbose_name='Clave',
        help_text='Identificador único de la configuración'
    )

    value = models.TextField(
        verbose_name='Valor',
        help_text='Valor de la configuración (almacenado como texto)'
    )

    value_type = models.CharField(
        max_length=20,
        choices=VALUE_TYPES,
        default='string',
        verbose_name='Tipo de Valor'
    )

    category = models.CharField(
        max_length=50,
        choices=CATEGORY_CHOICES,
        default='general',
        verbose_name='Categoría'
    )

    description = models.TextField(
        blank=True,
        verbose_name='Descripción',
        help_text='Descripción de la configuración'
    )

    is_public = models.BooleanField(
        default=False,
        verbose_name='Pública',
        help_text='Si es visible para usuarios no admin'
    )

    is_editable = models.BooleanField(
        default=True,
        verbose_name='Editable',
        help_text='Si puede ser editada'
    )

    class Meta:
        db_table = 'app_settings'
        verbose_name = 'Configuración de Aplicación'
        verbose_name_plural = 'Configuraciones de Aplicación'
        ordering = ['category', 'key']

    def __str__(self):
        return f"{self.key} = {self.value}"

    def get_typed_value(self):
        """
        Retorna el valor convertido a su tipo correcto.

        Returns:
            El valor en su tipo original
        """
        import json

        if self.value_type == 'integer':
            return int(self.value)
        elif self.value_type == 'float':
            return float(self.value)
        elif self.value_type == 'boolean':
            return self.value.lower() in ['true', '1', 'yes']
        elif self.value_type == 'json':
            return json.loads(self.value)
        else:
            return self.value

    def set_typed_value(self, value):
        """
        Establece el valor convirtiendo al tipo correcto.

        Args:
            value: Valor a establecer
        """
        import json

        if self.value_type == 'json':
            self.value = json.dumps(value)
        else:
            self.value = str(value)


class TourSetting(BaseModel):
    """
    Configuración específica de un tour.

    Atributos:
        tour: Tour
        setting_type: Tipo de configuración
        key: Clave de la configuración
        value: Valor
        description: Descripción
    """

    SETTING_TYPES = [
        ('general', 'General'),
        ('budget', 'Presupuesto'),
        ('scheduling', 'Programación'),
        ('communication', 'Comunicación'),
        ('reporting', 'Reportes'),
    ]

    tour = models.ForeignKey(
        'tours.Tour',
        on_delete=models.CASCADE,
        related_name='tour_settings',
        verbose_name='Tour'
    )

    setting_type = models.CharField(
        max_length=50,
        choices=SETTING_TYPES,
        default='general',
        verbose_name='Tipo de Configuración'
    )

    key = models.CharField(
        max_length=100,
        verbose_name='Clave',
        help_text='Identificador de la configuración'
    )

    value = models.TextField(
        verbose_name='Valor'
    )

    description = models.TextField(
        blank=True,
        verbose_name='Descripción'
    )

    class Meta:
        db_table = 'tour_settings'
        verbose_name = 'Configuración de Tour'
        verbose_name_plural = 'Configuraciones de Tours'
        ordering = ['tour', 'setting_type', 'key']
        unique_together = [['tour', 'key']]

    def __str__(self):
        return f"{self.tour.name} - {self.key}"


class NotificationPreference(TimeStampedModel):
    """
    Preferencias de notificaciones por tipo.

    Permite configurar granularmente qué notificaciones recibir.

    Atributos:
        user: Usuario
        notification_type: Tipo de notificación
        email_enabled: Si recibe por email
        push_enabled: Si recibe push
        sms_enabled: Si recibe SMS
        in_app_enabled: Si recibe en la app
    """

    NOTIFICATION_TYPES = [
        ('event_created', 'Evento Creado'),
        ('event_updated', 'Evento Actualizado'),
        ('event_cancelled', 'Evento Cancelado'),
        ('event_reminder', 'Recordatorio de Evento'),
        ('flight_update', 'Actualización de Vuelo'),
        ('message_received', 'Mensaje Recibido'),
        ('mention', 'Mencionado'),
        ('report_ready', 'Reporte Listo'),
        ('wallet_pass_issued', 'Pase Digital Emitido'),
        ('tour_update', 'Actualización de Tour'),
    ]

    user = models.ForeignKey(
        'authentication.User',
        on_delete=models.CASCADE,
        related_name='notification_preferences',
        verbose_name='Usuario'
    )

    notification_type = models.CharField(
        max_length=50,
        choices=NOTIFICATION_TYPES,
        verbose_name='Tipo de Notificación'
    )

    email_enabled = models.BooleanField(
        default=True,
        verbose_name='Email Habilitado'
    )

    push_enabled = models.BooleanField(
        default=True,
        verbose_name='Push Habilitado'
    )

    sms_enabled = models.BooleanField(
        default=False,
        verbose_name='SMS Habilitado'
    )

    in_app_enabled = models.BooleanField(
        default=True,
        verbose_name='En App Habilitado'
    )

    class Meta:
        db_table = 'notification_preferences'
        verbose_name = 'Preferencia de Notificación'
        verbose_name_plural = 'Preferencias de Notificaciones'
        unique_together = [['user', 'notification_type']]

    def __str__(self):
        return f"{self.user.get_full_name()} - {self.get_notification_type_display()}"


class IntegrationSetting(BaseModel):
    """
    Configuración de integraciones externas.

    Atributos:
        integration_type: Tipo de integración
        name: Nombre de la integración
        api_key: API Key (encriptada)
        api_secret: API Secret (encriptado)
        webhook_url: URL de webhook
        is_active: Si está activa
        config: Configuración adicional
        tour: Tour específico (opcional)
    """

    INTEGRATION_TYPES = [
        ('email', 'Email (SMTP)'),
        ('sms', 'SMS'),
        ('calendar', 'Calendario'),
        ('storage', 'Almacenamiento'),
        ('payment', 'Pagos'),
        ('analytics', 'Analytics'),
        ('social', 'Redes Sociales'),
        ('api', 'API Externa'),
    ]

    integration_type = models.CharField(
        max_length=50,
        choices=INTEGRATION_TYPES,
        verbose_name='Tipo de Integración'
    )

    name = models.CharField(
        max_length=100,
        verbose_name='Nombre',
        help_text='Nombre identificativo de la integración'
    )

    api_key = models.CharField(
        max_length=500,
        blank=True,
        verbose_name='API Key',
        help_text='Clave API (se almacena encriptada)'
    )

    api_secret = models.CharField(
        max_length=500,
        blank=True,
        verbose_name='API Secret',
        help_text='Secret API (se almacena encriptado)'
    )

    webhook_url = models.URLField(
        blank=True,
        verbose_name='URL de Webhook'
    )

    is_active = models.BooleanField(
        default=True,
        verbose_name='Activa'
    )

    config = models.JSONField(
        default=dict,
        blank=True,
        verbose_name='Configuración',
        help_text='Configuración adicional de la integración'
    )

    # Integración global o específica de tour
    tour = models.ForeignKey(
        'tours.Tour',
        on_delete=models.CASCADE,
        related_name='integrations',
        null=True,
        blank=True,
        verbose_name='Tour',
        help_text='Tour específico (vacío para global)'
    )

    created_by = models.ForeignKey(
        'authentication.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_integrations',
        verbose_name='Creado por'
    )

    class Meta:
        db_table = 'integration_settings'
        verbose_name = 'Configuración de Integración'
        verbose_name_plural = 'Configuraciones de Integraciones'
        ordering = ['integration_type', 'name']

    def __str__(self):
        return f"{self.name} ({self.get_integration_type_display()})"


class FeatureFlag(BaseModel):
    """
    Feature flags para activar/desactivar características.

    Atributos:
        name: Nombre de la característica
        key: Clave única
        description: Descripción
        is_enabled: Si está habilitada
        rollout_percentage: Porcentaje de rollout
        enabled_for_tours: Tours específicos habilitados
        enabled_for_users: Usuarios específicos habilitados
    """

    name = models.CharField(
        max_length=100,
        verbose_name='Nombre',
        help_text='Nombre descriptivo de la característica'
    )

    key = models.CharField(
        max_length=100,
        unique=True,
        db_index=True,
        verbose_name='Clave',
        help_text='Identificador único de la característica'
    )

    description = models.TextField(
        blank=True,
        verbose_name='Descripción'
    )

    is_enabled = models.BooleanField(
        default=False,
        verbose_name='Habilitada',
        help_text='Si la característica está habilitada globalmente'
    )

    rollout_percentage = models.PositiveIntegerField(
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        verbose_name='Porcentaje de Rollout',
        help_text='Porcentaje de usuarios que tienen acceso (0-100)'
    )

    # Habilitación selectiva
    enabled_for_tours = models.ManyToManyField(
        'tours.Tour',
        blank=True,
        related_name='enabled_features',
        verbose_name='Habilitado para Tours'
    )

    enabled_for_users = models.ManyToManyField(
        'authentication.User',
        blank=True,
        related_name='enabled_features',
        verbose_name='Habilitado para Usuarios'
    )

    class Meta:
        db_table = 'feature_flags'
        verbose_name = 'Feature Flag'
        verbose_name_plural = 'Feature Flags'
        ordering = ['name']

    def __str__(self):
        status = "✓" if self.is_enabled else "✗"
        return f"{status} {self.name}"

    def is_enabled_for_user(self, user):
        """
        Verifica si la característica está habilitada para un usuario.

        Args:
            user: Usuario

        Returns:
            bool: Si está habilitada
        """
        # Si está globalmente habilitada
        if self.is_enabled:
            return True

        # Si el usuario está en la lista específica
        if self.enabled_for_users.filter(id=user.id).exists():
            return True

        # Verificar rollout percentage
        if self.rollout_percentage > 0:
            # Hash del user ID para determinar si entra en el porcentaje
            import hashlib
            hash_value = int(hashlib.md5(str(user.id).encode()).hexdigest(), 16)
            return (hash_value % 100) < self.rollout_percentage

        return False

    def is_enabled_for_tour(self, tour):
        """
        Verifica si la característica está habilitada para un tour.

        Args:
            tour: Tour

        Returns:
            bool: Si está habilitada
        """
        if self.is_enabled:
            return True

        return self.enabled_for_tours.filter(id=tour.id).exists()
