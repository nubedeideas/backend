"""
Modelos de autenticación para Giras.

Define el modelo User personalizado y modelos relacionados con autenticación.
"""

from django.db import models
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin, BaseUserManager
from django.utils import timezone
from django.core.validators import validate_email
from datetime import timedelta
from apps.core.models import BaseModel
from apps.core.utils import generate_secure_token
import logging

logger = logging.getLogger(__name__)


class UserManager(BaseUserManager):
    """
    Manager personalizado para el modelo User.

    Maneja creación de usuarios normales y superusuarios.
    """

    def create_user(self, email, password=None, **extra_fields):
        """
        Crea y guarda un usuario normal.

        Args:
            email: Email del usuario
            password: Contraseña (opcional para magic link)
            **extra_fields: Campos adicionales

        Returns:
            User: Usuario creado

        Raises:
            ValueError: Si el email no es válido
        """
        if not email:
            raise ValueError('El usuario debe tener un email')

        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)

        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()

        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        """
        Crea y guarda un superusuario.

        Args:
            email: Email del superusuario
            password: Contraseña
            **extra_fields: Campos adicionales

        Returns:
            User: Superusuario creado
        """
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)

        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser must have is_staff=True')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser must have is_superuser=True')

        return self.create_user(email, password, **extra_fields)

    def get_by_natural_key(self, email):
        """
        Obtiene un usuario por su natural key (email).

        Args:
            email: Email del usuario

        Returns:
            User: Usuario encontrado
        """
        return self.get(email__iexact=email)


