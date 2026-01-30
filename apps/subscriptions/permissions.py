"""
Permisos personalizados para el módulo de Suscripciones.
"""

from rest_framework import permissions


class HasActiveSubscription(permissions.BasePermission):
    """
    Permiso que verifica si el usuario tiene una suscripción activa.

    Útil para endpoints que requieren suscripción activa.
    """

    message = 'Se requiere una suscripción activa para acceder a este recurso.'

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False

        try:
            subscription = request.user.subscription
            return subscription.is_active()
        except Exception:
            return False


class CanSendNotifications(permissions.BasePermission):
    """
    Permiso que verifica si el usuario puede enviar notificaciones.

    Valida que tenga suscripción activa y no haya alcanzado el límite.
    """

    message = 'No tienes permisos para enviar notificaciones. Verifica tu suscripción.'

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False

        from apps.subscriptions.services.notification_limiter import NotificationLimiterService
        limiter = NotificationLimiterService()

        # Verificar con 1 destinatario mínimo
        result = limiter.check_can_send(request.user, 1)
        return result['allowed']


class IsSubscriptionOwner(permissions.BasePermission):
    """
    Permiso que verifica si el usuario es dueño de la suscripción.

    Útil para endpoints que modifican la suscripción del usuario.
    """

    def has_object_permission(self, request, view, obj):
        # obj es la suscripción
        return obj.user == request.user
