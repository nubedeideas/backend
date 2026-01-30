"""
Modelos para el módulo de Suscripciones de Giras.

Gestiona planes, suscripciones de usuarios, pagos y registro de uso de notificaciones.
"""

from django.db import models
from django.core.validators import MinValueValidator
from django.utils import timezone
from apps.core.models import BaseModel, TimeStampedModel


class Plan(BaseModel):
    """
    Define los planes de suscripción disponibles.

    Cada plan tiene límites de notificaciones y características específicas.

    Atributos:
        code: Identificador único del plan (free, starter, pro, enterprise)
        name: Nombre visible del plan
        description: Descripción del plan
        monthly_notification_limit: Límite mensual de notificaciones (0 = ilimitado)
        price_monthly: Precio mensual en USD
        price_yearly: Precio anual en USD
        currency: Moneda del precio
        features: Características del plan en formato JSON
        is_active: Si el plan está disponible para nuevas suscripciones
        is_default: Plan asignado automáticamente a nuevos usuarios
        display_order: Orden de visualización
    """

    PLAN_CODES = [
        ('free', 'Free'),
        ('starter', 'Starter'),
        ('pro', 'Pro'),
        ('enterprise', 'Enterprise'),
    ]

    # Identificación
    code = models.CharField(
        max_length=20,
        choices=PLAN_CODES,
        unique=True,
        db_index=True,
        verbose_name='Código del Plan',
        help_text='Identificador único del plan'
    )
    name = models.CharField(
        max_length=100,
        verbose_name='Nombre',
        help_text='Nombre visible del plan'
    )
    description = models.TextField(
        blank=True,
        verbose_name='Descripción',
        help_text='Descripción detallada del plan'
    )

    # Límites de notificaciones
    monthly_notification_limit = models.PositiveIntegerField(
        default=100,
        validators=[MinValueValidator(0)],
        verbose_name='Límite mensual de notificaciones',
        help_text='0 = ilimitado'
    )

    # Precios
    price_monthly = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        verbose_name='Precio mensual',
        help_text='Precio mensual en USD'
    )
    price_yearly = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        verbose_name='Precio anual',
        help_text='Precio anual en USD (con descuento)'
    )
    currency = models.CharField(
        max_length=3,
        default='USD',
        verbose_name='Moneda'
    )

    # Características adicionales
    features = models.JSONField(
        default=dict,
        blank=True,
        verbose_name='Características',
        help_text='Características del plan en formato JSON'
    )

    # Estado
    is_active = models.BooleanField(
        default=True,
        verbose_name='Activo',
        help_text='Si el plan está disponible para nuevas suscripciones'
    )
    is_default = models.BooleanField(
        default=False,
        verbose_name='Plan por defecto',
        help_text='Plan asignado automáticamente a nuevos usuarios'
    )

    # Orden de visualización
    display_order = models.PositiveIntegerField(
        default=0,
        verbose_name='Orden de visualización'
    )

    class Meta:
        db_table = 'subscription_plans'
        verbose_name = 'Plan'
        verbose_name_plural = 'Planes'
        ordering = ['display_order', 'price_monthly']

    def __str__(self):
        return f"{self.name} ({self.code})"

    def has_unlimited_notifications(self):
        """Verifica si el plan tiene notificaciones ilimitadas."""
        return self.monthly_notification_limit == 0

    @classmethod
    def get_default_plan(cls):
        """Retorna el plan por defecto."""
        return cls.objects.filter(is_default=True, is_active=True).first()

    @classmethod
    def get_free_plan(cls):
        """Retorna el plan gratuito."""
        return cls.objects.filter(code='free', is_active=True).first()