class User(AbstractBaseUser, PermissionsMixin, BaseModel):
    """
    Modelo User personalizado para Giras.

    Hereda de:
        - AbstractBaseUser (autenticación Django)
        - PermissionsMixin (permisos Django)
        - BaseModel (uuid, timestamps, soft delete)

    Características:
        - Autenticación por email (no username)
        - Soporte para Magic Link (sin contraseña)
        - Integración con Google OAuth
        - Integración con Telegram
        - Perfil extensible

    Campos principales:
        - email: Identificador único
        - first_name, last_name: Nombre completo
        - phone_number: Teléfono (opcional)
        - avatar: Foto de perfil
        - google_id: ID de Google (OAuth)
        - telegram_id: ID de Telegram
        - timezone: Zona horaria del usuario
    """

    # ==================== Campos Básicos ====================

    email = models.EmailField(
        verbose_name='Email',
        unique=True,
        db_index=True,
        validators=[validate_email],
        help_text='Email único del usuario'
    )
    first_name = models.CharField(
        verbose_name='Nombre',
        max_length=150,
        blank=True,
        help_text='Nombre del usuario'
    )
    last_name = models.CharField(
        verbose_name='Apellidos',
        max_length=150,
        blank=True,
        help_text='Apellidos del usuario'
    )
    phone_number = models.CharField(
        verbose_name='Teléfono',
        max_length=20,
        blank=True,
        null=True,
        help_text='Número de teléfono en formato internacional'
    )

    # ==================== Perfil ====================

    avatar = models.ImageField(
        verbose_name='Avatar',
        upload_to='avatars/',
        blank=True,
        null=True,
        help_text='Foto de perfil del usuario'
    )
    bio = models.TextField(
        verbose_name='Biografía',
        blank=True,
        max_length=500,
        help_text='Biografía corta del usuario'
    )
    timezone = models.CharField(
        verbose_name='Zona horaria',
        max_length=50,
        default='UTC',
        help_text='Zona horaria preferida del usuario'
    )
    language = models.CharField(
        verbose_name='Idioma',
        max_length=10,
        default='es',
        choices=[
            ('es', 'Español'),
            ('en', 'English'),
        ],
        help_text='Idioma preferido de la interfaz'
    )

    # ==================== Integraciones ====================

    google_id = models.CharField(
        verbose_name='Google ID',
        max_length=255,
        blank=True,
        null=True,
        unique=True,
        db_index=True,
        help_text='ID de Google (OAuth 2.0)'
    )
    google_access_token = models.TextField(
        verbose_name='Google Access Token',
        blank=True,
        null=True,
        help_text='Token de acceso de Google (encriptado)'
    )
    google_refresh_token = models.TextField(
        verbose_name='Google Refresh Token',
        blank=True,
        null=True,
        help_text='Token de refresh de Google (encriptado)'
    )
    telegram_id = models.BigIntegerField(
        verbose_name='Telegram ID',
        blank=True,
        null=True,
        unique=True,
        db_index=True,
        help_text='ID de usuario de Telegram'
    )
    telegram_username = models.CharField(
        verbose_name='Telegram Username',
        max_length=255,
        blank=True,
        null=True,
        help_text='Username de Telegram'
    )

    # ==================== Estado y Permisos ====================

    is_active = models.BooleanField(
        verbose_name='Activo',
        default=True,
        help_text='Indica si el usuario puede iniciar sesión'
    )
    is_staff = models.BooleanField(
        verbose_name='Staff',
        default=False,
        help_text='Indica si el usuario puede acceder al admin'
    )
    is_verified = models.BooleanField(
        verbose_name='Email verificado',
        default=False,
        db_index=True,
        help_text='Indica si el email ha sido verificado'
    )

    # ==================== Metadata ====================

    last_login_ip = models.GenericIPAddressField(
        verbose_name='Última IP de login',
        blank=True,
        null=True,
        help_text='IP del último inicio de sesión'
    )
    email_verified_at = models.DateTimeField(
        verbose_name='Fecha verificación email',
        blank=True,
        null=True,
        help_text='Fecha y hora de verificación del email'
    )

    # ==================== Configuración del Manager ====================

    objects = UserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []  # Email ya es requerido por USERNAME_FIELD

    class Meta:
        verbose_name = 'Usuario'
        verbose_name_plural = 'Usuarios'
        db_table = 'users'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['email', 'is_active']),
            models.Index(fields=['google_id']),
            models.Index(fields=['telegram_id']),
        ]

    def __str__(self):
        """
        Representación en string del usuario.

        Returns:
            str: Email del usuario
        """
        return self.email

    def get_full_name(self):
        """
        Retorna el nombre completo del usuario.

        Returns:
            str: Nombre completo
        """
        full_name = f"{self.first_name} {self.last_name}".strip()
        return full_name if full_name else self.email

    def get_short_name(self):
        """
        Retorna el nombre corto del usuario.

        Returns:
            str: Primer nombre o email
        """
        return self.first_name if self.first_name else self.email

    def verify_email(self):
        """
        Marca el email como verificado.
        """
        self.is_verified = True
        self.email_verified_at = timezone.now()
        self.save(update_fields=['is_verified', 'email_verified_at'])
        logger.info(f"User {self.email} verified email")

    def has_google_auth(self):
        """
        Verifica si el usuario tiene autenticación con Google.

        Returns:
            bool: True si tiene Google auth configurado
        """
        return bool(self.google_id and self.google_refresh_token)

    def has_telegram_auth(self):
        """
        Verifica si el usuario tiene autenticación con Telegram.

        Returns:
            bool: True si tiene Telegram auth configurado
        """
        return bool(self.telegram_id)


