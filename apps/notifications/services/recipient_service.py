"""
Servicio para gestión de destinatarios (Contacts) en Notificaciones.
"""

import logging
from typing import List, Dict, Any, Optional
from django.db import transaction
from django.db.models import QuerySet

from apps.contacts.models import Contact
from apps.notifications.models import Notification, NotificationRecipient

logger = logging.getLogger(__name__)


class NotificationRecipientService:
    """
    Servicio para gestionar Contacts asociados a Notificaciones.

    Proporciona métodos para:
        - Añadir múltiples Contacts a una Notificación
        - Eliminar Contacts de una Notificación
        - Listar todos los Contacts asociados a una Notificación
        - Gestión de destinatarios directos (email/phone sin Contact)

    Uso:
        service = NotificationRecipientService()
        service.add_contacts(notification, contact_uuids)
        service.remove_contacts(notification, contact_uuids)
        contacts = service.list_contacts(notification)
    """

    def add_contacts(
        self,
        notification: Notification,
        contact_uuids: List[str],
        email_override: Optional[str] = None,
        phone_override: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Añade múltiples Contacts a una Notificación.

        Crea registros NotificationRecipient para cada Contact.
        Ignora Contacts que ya están asociados a la notificación.

        Args:
            notification: Notificación a la que añadir los contactos
            contact_uuids: Lista de UUIDs de Contacts a añadir
            email_override: Email override para todos (opcional)
            phone_override: Teléfono override para todos (opcional)

        Returns:
            Dict con:
                - added: Lista de UUIDs añadidos exitosamente
                - skipped: Lista de UUIDs omitidos (ya existían)
                - not_found: Lista de UUIDs no encontrados
                - total_recipients: Total de destinatarios después de la operación
        """
        added = []
        skipped = []
        not_found = []

        # Obtener UUIDs de contacts ya asociados
        existing_contact_ids = set(
            notification.recipients
            .filter(contact__isnull=False)
            .values_list('contact__uuid', flat=True)
        )

        with transaction.atomic():
            for contact_uuid in contact_uuids:
                # Verificar si ya existe
                if contact_uuid in existing_contact_ids:
                    skipped.append(str(contact_uuid))
                    continue

                # Buscar el Contact
                try:
                    contact = Contact.objects.get(uuid=contact_uuid, is_deleted=False)
                except Contact.DoesNotExist:
                    not_found.append(str(contact_uuid))
                    continue

                # Crear NotificationRecipient
                NotificationRecipient.objects.create(
                    notification=notification,
                    contact=contact,
                    email=email_override or '',
                    phone=phone_override or '',
                    status='pending'
                )

                added.append(str(contact_uuid))

        logger.info(
            f"Added {len(added)} contacts to notification {notification.uuid}",
            extra={
                'notification_uuid': str(notification.uuid),
                'added_count': len(added),
                'skipped_count': len(skipped),
                'not_found_count': len(not_found)
            }
        )

        return {
            'added': added,
            'skipped': skipped,
            'not_found': not_found,
            'total_recipients': notification.recipients.count()
        }

    def remove_contacts(
        self,
        notification: Notification,
        contact_uuids: List[str],
    ) -> Dict[str, Any]:
        """
        Elimina Contacts de una Notificación.

        Solo permite eliminar destinatarios con status 'pending'.
        No se pueden eliminar destinatarios ya enviados.

        Args:
            notification: Notificación de la que eliminar los contactos
            contact_uuids: Lista de UUIDs de Contacts a eliminar

        Returns:
            Dict con:
                - removed: Lista de UUIDs eliminados exitosamente
                - not_found: Lista de UUIDs no encontrados en la notificación
                - cannot_remove: Lista de UUIDs que no se pueden eliminar (ya enviados)
                - total_recipients: Total de destinatarios después de la operación
        """
        removed = []
        not_found = []
        cannot_remove = []

        with transaction.atomic():
            for contact_uuid in contact_uuids:
                # Buscar el recipient
                try:
                    recipient = notification.recipients.get(
                        contact__uuid=contact_uuid
                    )
                except NotificationRecipient.DoesNotExist:
                    not_found.append(str(contact_uuid))
                    continue

                # Verificar si se puede eliminar
                if recipient.status != 'pending':
                    cannot_remove.append({
                        'uuid': str(contact_uuid),
                        'status': recipient.status,
                        'reason': f'El destinatario ya fue {recipient.get_status_display().lower()}'
                    })
                    continue

                # Eliminar
                recipient.delete()
                removed.append(str(contact_uuid))

        logger.info(
            f"Removed {len(removed)} contacts from notification {notification.uuid}",
            extra={
                'notification_uuid': str(notification.uuid),
                'removed_count': len(removed),
                'not_found_count': len(not_found),
                'cannot_remove_count': len(cannot_remove)
            }
        )

        return {
            'removed': removed,
            'not_found': not_found,
            'cannot_remove': cannot_remove,
            'total_recipients': notification.recipients.count()
        }

    def list_contacts(
        self,
        notification: Notification,
        status_filter: Optional[str] = None,
    ) -> QuerySet:
        """
        Lista todos los Contacts asociados a una Notificación.

        Args:
            notification: Notificación de la que listar contactos
            status_filter: Filtrar por status ('pending', 'sent', 'failed', etc.)

        Returns:
            QuerySet de NotificationRecipient con sus Contacts
        """
        queryset = notification.recipients.select_related('contact').all()

        if status_filter:
            queryset = queryset.filter(status=status_filter)

        return queryset

    def get_contacts_summary(
        self,
        notification: Notification,
    ) -> Dict[str, Any]:
        """
        Obtiene un resumen de los contactos de una notificación.

        Args:
            notification: Notificación de la que obtener el resumen

        Returns:
            Dict con estadísticas de contactos
        """
        recipients = notification.recipients.all()

        # Contar por status
        status_counts = {}
        for status, display in NotificationRecipient.STATUS_CHOICES:
            count = recipients.filter(status=status).count()
            if count > 0:
                status_counts[status] = count

        # Contar tipos de destinatarios
        contacts_count = recipients.filter(contact__isnull=False).count()
        direct_email_count = recipients.filter(
            contact__isnull=True,
            email__gt=''
        ).count()
        direct_phone_count = recipients.filter(
            contact__isnull=True,
            phone__gt='',
            email=''
        ).count()

        return {
            'total': recipients.count(),
            'by_status': status_counts,
            'contacts': contacts_count,
            'direct_emails': direct_email_count,
            'direct_phones': direct_phone_count,
        }

    def add_direct_recipients(
        self,
        notification: Notification,
        emails: Optional[List[str]] = None,
        phones: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        """
        Añade destinatarios directos (sin Contact asociado).

        Args:
            notification: Notificación a la que añadir destinatarios
            emails: Lista de emails a añadir
            phones: Lista de teléfonos a añadir

        Returns:
            Dict con conteos de añadidos
        """
        emails = emails or []
        phones = phones or []
        added_emails = []
        added_phones = []

        with transaction.atomic():
            # Añadir emails
            for email in emails:
                if email and not notification.recipients.filter(email=email).exists():
                    NotificationRecipient.objects.create(
                        notification=notification,
                        email=email,
                        status='pending'
                    )
                    added_emails.append(email)

            # Añadir teléfonos
            for phone in phones:
                if phone and not notification.recipients.filter(phone=phone).exists():
                    NotificationRecipient.objects.create(
                        notification=notification,
                        phone=phone,
                        status='pending'
                    )
                    added_phones.append(phone)

        logger.info(
            f"Added direct recipients to notification {notification.uuid}",
            extra={
                'notification_uuid': str(notification.uuid),
                'emails_added': len(added_emails),
                'phones_added': len(added_phones)
            }
        )

        return {
            'added_emails': added_emails,
            'added_phones': added_phones,
            'total_recipients': notification.recipients.count()
        }

    def bulk_update_status(
        self,
        notification: Notification,
        contact_uuids: List[str],
        new_status: str,
        error_message: Optional[str] = None,
    ) -> int:
        """
        Actualiza el status de múltiples recipients en bulk.

        Args:
            notification: Notificación con los recipients
            contact_uuids: Lista de UUIDs de Contacts a actualizar
            new_status: Nuevo status
            error_message: Mensaje de error (para status='failed')

        Returns:
            int: Número de recipients actualizados
        """
        update_fields = {'status': new_status}

        if error_message and new_status == 'failed':
            update_fields['error_message'] = error_message

        updated = notification.recipients.filter(
            contact__uuid__in=contact_uuids
        ).update(**update_fields)

        logger.info(
            f"Bulk updated {updated} recipients to status '{new_status}'",
            extra={
                'notification_uuid': str(notification.uuid),
                'updated_count': updated,
                'new_status': new_status
            }
        )

        return updated


# Instancia singleton para uso global
notification_recipient_service = NotificationRecipientService()