class Subscription(BaseModel):
    """
    Suscripción activa de un usuario a un plan.

    Controla el período de facturación y estado de la suscripción.

    Atributos:
        user: Usuario suscrito
        plan: Plan contratado
        status: Estado de la suscripción
        billing_period: Período de facturación (mensual/anual)
        current_period_start: Inicio del período actual
        current_period_end: Fin del período actual
        notifications_used: Notificaciones usadas en el período actual
        trial_end: Fin del período de prueba
        cancelled_at: Fecha de cancelación
        external_subscription_id: ID en el sistema de pagos externo
        metadata: Datos adicionales
    """

    STATUS_CHOICES = [
        ('active', 'Activa'),
        ('past_due', 'Pago pendiente'),
        ('cancelled', 'Cancelada'),
        ('expired', 'Expirada'),
        ('trial', 'Prueba'),
    ]

    BILLING_PERIOD_CHOICES = [
        ('monthly', 'Mensual'),
        ('yearly', 'Anual'),
    ]

    # Relaciones
    user = models.OneToOneField(
        'authentication.User',
        on_delete=models.CASCADE,
        related_name='subscription',
        verbose_name='Usuario'
    )
    plan = models.ForeignKey(
        Plan,
        on_delete=models.PROTECT,
        related_name='subscriptions',
        verbose_name='Plan'
    )

    # Estado
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='active',
        db_index=True,
        verbose_name='Estado'
    )

    # Período de facturación
    billing_period = models.CharField(
        max_length=10,
        choices=BILLING_PERIOD_CHOICES,
        default='monthly',
        verbose_name='Período de facturación'
    )

    # Fechas del período actual
    current_period_start = models.DateTimeField(
        verbose_name='Inicio del período actual',
        help_text='Fecha de inicio del período de facturación actual'
    )
    current_period_end = models.DateTimeField(
        verbose_name='Fin del período actual',
        db_index=True,
        help_text='Fecha de fin del período de facturación actual'
    )

    # Contador de notificaciones del período actual
    notifications_used = models.PositiveIntegerField(
        default=0,
        verbose_name='Notificaciones usadas',
        help_text='Notificaciones enviadas en el período actual'
    )

    # Fechas de control
    trial_end = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Fin del período de prueba'
    )
    cancelled_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Fecha de cancelación'
    )

    # Referencia externa (sistema de pagos)
    external_subscription_id = models.CharField(
        max_length=255,
        blank=True,
        null=True,
        db_index=True,
        verbose_name='ID externo de suscripción',
        help_text='ID en el sistema de pagos externo'
    )

    # Metadata
    metadata = models.JSONField(
        default=dict,
        blank=True,
        verbose_name='Metadata adicional'
    )

    class Meta:
        db_table = 'subscriptions'
        verbose_name = 'Suscripción'
        verbose_name_plural = 'Suscripciones'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'status']),
            models.Index(fields=['current_period_end', 'status']),
        ]

    def __str__(self):
        return f"{self.user.email} - {self.plan.name} ({self.status})"

    def is_active(self):
        """Verifica si la suscripción está activa."""
        return (
            self.status == 'active' and
            self.current_period_end > timezone.now()
        )

    def can_send_notification(self):
        """
        Verifica si el usuario puede enviar más notificaciones.

        Returns:
            tuple: (puede_enviar: bool, razón: str)
        """
        if not self.is_active():
            return False, 'La suscripción no está activa'

        if self.plan.has_unlimited_notifications():
            return True, 'Plan ilimitado'

        if self.notifications_used >= self.plan.monthly_notification_limit:
            return False, f'Límite de {self.plan.monthly_notification_limit} notificaciones alcanzado'

        return True, 'OK'

    def get_remaining_notifications(self):
        """Retorna el número de notificaciones restantes."""
        if self.plan.has_unlimited_notifications():
            return float('inf')
        return max(0, self.plan.monthly_notification_limit - self.notifications_used)

    def increment_notification_count(self, count=1):
        """Incrementa el contador de notificaciones."""
        self.notifications_used += count
        self.save(update_fields=['notifications_used', 'updated_at'])

    def reset_notification_count(self):
        """Reinicia el contador de notificaciones (inicio de nuevo período)."""
        self.notifications_used = 0
        self.save(update_fields=['notifications_used', 'updated_at'])

    def get_usage_percentage(self):
        """Retorna el porcentaje de uso de notificaciones."""
        if self.plan.has_unlimited_notifications():
            return 0
        if self.plan.monthly_notification_limit == 0:
            return 0
        return round((self.notifications_used / self.plan.monthly_notification_limit) * 100, 2)