class MagicLink(BaseModel):
    """
    Modelo para Magic Links (autenticación sin contraseña).

    Un magic link es un token único enviado por email que permite
    al usuario iniciar sesión sin contraseña.

    Características:
        - Token único y seguro
        - Expiración configurable (default: 15 minutos)
        - Un solo uso
        - Asociado a un email (no necesariamente usuario existente)
    """

    email = models.EmailField(
        verbose_name='Email',
        db_index=True,
        validators=[validate_email],
        help_text='Email al que se envió el magic link'
    )
    token = models.CharField(
        verbose_name='Token',
        max_length=255,
        unique=True,
        db_index=True,
        help_text='Token único del magic link'
    )
    expires_at = models.DateTimeField(
        verbose_name='Expira en',
        db_index=True,
        help_text='Fecha y hora de expiración del token'
    )
    used_at = models.DateTimeField(
        verbose_name='Usado en',
        blank=True,
        null=True,
        help_text='Fecha y hora en que se usó el token'
    )
    is_used = models.BooleanField(
        verbose_name='Usado',
        default=False,
        db_index=True,
        help_text='Indica si el token ya fue usado'
    )
    ip_address = models.GenericIPAddressField(
        verbose_name='IP',
        blank=True,
        null=True,
        help_text='IP desde donde se solicitó el magic link'
    )
    user_agent = models.TextField(
        verbose_name='User Agent',
        blank=True,
        help_text='User agent del navegador'
    )

    class Meta:
        verbose_name = 'Magic Link'
        verbose_name_plural = 'Magic Links'
        db_table = 'magic_links'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['email', 'is_used']),
            models.Index(fields=['token', 'expires_at']),
        ]

    def __str__(self):
        """
        Representación en string del magic link.

        Returns:
            str: Email y estado
        """
        status = "usado" if self.is_used else "activo" if self.is_valid() else "expirado"
        return f"MagicLink: {self.email} ({status})"

    @classmethod
    def create_for_email(cls, email, ip_address=None, user_agent=None):
        """
        Crea un nuevo magic link para un email.

        Args:
            email: Email del destinatario
            ip_address: IP del solicitante (opcional)
            user_agent: User agent del navegador (opcional)

        Returns:
            MagicLink: Instancia del magic link creado
        """
        token = generate_secure_token(length=32)
        expires_at = timezone.now() + timedelta(minutes=15)  # 15 minutos

        magic_link = cls.objects.create(
            email=email,
            token=token,
            expires_at=expires_at,
            ip_address=ip_address,
            user_agent=user_agent
        )

        logger.info(f"Magic link created for {email}")
        return magic_link

    def is_valid(self):
        """
        Verifica si el magic link es válido.

        Returns:
            bool: True si el link es válido (no usado y no expirado)
        """
        if self.is_used:
            return False

        if timezone.now() > self.expires_at:
            return False

        return True

    def mark_as_used(self):
        """
        Marca el magic link como usado.
        """
        self.is_used = True
        self.used_at = timezone.now()
        self.save(update_fields=['is_used', 'used_at'])
        logger.info(f"Magic link used for {self.email}")


class Session(BaseModel):
    """
    Modelo para sesiones de usuario.

    Tracking de sesiones activas para seguridad y analytics.

    Características:
        - Múltiples sesiones por usuario (diferentes dispositivos)
        - Tracking de IP y user agent
        - Renovación de tokens
        - Cierre de sesión remoto
    """

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='sessions',
        verbose_name='Usuario',
        help_text='Usuario dueño de la sesión'
    )
    refresh_token = models.CharField(
        verbose_name='Refresh Token',
        max_length=255,
        unique=True,
        db_index=True,
        help_text='JWT refresh token'
    )
    ip_address = models.GenericIPAddressField(
        verbose_name='IP',
        help_text='IP de la sesión'
    )
    user_agent = models.TextField(
        verbose_name='User Agent',
        blank=True,
        help_text='User agent del navegador'
    )
    device_name = models.CharField(
        verbose_name='Dispositivo',
        max_length=255,
        blank=True,
        help_text='Nombre del dispositivo (ej: Chrome on macOS)'
    )
    last_activity = models.DateTimeField(
        verbose_name='Última actividad',
        auto_now=True,
        db_index=True,
        help_text='Fecha de última actividad'
    )
    is_active = models.BooleanField(
        verbose_name='Activa',
        default=True,
        db_index=True,
        help_text='Indica si la sesión está activa'
    )
    expires_at = models.DateTimeField(
        verbose_name='Expira en',
        db_index=True,
        help_text='Fecha de expiración de la sesión'
    )

    class Meta:
        verbose_name = 'Sesión'
        verbose_name_plural = 'Sesiones'
        db_table = 'sessions'
        ordering = ['-last_activity']
        indexes = [
            models.Index(fields=['user', 'is_active']),
            models.Index(fields=['refresh_token']),
        ]

    def __str__(self):
        """
        Representación en string de la sesión.

        Returns:
            str: Usuario y dispositivo
        """
        return f"Session: {self.user.email} - {self.device_name}"

    def is_expired(self):
        """
        Verifica si la sesión ha expirado.

        Returns:
            bool: True si la sesión expiró
        """
        return timezone.now() > self.expires_at

    def terminate(self):
        """
        Termina la sesión.
        """
        self.is_active = False
        self.save(update_fields=['is_active'])
        logger.info(f"Session terminated for user {self.user.email}")

    def refresh(self):
        """
        Renueva la sesión extendiendo su expiración.
        """
        self.expires_at = timezone.now() + timedelta(days=7)
        self.save(update_fields=['expires_at'])
