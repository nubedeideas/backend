"""
Migración inicial para el módulo de Suscripciones.

Crea las tablas:
    - subscription_plans (Plan)
    - subscriptions (Subscription)
    - notification_usage_logs (NotificationUsageLog)
    - payments (Payment)
"""

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion
import django.core.validators
import uuid


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('notifications', '0001_initial'),
        ('tours', '0001_initial'),
    ]

    operations = [
        # Plan
        migrations.CreateModel(
            name='Plan',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('uuid', models.UUIDField(default=uuid.uuid4, editable=False, unique=True, db_index=True)),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Fecha de creación')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='Fecha de actualización')),
                ('is_deleted', models.BooleanField(default=False, db_index=True, verbose_name='Eliminado')),
                ('deleted_at', models.DateTimeField(blank=True, null=True, verbose_name='Fecha de eliminación')),
                ('code', models.CharField(
                    choices=[('free', 'Free'), ('starter', 'Starter'), ('pro', 'Pro'), ('enterprise', 'Enterprise')],
                    db_index=True,
                    help_text='Identificador único del plan',
                    max_length=20,
                    unique=True,
                    verbose_name='Código del Plan'
                )),
                ('name', models.CharField(help_text='Nombre visible del plan', max_length=100, verbose_name='Nombre')),
                ('description', models.TextField(blank=True, help_text='Descripción detallada del plan', verbose_name='Descripción')),
                ('monthly_notification_limit', models.PositiveIntegerField(
                    default=100,
                    help_text='0 = ilimitado',
                    validators=[django.core.validators.MinValueValidator(0)],
                    verbose_name='Límite mensual de notificaciones'
                )),
                ('price_monthly', models.DecimalField(decimal_places=2, default=0, help_text='Precio mensual en USD', max_digits=10, verbose_name='Precio mensual')),
                ('price_yearly', models.DecimalField(decimal_places=2, default=0, help_text='Precio anual en USD (con descuento)', max_digits=10, verbose_name='Precio anual')),
                ('currency', models.CharField(default='USD', max_length=3, verbose_name='Moneda')),
                ('features', models.JSONField(blank=True, default=dict, help_text='Características del plan en formato JSON', verbose_name='Características')),
                ('is_active', models.BooleanField(default=True, help_text='Si el plan está disponible para nuevas suscripciones', verbose_name='Activo')),
                ('is_default', models.BooleanField(default=False, help_text='Plan asignado automáticamente a nuevos usuarios', verbose_name='Plan por defecto')),
                ('display_order', models.PositiveIntegerField(default=0, verbose_name='Orden de visualización')),
            ],
            options={
                'verbose_name': 'Plan',
                'verbose_name_plural': 'Planes',
                'db_table': 'subscription_plans',
                'ordering': ['display_order', 'price_monthly'],
            },
        ),

        # Subscription
        migrations.CreateModel(
            name='Subscription',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('uuid', models.UUIDField(default=uuid.uuid4, editable=False, unique=True, db_index=True)),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Fecha de creación')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='Fecha de actualización')),
                ('is_deleted', models.BooleanField(default=False, db_index=True, verbose_name='Eliminado')),
                ('deleted_at', models.DateTimeField(blank=True, null=True, verbose_name='Fecha de eliminación')),
                ('status', models.CharField(
                    choices=[('active', 'Activa'), ('past_due', 'Pago pendiente'), ('cancelled', 'Cancelada'), ('expired', 'Expirada'), ('trial', 'Prueba')],
                    db_index=True,
                    default='active',
                    max_length=20,
                    verbose_name='Estado'
                )),
                ('billing_period', models.CharField(
                    choices=[('monthly', 'Mensual'), ('yearly', 'Anual')],
                    default='monthly',
                    max_length=10,
                    verbose_name='Período de facturación'
                )),
                ('current_period_start', models.DateTimeField(help_text='Fecha de inicio del período de facturación actual', verbose_name='Inicio del período actual')),
                ('current_period_end', models.DateTimeField(db_index=True, help_text='Fecha de fin del período de facturación actual', verbose_name='Fin del período actual')),
                ('notifications_used', models.PositiveIntegerField(default=0, help_text='Notificaciones enviadas en el período actual', verbose_name='Notificaciones usadas')),
                ('trial_end', models.DateTimeField(blank=True, null=True, verbose_name='Fin del período de prueba')),
                ('cancelled_at', models.DateTimeField(blank=True, null=True, verbose_name='Fecha de cancelación')),
                ('external_subscription_id', models.CharField(blank=True, db_index=True, help_text='ID en el sistema de pagos externo', max_length=255, null=True, verbose_name='ID externo de suscripción')),
                ('metadata', models.JSONField(blank=True, default=dict, verbose_name='Metadata adicional')),
                ('plan', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='subscriptions', to='subscriptions.plan', verbose_name='Plan')),
                ('user', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='subscription', to=settings.AUTH_USER_MODEL, verbose_name='Usuario')),
            ],
            options={
                'verbose_name': 'Suscripción',
                'verbose_name_plural': 'Suscripciones',
                'db_table': 'subscriptions',
                'ordering': ['-created_at'],
            },
        ),

        # NotificationUsageLog
        migrations.CreateModel(
            name='NotificationUsageLog',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('uuid', models.UUIDField(default=uuid.uuid4, editable=False, unique=True, db_index=True)),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Fecha de creación')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='Fecha de actualización')),
                ('is_deleted', models.BooleanField(default=False, db_index=True, verbose_name='Eliminado')),
                ('deleted_at', models.DateTimeField(blank=True, null=True, verbose_name='Fecha de eliminación')),
                ('recipients_count', models.PositiveIntegerField(default=1, help_text='Cada destinatario cuenta como una notificación', verbose_name='Número de destinatarios')),
                ('plan_code', models.CharField(max_length=20, verbose_name='Plan al momento del envío')),
                ('notifications_used_before', models.PositiveIntegerField(verbose_name='Notificaciones usadas antes')),
                ('notifications_used_after', models.PositiveIntegerField(verbose_name='Notificaciones usadas después')),
                ('monthly_limit', models.PositiveIntegerField(verbose_name='Límite mensual al momento')),
                ('period_start', models.DateTimeField(verbose_name='Inicio del período')),
                ('period_end', models.DateTimeField(verbose_name='Fin del período')),
                ('channel', models.CharField(blank=True, help_text='Canal de envío (email, sms, push, etc.)', max_length=20, verbose_name='Canal')),
                ('notification', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='usage_logs', to='notifications.notification', verbose_name='Notificación')),
                ('subscription', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='usage_logs', to='subscriptions.subscription', verbose_name='Suscripción')),
                ('tour', models.ForeignKey(blank=True, help_text='Tour asociado a esta notificación', null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='notification_usage_logs', to='tours.tour', verbose_name='Tour')),
            ],
            options={
                'verbose_name': 'Registro de Uso de Notificación',
                'verbose_name_plural': 'Registros de Uso de Notificaciones',
                'db_table': 'notification_usage_logs',
                'ordering': ['-created_at'],
            },
        ),

        # Payment
        migrations.CreateModel(
            name='Payment',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('uuid', models.UUIDField(default=uuid.uuid4, editable=False, unique=True, db_index=True)),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Fecha de creación')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='Fecha de actualización')),
                ('is_deleted', models.BooleanField(default=False, db_index=True, verbose_name='Eliminado')),
                ('deleted_at', models.DateTimeField(blank=True, null=True, verbose_name='Fecha de eliminación')),
                ('amount', models.DecimalField(decimal_places=2, max_digits=10, verbose_name='Monto')),
                ('currency', models.CharField(default='USD', max_length=3, verbose_name='Moneda')),
                ('status', models.CharField(
                    choices=[('pending', 'Pendiente'), ('completed', 'Completado'), ('failed', 'Fallido'), ('refunded', 'Reembolsado')],
                    db_index=True,
                    default='pending',
                    max_length=20,
                    verbose_name='Estado'
                )),
                ('external_payment_id', models.CharField(db_index=True, help_text='ID del pago en el sistema externo', max_length=255, unique=True, verbose_name='ID de pago externo')),
                ('authorization_code', models.CharField(blank=True, help_text='Código de autorización del procesador de pagos', max_length=255, verbose_name='Código de autorización')),
                ('payment_date', models.DateTimeField(help_text='Fecha en que se realizó el pago en el sistema externo', verbose_name='Fecha del pago')),
                ('processed_at', models.DateTimeField(blank=True, help_text='Fecha en que se procesó el webhook', null=True, verbose_name='Fecha de procesamiento')),
                ('webhook_payload', models.JSONField(default=dict, help_text='Datos crudos recibidos del webhook', verbose_name='Payload del webhook')),
                ('notes', models.TextField(blank=True, verbose_name='Notas')),
                ('subscription', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='payments', to='subscriptions.subscription', verbose_name='Suscripción')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='payments', to=settings.AUTH_USER_MODEL, verbose_name='Usuario')),
            ],
            options={
                'verbose_name': 'Pago',
                'verbose_name_plural': 'Pagos',
                'db_table': 'payments',
                'ordering': ['-payment_date'],
            },
        ),

        # Indexes for Subscription
        migrations.AddIndex(
            model_name='subscription',
            index=models.Index(fields=['user', 'status'], name='subscriptio_user_id_c2d3a5_idx'),
        ),
        migrations.AddIndex(
            model_name='subscription',
            index=models.Index(fields=['current_period_end', 'status'], name='subscriptio_current_2f3a1b_idx'),
        ),

        # Indexes for NotificationUsageLog
        migrations.AddIndex(
            model_name='notificationusagelog',
            index=models.Index(fields=['subscription', 'created_at'], name='notificatio_subscri_4a5c6d_idx'),
        ),
        migrations.AddIndex(
            model_name='notificationusagelog',
            index=models.Index(fields=['tour', 'created_at'], name='notificatio_tour_id_8b7e9f_idx'),
        ),

        # Indexes for Payment
        migrations.AddIndex(
            model_name='payment',
            index=models.Index(fields=['user', 'status'], name='payments_user_id_1e2f3a_idx'),
        ),
        migrations.AddIndex(
            model_name='payment',
            index=models.Index(fields=['payment_date'], name='payments_payment_4c5d6e_idx'),
        ),
        migrations.AddIndex(
            model_name='payment',
            index=models.Index(fields=['external_payment_id'], name='payments_externa_7f8a9b_idx'),
        ),
    ]
