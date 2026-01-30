"""
Serializers para el módulo de Suscripciones de Giras.
"""

from rest_framework import serializers
from apps.core.serializers import BaseModelSerializer
from .models import Plan, Subscription, Payment, NotificationUsageLog


class PlanSerializer(BaseModelSerializer):
    """Serializer completo para Plan."""

    is_unlimited = serializers.SerializerMethodField()

    class Meta:
        model = Plan
        exclude = ['id', 'deleted_at', 'is_deleted']
        read_only_fields = ['uuid', 'created_at', 'updated_at']

    def get_is_unlimited(self, obj):
        return obj.has_unlimited_notifications()


class PlanListSerializer(serializers.ModelSerializer):
    """Serializer simplificado de planes para listas."""

    is_unlimited = serializers.SerializerMethodField()

    class Meta:
        model = Plan
        fields = [
            'uuid', 'code', 'name', 'description',
            'monthly_notification_limit', 'price_monthly',
            'price_yearly', 'currency', 'is_active', 'is_unlimited',
            'features', 'display_order'
        ]

    def get_is_unlimited(self, obj):
        return obj.has_unlimited_notifications()


class SubscriptionSerializer(BaseModelSerializer):
    """Serializer completo para Subscription."""

    plan = PlanListSerializer(read_only=True)
    user_email = serializers.CharField(source='user.email', read_only=True)
    remaining_notifications = serializers.SerializerMethodField()
    usage_percentage = serializers.SerializerMethodField()
    is_active = serializers.SerializerMethodField()

    class Meta:
        model = Subscription
        exclude = ['id', 'deleted_at', 'is_deleted']
        read_only_fields = ['uuid', 'created_at', 'updated_at', 'user']

    def get_remaining_notifications(self, obj):
        remaining = obj.get_remaining_notifications()
        return -1 if remaining == float('inf') else int(remaining)

    def get_usage_percentage(self, obj):
        return obj.get_usage_percentage()

    def get_is_active(self, obj):
        return obj.is_active()


class SubscriptionUsageSerializer(serializers.Serializer):
    """Serializer para información de uso de notificaciones."""

    plan_code = serializers.CharField()
    plan_name = serializers.CharField()
    notifications_used = serializers.IntegerField()
    monthly_limit = serializers.IntegerField()
    remaining = serializers.IntegerField()
    usage_percentage = serializers.FloatField()
    period_start = serializers.DateTimeField()
    period_end = serializers.DateTimeField()
    is_unlimited = serializers.BooleanField()
    is_active = serializers.BooleanField()


class PaymentSerializer(BaseModelSerializer):
    """Serializer completo para Payment."""

    user_email = serializers.CharField(source='user.email', read_only=True)

    class Meta:
        model = Payment
        exclude = ['id', 'deleted_at', 'is_deleted', 'webhook_payload']
        read_only_fields = ['uuid', 'created_at', 'updated_at']


class PaymentListSerializer(serializers.ModelSerializer):
    """Serializer simplificado de pagos para listas."""

    user_email = serializers.CharField(source='user.email', read_only=True)

    class Meta:
        model = Payment
        fields = [
            'uuid', 'user_email', 'amount', 'currency',
            'status', 'authorization_code', 'payment_date', 'created_at'
        ]


class NotificationUsageLogSerializer(serializers.ModelSerializer):
    """Serializer para logs de uso de notificaciones."""

    class Meta:
        model = NotificationUsageLog
        fields = [
            'uuid', 'recipients_count', 'plan_code',
            'notifications_used_before', 'notifications_used_after',
            'monthly_limit', 'period_start', 'period_end', 'created_at'
        ]


# ===================== SERIALIZERS ADMIN =====================


class AdminSubscriptionSerializer(SubscriptionSerializer):
    """Serializer extendido para uso administrativo."""

    payments_count = serializers.SerializerMethodField()
    total_paid = serializers.SerializerMethodField()
    user_full_name = serializers.SerializerMethodField()

    class Meta(SubscriptionSerializer.Meta):
        pass

    def get_payments_count(self, obj):
        return obj.payments.filter(status='completed').count()

    def get_total_paid(self, obj):
        from django.db.models import Sum
        total = obj.payments.filter(status='completed').aggregate(
            total=Sum('amount')
        )['total']
        return float(total) if total else 0

    def get_user_full_name(self, obj):
        return obj.user.get_full_name() if hasattr(obj.user, 'get_full_name') else obj.user.email


class AdminUserSubscriptionStatsSerializer(serializers.Serializer):
    """Estadísticas de suscripciones para panel admin."""

    total_users = serializers.IntegerField()
    active_subscriptions = serializers.IntegerField()
    subscriptions_by_plan = serializers.DictField()
    subscriptions_by_status = serializers.DictField()
    total_notifications_sent = serializers.IntegerField()
    total_revenue = serializers.DecimalField(max_digits=12, decimal_places=2)


class AdminPaymentSerializer(PaymentSerializer):
    """Serializer extendido de pagos para admin."""

    subscription_plan = serializers.CharField(source='subscription.plan.name', read_only=True)
    user_full_name = serializers.SerializerMethodField()

    class Meta(PaymentSerializer.Meta):
        exclude = ['id', 'deleted_at', 'is_deleted']

    def get_user_full_name(self, obj):
        return obj.user.get_full_name() if hasattr(obj.user, 'get_full_name') else obj.user.email


# ===================== SERIALIZERS DE INPUT =====================


class ChangePlanSerializer(serializers.Serializer):
    """Serializer para cambio de plan."""

    plan_code = serializers.ChoiceField(choices=Plan.PLAN_CODES)


class CancelSubscriptionSerializer(serializers.Serializer):
    """Serializer para cancelación de suscripción."""

    reason = serializers.CharField(required=False, allow_blank=True, max_length=500)


class AdminChangePlanSerializer(serializers.Serializer):
    """Serializer para cambio de plan por admin."""

    plan_code = serializers.ChoiceField(choices=Plan.PLAN_CODES)
    reset_usage = serializers.BooleanField(default=False, required=False)
