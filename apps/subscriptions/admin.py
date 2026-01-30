"""
Configuración del panel administrativo de Django para Suscripciones.
"""

from django.contrib import admin
from django.utils.html import format_html
from django.db.models import Sum
from .models import Plan, Subscription, Payment, NotificationUsageLog


@admin.register(Plan)
class PlanAdmin(admin.ModelAdmin):
    """Admin para Plan."""

    list_display = [
        'name', 'code', 'price_display', 'notification_limit_display',
        'subscribers_count', 'is_active', 'is_default', 'display_order'
    ]
    list_filter = ['is_active', 'is_default']
    search_fields = ['name', 'code', 'description']
    readonly_fields = ['uuid', 'created_at', 'updated_at']
    list_editable = ['is_active', 'is_default', 'display_order']

    fieldsets = (
        ('Identificación', {
            'fields': ('code', 'name', 'description')
        }),
        ('Límites', {
            'fields': ('monthly_notification_limit',)
        }),
        ('Precios', {
            'fields': ('price_monthly', 'price_yearly', 'currency')
        }),
        ('Características', {
            'fields': ('features',),
            'classes': ('collapse',)
        }),
        ('Estado', {
            'fields': ('is_active', 'is_default', 'display_order')
        }),
        ('Metadata', {
            'fields': ('uuid', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def price_display(self, obj):
        return f"${obj.price_monthly}/mes | ${obj.price_yearly}/año"
    price_display.short_description = 'Precio'

    def notification_limit_display(self, obj):
        if obj.has_unlimited_notifications():
            return format_html('<span style="color: green;">Ilimitado</span>')
        return f"{obj.monthly_notification_limit:,}/mes"
    notification_limit_display.short_description = 'Límite Notificaciones'

    def subscribers_count(self, obj):
        count = obj.subscriptions.filter(status='active', is_deleted=False).count()
        return format_html('<strong>{}</strong>', count)
    subscribers_count.short_description = 'Suscriptores'


class PaymentInline(admin.TabularInline):
    """Inline de pagos en suscripción."""
    model = Payment
    extra = 0
    readonly_fields = ['payment_date', 'amount', 'status', 'authorization_code', 'external_payment_id']
    fields = ['payment_date', 'amount', 'currency', 'status', 'authorization_code']
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    """Admin para Subscription."""

    list_display = [
        'user_email', 'plan', 'status_badge', 'usage_display',
        'period_display', 'billing_period', 'created_at'
    ]
    list_filter = ['status', 'plan', 'billing_period', 'created_at']
    search_fields = ['user__email', 'user__first_name', 'user__last_name']
    readonly_fields = [
        'uuid', 'created_at', 'updated_at', 'user',
        'notifications_used', 'current_period_start', 'current_period_end'
    ]
    raw_id_fields = ['user']
    date_hierarchy = 'created_at'
    inlines = [PaymentInline]

    fieldsets = (
        ('Usuario', {
            'fields': ('user',)
        }),
        ('Plan', {
            'fields': ('plan', 'status', 'billing_period')
        }),
        ('Período Actual', {
            'fields': ('current_period_start', 'current_period_end', 'notifications_used')
        }),
        ('Control', {
            'fields': ('trial_end', 'cancelled_at', 'external_subscription_id')
        }),
        ('Metadata', {
            'fields': ('uuid', 'metadata', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    actions = ['reset_notification_counters', 'renew_subscriptions', 'activate_subscriptions']

    def get_queryset(self, request):
        return super().get_queryset(request).filter(is_deleted=False).select_related('user', 'plan')

    def user_email(self, obj):
        return obj.user.email
    user_email.short_description = 'Usuario'
    user_email.admin_order_field = 'user__email'

    def status_badge(self, obj):
        colors = {
            'active': '#10B981',
            'past_due': '#F59E0B',
            'cancelled': '#6B7280',
            'expired': '#EF4444',
            'trial': '#3B82F6',
        }
        color = colors.get(obj.status, '#6B7280')
        return format_html(
            '<span style="background-color: {}; padding: 5px 10px; color: white; border-radius: 3px;">{}</span>',
            color,
            obj.get_status_display()
        )
    status_badge.short_description = 'Estado'

    def usage_display(self, obj):
        if obj.plan.has_unlimited_notifications():
            return format_html(
                '<span style="color: green;">{} / Ilimitado</span>',
                obj.notifications_used
            )

        if obj.plan.monthly_notification_limit == 0:
            return format_html('<span style="color: gray;">N/A</span>')

        percentage = (obj.notifications_used / obj.plan.monthly_notification_limit) * 100
        color = '#10B981' if percentage < 80 else '#F59E0B' if percentage < 100 else '#EF4444'

        return format_html(
            '<span style="color: {};">{} / {} ({:.0f}%)</span>',
            color,
            obj.notifications_used,
            obj.plan.monthly_notification_limit,
            percentage
        )
    usage_display.short_description = 'Uso Notificaciones'

    def period_display(self, obj):
        from django.utils import timezone
        days_left = (obj.current_period_end - timezone.now()).days
        return f"{obj.current_period_end.strftime('%Y-%m-%d')} ({days_left}d)"
    period_display.short_description = 'Fin Período'

    @admin.action(description='Reiniciar contador de notificaciones')
    def reset_notification_counters(self, request, queryset):
        count = 0
        for subscription in queryset:
            subscription.notifications_used = 0
            subscription.save(update_fields=['notifications_used'])
            count += 1
        self.message_user(request, f'Contador reiniciado para {count} suscripciones.')

    @admin.action(description='Renovar suscripciones seleccionadas')
    def renew_subscriptions(self, request, queryset):
        from apps.subscriptions.services.subscription_service import SubscriptionService
        service = SubscriptionService()
        count = 0
        for subscription in queryset:
            service.renew_subscription(subscription)
            count += 1
        self.message_user(request, f'{count} suscripciones renovadas.')

    @admin.action(description='Activar suscripciones seleccionadas')
    def activate_subscriptions(self, request, queryset):
        count = queryset.update(status='active')
        self.message_user(request, f'{count} suscripciones activadas.')


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    """Admin para Payment."""

    list_display = [
        'external_payment_id', 'user_email', 'amount_display',
        'status_badge', 'authorization_code', 'payment_date'
    ]
    list_filter = ['status', 'currency', 'payment_date']
    search_fields = [
        'user__email', 'external_payment_id', 'authorization_code'
    ]
    readonly_fields = [
        'uuid', 'created_at', 'updated_at', 'processed_at', 'webhook_payload'
    ]
    raw_id_fields = ['user', 'subscription']
    date_hierarchy = 'payment_date'

    fieldsets = (
        ('Información del Pago', {
            'fields': ('external_payment_id', 'authorization_code', 'payment_date')
        }),
        ('Monto', {
            'fields': ('amount', 'currency', 'status')
        }),
        ('Relaciones', {
            'fields': ('user', 'subscription')
        }),
        ('Procesamiento', {
            'fields': ('processed_at', 'notes')
        }),
        ('Datos Crudos', {
            'fields': ('webhook_payload',),
            'classes': ('collapse',)
        }),
        ('Metadata', {
            'fields': ('uuid', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).filter(is_deleted=False).select_related('user', 'subscription')

    def user_email(self, obj):
        return obj.user.email
    user_email.short_description = 'Usuario'

    def amount_display(self, obj):
        return f"${obj.amount} {obj.currency}"
    amount_display.short_description = 'Monto'

    def status_badge(self, obj):
        colors = {
            'pending': '#F59E0B',
            'completed': '#10B981',
            'failed': '#EF4444',
            'refunded': '#6B7280',
        }
        color = colors.get(obj.status, '#6B7280')
        return format_html(
            '<span style="background-color: {}; padding: 5px 10px; color: white; border-radius: 3px;">{}</span>',
            color,
            obj.get_status_display()
        )
    status_badge.short_description = 'Estado'


@admin.register(NotificationUsageLog)
class NotificationUsageLogAdmin(admin.ModelAdmin):
    """Admin para logs de uso."""

    list_display = [
        'subscription_user', 'recipients_count', 'plan_code',
        'usage_change', 'period_display', 'created_at'
    ]
    list_filter = ['plan_code', 'created_at']
    search_fields = ['subscription__user__email']
    readonly_fields = [
        'uuid', 'subscription', 'notification', 'recipients_count',
        'plan_code', 'notifications_used_before', 'notifications_used_after',
        'monthly_limit', 'period_start', 'period_end', 'created_at'
    ]
    date_hierarchy = 'created_at'

    def get_queryset(self, request):
        return super().get_queryset(request).filter(is_deleted=False).select_related(
            'subscription', 'subscription__user'
        )

    def subscription_user(self, obj):
        return obj.subscription.user.email
    subscription_user.short_description = 'Usuario'

    def usage_change(self, obj):
        return f"{obj.notifications_used_before} -> {obj.notifications_used_after}"
    usage_change.short_description = 'Cambio'

    def period_display(self, obj):
        return f"{obj.period_start.strftime('%Y-%m-%d')} - {obj.period_end.strftime('%Y-%m-%d')}"
    period_display.short_description = 'Período'

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
