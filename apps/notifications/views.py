"""
Views para el módulo de Notificaciones de Giras.
"""

from django.db.models import Count, Q
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.utils import timezone

from apps.core.views import BaseViewSet
from .models import Notification, NotificationTemplate, NotificationRecipient, NotificationRule
from .serializers import (
    NotificationSerializer,
    NotificationListSerializer,
    NotificationCreateSerializer,
    NotificationStatsSerializer,
    NotificationTemplateSerializer,
    NotificationTemplateListSerializer,
    NotificationRuleSerializer,
    NotificationRuleListSerializer,
    NotificationRecipientSerializer,
    AddContactsSerializer,
    RemoveContactsSerializer,
    AddDirectRecipientsSerializer,
    ContactsOperationResultSerializer,
    RecipientsSummarySerializer,
)
from .services import notification_recipient_service


class NotificationViewSet(BaseViewSet):
    """
    ViewSet para gestión de notificaciones.

    Endpoints:
        - GET    /api/notifications/                          - Listar notificaciones
        - POST   /api/notifications/                          - Crear notificación
        - GET    /api/notifications/{uuid}/                   - Detalle de notificación
        - PUT    /api/notifications/{uuid}/                   - Actualizar notificación
        - DELETE /api/notifications/{uuid}/                   - Eliminar notificación
        - POST   /api/notifications/{uuid}/send/              - Enviar notificación
        - POST   /api/notifications/{uuid}/cancel/            - Cancelar notificación
        - GET    /api/notifications/inbox/                    - Bandeja de entrada
        - POST   /api/notifications/mark-as-read/             - Marcar como leído
        - GET    /api/notifications/stats/                    - Estadísticas

    Gestión de Contacts:
        - GET    /api/notifications/{uuid}/contacts/          - Listar contacts
        - POST   /api/notifications/{uuid}/contacts/add/      - Añadir contacts
        - POST   /api/notifications/{uuid}/contacts/remove/   - Eliminar contacts
        - GET    /api/notifications/{uuid}/contacts/summary/  - Resumen de contacts
        - POST   /api/notifications/{uuid}/recipients/add/    - Añadir destinatarios directos
    """

    queryset = Notification.objects.select_related(
        'template', 'sender', 'tour', 'event'
    ).prefetch_related('recipients').all()
    permission_classes = [IsAuthenticated]
    lookup_field = 'uuid'

    def get_serializer_class(self):
        """Retorna el serializer apropiado según la acción."""
        if self.action == 'list':
            return NotificationListSerializer
        elif self.action == 'create':
            return NotificationCreateSerializer
        elif self.action == 'stats':
            return NotificationStatsSerializer
        return NotificationSerializer

    def get_queryset(self):
        """Filtra notificaciones según permisos del usuario."""
        queryset = super().get_queryset()

        # Los usuarios ven notificaciones de tours donde son miembros o que enviaron
        if not self.request.user.is_staff:
            queryset = queryset.filter(
                Q(sender=self.request.user) |
                Q(tour__members__user=self.request.user)
            ).distinct()

        return queryset

    def perform_create(self, serializer):
        """Crea notificación y destinatarios."""
        from apps.contacts.models import Contact

        # Extraer datos de destinatarios
        recipient_contact_uuids = self.request.data.get('recipient_contacts', [])
        recipient_emails = self.request.data.get('recipient_emails', [])
        recipient_phones = self.request.data.get('recipient_phones', [])

        # Crear notificación
        notification = serializer.save(sender=self.request.user)

        # Crear destinatarios de contacts
        for contact_uuid in recipient_contact_uuids:
            try:
                contact = Contact.objects.get(uuid=contact_uuid, is_deleted=False)
                NotificationRecipient.objects.create(
                    notification=notification,
                    contact=contact,
                    status='pending'
                )
            except Contact.DoesNotExist:
                pass

        # Crear destinatarios de emails directos
        for email in recipient_emails:
            NotificationRecipient.objects.create(
                notification=notification,
                email=email,
                status='pending'
            )

        # Crear destinatarios de teléfonos directos
        for phone in recipient_phones:
            NotificationRecipient.objects.create(
                notification=notification,
                phone=phone,
                status='pending'
            )

    @action(detail=True, methods=['post'])
    def send(self, request, uuid=None):
        """
        Envía la notificación inmediatamente.

        Verifica límites de suscripción antes de enviar.

        Body: {} (vacío)
        """
        notification = self.get_object()

        if not notification.can_be_sent():
            return Response(
                {'error': 'Esta notificación no puede ser enviada'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Verificar límites de suscripción
        from apps.subscriptions.services.notification_limiter import NotificationLimiterService
        limiter = NotificationLimiterService()
        recipients_count = notification.recipients.filter(status='pending').count()

        if recipients_count > 0:
            limit_check = limiter.check_can_send(request.user, recipients_count)

            if not limit_check['allowed']:
                return Response({
                    'error': 'Límite de notificaciones alcanzado',
                    'detail': limit_check['reason'],
                    'usage': {
                        'used': limit_check['used'],
                        'limit': limit_check['limit'],
                        'remaining': limit_check['remaining']
                    }
                }, status=status.HTTP_403_FORBIDDEN)

        # TODO: Implementar envío real por canal
        # Por ahora solo marcamos como enviada
        notification.mark_as_sent()

        # Marcar destinatarios como enviados
        for recipient in notification.recipients.filter(status='pending'):
            recipient.mark_as_sent()

        # Registrar uso de notificaciones
        if recipients_count > 0:
            limiter.record_usage(request.user, notification, recipients_count)

        serializer = self.get_serializer(notification)
        return Response(serializer.data)

    @action(detail=True, methods=['post'])
    def cancel(self, request, uuid=None):
        """
        Cancela una notificación programada.

        Body: {} (vacío)
        """
        notification = self.get_object()

        if not notification.can_be_cancelled():
            return Response(
                {'error': 'Esta notificación no puede ser cancelada'},
                status=status.HTTP_400_BAD_REQUEST
            )

        notification.status = 'cancelled'
        notification.save(update_fields=['status'])

        serializer = self.get_serializer(notification)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def inbox(self, request):
        """
        Lista notificaciones enviadas por el usuario o donde es sender.

        Query params:
            - status: Filtrar por status de notificación
            - channel: Filtrar por canal
        """
        # Obtener notificaciones enviadas por el usuario
        notifications = self.get_queryset().filter(sender=request.user)

        # Filtrar por status si se especifica
        status_filter = request.query_params.get('status')
        if status_filter:
            notifications = notifications.filter(status=status_filter)

        # Filtrar por canal si se especifica
        channel_filter = request.query_params.get('channel')
        if channel_filter:
            notifications = notifications.filter(channel=channel_filter)

        serializer = NotificationListSerializer(notifications, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['post'])
    def mark_as_read(self, request):
        """
        Marca recipients de notificaciones como leídas.

        Body:
            {
                "notification_uuids": ["uuid1", "uuid2", ...],
                "contact_uuids": ["contact_uuid1", ...] (opcional, filtra por contactos)
            }
        """
        notification_uuids = request.data.get('notification_uuids', [])
        contact_uuids = request.data.get('contact_uuids', [])

        if not notification_uuids:
            return Response(
                {'error': 'Se requiere notification_uuids'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Obtener notificaciones
        notifications = Notification.objects.filter(uuid__in=notification_uuids)

        # Marcar como leídas
        count = 0
        for notification in notifications:
            recipients = notification.recipients.filter(read_at__isnull=True)

            # Si se especifican contact_uuids, filtrar por ellos
            if contact_uuids:
                recipients = recipients.filter(contact__uuid__in=contact_uuids)

            for recipient in recipients:
                recipient.mark_as_read()
                count += 1

        return Response({
            'message': f'{count} destinatarios marcados como leídos'
        })

    @action(detail=False, methods=['get'])
    def stats(self, request):
        """
        Obtiene estadísticas de notificaciones.
        """
        queryset = self.get_queryset()

        # Notificaciones por estado
        notifications_by_status = {}
        for choice in Notification.STATUS_CHOICES:
            count = queryset.filter(status=choice[0]).count()
            notifications_by_status[choice[1]] = count

        # Notificaciones por tipo
        notifications_by_type = {}
        for choice in NotificationTemplate.NOTIFICATION_TYPES:
            count = queryset.filter(notification_type=choice[0]).count()
            if count > 0:
                notifications_by_type[choice[1]] = count

        # Notificaciones por canal
        notifications_by_channel = {}
        for choice in NotificationTemplate.CHANNELS:
            count = queryset.filter(channel=choice[0]).count()
            if count > 0:
                notifications_by_channel[choice[1]] = count

        # Estadísticas de destinatarios
        all_recipients = NotificationRecipient.objects.filter(
            notification__in=queryset
        )
        total_recipients = all_recipients.count()
        sent_recipients = all_recipients.filter(sent_at__isnull=False).count()
        failed_recipients = all_recipients.filter(status='failed').count()

        delivery_rate = (sent_recipients / total_recipients * 100) if total_recipients > 0 else 0

        stats = {
            'total_notifications': queryset.count(),
            'notifications_by_status': notifications_by_status,
            'notifications_by_type': notifications_by_type,
            'notifications_by_channel': notifications_by_channel,
            'total_recipients': total_recipients,
            'sent_recipients': sent_recipients,
            'failed_recipients': failed_recipients,
            'delivery_rate': round(delivery_rate, 2),
        }

        serializer = NotificationStatsSerializer(stats)
        return Response(serializer.data)

    # =========================================================================
    # GESTIÓN DE CONTACTS EN NOTIFICACIONES
    # =========================================================================

    @action(detail=True, methods=['get'], url_path='contacts')
    def list_contacts(self, request, uuid=None):
        """
        Lista todos los Contacts asociados a una Notificación.

        Query params:
            - status: Filtrar por status ('pending', 'sent', 'delivered', 'failed', etc.)

        Returns:
            Lista de NotificationRecipient con información del Contact
        """
        notification = self.get_object()
        status_filter = request.query_params.get('status')

        recipients = notification_recipient_service.list_contacts(
            notification=notification,
            status_filter=status_filter
        )

        serializer = NotificationRecipientSerializer(recipients, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], url_path='contacts/add')
    def add_contacts(self, request, uuid=None):
        """
        Añade múltiples Contacts a una Notificación.

        Body:
            {
                "contact_uuids": ["uuid1", "uuid2", ...],
                "email_override": "override@email.com" (opcional),
                "phone_override": "+1234567890" (opcional)
            }

        Returns:
            Resultado de la operación con UUIDs añadidos/omitidos/no encontrados
        """
        notification = self.get_object()

        # Validar que la notificación permita añadir destinatarios
        if notification.status not in ['draft', 'scheduled']:
            return Response(
                {'error': 'No se pueden añadir contactos a una notificación en estado: ' + notification.get_status_display()},
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = AddContactsSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        result = notification_recipient_service.add_contacts(
            notification=notification,
            contact_uuids=serializer.validated_data['contact_uuids'],
            email_override=serializer.validated_data.get('email_override', ''),
            phone_override=serializer.validated_data.get('phone_override', ''),
        )

        return Response(
            ContactsOperationResultSerializer(result).data,
            status=status.HTTP_200_OK
        )

    @action(detail=True, methods=['post'], url_path='contacts/remove')
    def remove_contacts(self, request, uuid=None):
        """
        Elimina Contacts de una Notificación.

        Solo permite eliminar destinatarios con status 'pending'.
        No se pueden eliminar destinatarios ya enviados.

        Body:
            {
                "contact_uuids": ["uuid1", "uuid2", ...]
            }

        Returns:
            Resultado de la operación con UUIDs eliminados/no encontrados/no permitidos
        """
        notification = self.get_object()

        # Validar que la notificación permita eliminar destinatarios
        if notification.status not in ['draft', 'scheduled']:
            return Response(
                {'error': 'No se pueden eliminar contactos de una notificación en estado: ' + notification.get_status_display()},
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = RemoveContactsSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        result = notification_recipient_service.remove_contacts(
            notification=notification,
            contact_uuids=serializer.validated_data['contact_uuids'],
        )

        return Response(
            ContactsOperationResultSerializer(result).data,
            status=status.HTTP_200_OK
        )

    @action(detail=True, methods=['get'], url_path='contacts/summary')
    def contacts_summary(self, request, uuid=None):
        """
        Obtiene un resumen de los contactos de una notificación.

        Returns:
            Estadísticas de contactos: total, por status, tipos de destinatarios
        """
        notification = self.get_object()

        summary = notification_recipient_service.get_contacts_summary(notification)

        return Response(
            RecipientsSummarySerializer(summary).data,
            status=status.HTTP_200_OK
        )

    @action(detail=True, methods=['post'], url_path='recipients/add')
    def add_direct_recipients(self, request, uuid=None):
        """
        Añade destinatarios directos (sin Contact asociado).

        Útil para enviar a emails o teléfonos que no están en la lista de contactos.

        Body:
            {
                "emails": ["email1@example.com", "email2@example.com"],
                "phones": ["+1234567890", "+0987654321"]
            }

        Returns:
            Resultado de la operación con emails/phones añadidos
        """
        notification = self.get_object()

        # Validar que la notificación permita añadir destinatarios
        if notification.status not in ['draft', 'scheduled']:
            return Response(
                {'error': 'No se pueden añadir destinatarios a una notificación en estado: ' + notification.get_status_display()},
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = AddDirectRecipientsSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        result = notification_recipient_service.add_direct_recipients(
            notification=notification,
            emails=serializer.validated_data.get('emails', []),
            phones=serializer.validated_data.get('phones', []),
        )

        return Response(result, status=status.HTTP_200_OK)


class NotificationTemplateViewSet(BaseViewSet):
    """
    ViewSet para templates de notificaciones.

    Endpoints:
        - GET    /api/notifications/templates/           - Listar templates
        - POST   /api/notifications/templates/           - Crear template
        - GET    /api/notifications/templates/{uuid}/    - Detalle de template
        - PUT    /api/notifications/templates/{uuid}/    - Actualizar template
        - DELETE /api/notifications/templates/{uuid}/    - Eliminar template
        - POST   /api/notifications/templates/{uuid}/preview/ - Preview del template
    """

    queryset = NotificationTemplate.objects.all()
    permission_classes = [IsAuthenticated]
    lookup_field = 'uuid'

    def get_serializer_class(self):
        """Retorna el serializer apropiado."""
        if self.action == 'list':
            return NotificationTemplateListSerializer
        return NotificationTemplateSerializer

    @action(detail=True, methods=['post'])
    def preview(self, request, uuid=None):
        """
        Genera un preview del template con contexto de prueba.

        Body:
            {
                "context": {
                    "variable1": "valor1",
                    "variable2": "valor2"
                }
            }
        """
        template = self.get_object()
        context = request.data.get('context', {})

        rendered = template.render(context)

        return Response({
            'template': {
                'uuid': str(template.uuid),
                'name': template.name,
            },
            'preview': rendered
        })


class NotificationRuleViewSet(BaseViewSet):
    """
    ViewSet para reglas de notificaciones.

    Endpoints:
        - GET    /api/notifications/rules/              - Listar reglas
        - POST   /api/notifications/rules/              - Crear regla
        - GET    /api/notifications/rules/{uuid}/       - Detalle de regla
        - PUT    /api/notifications/rules/{uuid}/       - Actualizar regla
        - DELETE /api/notifications/rules/{uuid}/       - Eliminar regla
        - POST   /api/notifications/rules/{uuid}/toggle/ - Activar/desactivar regla
    """

    queryset = NotificationRule.objects.select_related('template', 'tour').all()
    permission_classes = [IsAuthenticated]
    lookup_field = 'uuid'

    def get_serializer_class(self):
        """Retorna el serializer apropiado."""
        if self.action == 'list':
            return NotificationRuleListSerializer
        return NotificationRuleSerializer

    def get_queryset(self):
        """Filtra reglas según permisos del usuario."""
        queryset = super().get_queryset()

        # Filtrar reglas globales o de tours donde el usuario es miembro
        if not self.request.user.is_staff:
            queryset = queryset.filter(
                Q(tour__isnull=True) |
                Q(tour__members__user=self.request.user) |
                Q(created_by=self.request.user)
            ).distinct()

        return queryset

    @action(detail=True, methods=['post'])
    def toggle(self, request, uuid=None):
        """
        Activa o desactiva una regla.

        Body: {} (vacío)
        """
        rule = self.get_object()
        rule.is_active = not rule.is_active
        rule.save(update_fields=['is_active'])

        serializer = self.get_serializer(rule)
        return Response(serializer.data)
