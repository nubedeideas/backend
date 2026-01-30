"""
Signals para el módulo de Suscripciones.

Incluye signal para crear suscripción gratuita automáticamente
cuando se registra un nuevo usuario.
"""

from django.db.models.signals import post_save
from django.dispatch import receiver
import logging

logger = logging.getLogger(__name__)


@receiver(post_save, sender='authentication.User')
def create_default_subscription(sender, instance, created, **kwargs):
    """
    Crea una suscripción gratuita para nuevos usuarios.

    Se ejecuta automáticamente cuando se crea un nuevo usuario.
    """
    if created:
        from apps.subscriptions.services.subscription_service import SubscriptionService
        from apps.subscriptions.models import Subscription

        # Verificar que no tenga ya una suscripción
        try:
            existing = Subscription.objects.get(user=instance)
            if not existing.is_deleted:
                return
        except Subscription.DoesNotExist:
            pass

        try:
            service = SubscriptionService()
            subscription = service.create_subscription(
                user=instance,
                plan_code='free',
                billing_period='monthly'
            )
            logger.info(
                f"Created default subscription for new user {instance.email}",
                extra={'user_id': instance.id, 'subscription_uuid': str(subscription.uuid)}
            )
        except Exception as e:
            logger.error(
                f"Failed to create default subscription for user {instance.email}: {str(e)}",
                extra={'user_id': instance.id}
            )