class NotificationUsageLog(BaseModel):
    """
    Registro detallado del uso de notificaciones.

    Permite auditar y analizar el consumo de notificaciones por usuario y por tour.

    Atributos:
        subscription: Suscripción asociada
        notification: Notificación enviada
        tour: Tour asociado (para tracking por tour)
        recipients_count: Número de destinatarios
        plan_code: Plan al momento del envío
        notifications_used_before: Contador antes del envío
        notifications_used_after: Contador después del envío
        monthly_limit: Límite mensual al momento del envío
        period_start: Inicio del período
        period_end: Fin del período
    """

    subscription = models.ForeignKey(
        Subscription,
        on_delete=models.CASCADE,
        related_name='usage_logs',
        verbose_name='Suscripción'
    )
    notification = models.ForeignKey(
        'notifications.Notification',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='usage_logs',
        verbose_name='Notificación'
    )
    tour = models.ForeignKey(
        'tours.Tour',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='notification_usage_logs',
        verbose_name='Tour',
        help_text='Tour asociado a esta notificación'
    )

    # Conteo
    recipients_count = models.PositiveIntegerField(
        default=1,
        verbose_name='Número de destinatarios',
        help_text='Cada destinatario cuenta como una notificación'
    )

    # Snapshot del estado al momento del envío
    plan_code = models.CharField(
        max_length=20,
        verbose_name='Plan al momento del envío'
    )
    notifications_used_before = models.PositiveIntegerField(
        verbose_name='Notificaciones usadas antes'
    )
    notifications_used_after = models.PositiveIntegerField(
        verbose_name='Notificaciones usadas después'
    )
    monthly_limit = models.PositiveIntegerField(
        verbose_name='Límite mensual al momento'
    )

    # Período
    period_start = models.DateTimeField(
        verbose_name='Inicio del período'
    )
    period_end = models.DateTimeField(
        verbose_name='Fin del período'
    )

    # Canal de notificación
    channel = models.CharField(
        max_length=20,
        blank=True,
        verbose_name='Canal',
        help_text='Canal de envío (email, sms, push, etc.)'
    )

    class Meta:
        db_table = 'notification_usage_logs'
        verbose_name = 'Registro de Uso de Notificación'
        verbose_name_plural = 'Registros de Uso de Notificaciones'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['subscription', 'created_at']),
            models.Index(fields=['tour', 'created_at']),
        ]

    def __str__(self):
        tour_name = self.tour.name if self.tour else 'Sin tour'
        return f"{self.subscription.user.email} - {tour_name} - {self.recipients_count} notif. - {self.created_at}"


class Payment(BaseModel):
    """
    Registro de pagos recibidos via webhook externo.

    Almacena información de cada transacción de pago.

    Atributos:
        subscription: Suscripción asociada
        user: Usuario que realizó el pago
        amount: Monto del pago
        currency: Moneda
        status: Estado del pago
        external_payment_id: ID del pago en sistema externo
        authorization_code: Código de autorización
        payment_date: Fecha del pago
        processed_at: Fecha de procesamiento del webhook
        webhook_payload: Datos crudos del webhook
        notes: Notas adicionales
    """

    STATUS_CHOICES = [
        ('pending', 'Pendiente'),
        ('completed', 'Completado'),
        ('failed', 'Fallido'),
        ('refunded', 'Reembolsado'),
    ]

    # Relaciones
    subscription = models.ForeignKey(
        Subscription,
        on_delete=models.CASCADE,
        related_name='payments',
        verbose_name='Suscripción'
    )
    user = models.ForeignKey(
        'authentication.User',
        on_delete=models.CASCADE,
        related_name='payments',
        verbose_name='Usuario'
    )

    # Datos del pago
    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name='Monto'
    )
    currency = models.CharField(
        max_length=3,
        default='USD',
        verbose_name='Moneda'
    )

    # Estado
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        db_index=True,
        verbose_name='Estado'
    )

    # Datos del sistema externo
    external_payment_id = models.CharField(
        max_length=255,
        unique=True,
        db_index=True,
        verbose_name='ID de pago externo',
        help_text='ID del pago en el sistema externo'
    )
    authorization_code = models.CharField(
        max_length=255,
        blank=True,
        verbose_name='Código de autorización',
        help_text='Código de autorización del procesador de pagos'
    )

    # Fechas
    payment_date = models.DateTimeField(
        verbose_name='Fecha del pago',
        help_text='Fecha en que se realizó el pago en el sistema externo'
    )
    processed_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Fecha de procesamiento',
        help_text='Fecha en que se procesó el webhook'
    )

    # Datos crudos del webhook
    webhook_payload = models.JSONField(
        default=dict,
        verbose_name='Payload del webhook',
        help_text='Datos crudos recibidos del webhook'
    )

    # Notas
    notes = models.TextField(
        blank=True,
        verbose_name='Notas'
    )

    class Meta:
        db_table = 'payments'
        verbose_name = 'Pago'
        verbose_name_plural = 'Pagos'
        ordering = ['-payment_date']
        indexes = [
            models.Index(fields=['user', 'status']),
            models.Index(fields=['payment_date']),
            models.Index(fields=['external_payment_id']),
        ]

    def __str__(self):
        return f"{self.user.email} - ${self.amount} - {self.status}"

    def is_completed(self):
        """Verifica si el pago fue completado."""
        return self.status == 'completed'
