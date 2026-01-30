"""
Servicio de sincronización con Google People (Contacts).

Sincroniza contactos directamente al modelo Contact de apps/contacts,
no a un modelo intermedio.
"""

import logging
from typing import Dict, Any, List, Optional

from django.utils import timezone
from django.db import transaction
from googleapiclient.errors import HttpError

from apps.integrations.models import ContactSubscription
from apps.contacts.models import Contact, ContactEmail, ContactPhone
from apps.integrations.services.google_auth import GoogleAuthService, GoogleAuthError

logger = logging.getLogger(__name__)


class ContactsSyncError(Exception):
    """Error durante sincronización de contactos."""
    pass


class ContactsService:
    """
    Servicio para sincronización de Google People (Contacts).

    IMPORTANTE: Sincroniza directamente con el modelo Contact de apps/contacts.
    No usa un modelo intermedio ImportedContact.

    Características:
    - Sincronización incremental con syncToken
    - Creación/actualización directa en Contact
    - Sincronización de emails y teléfonos adicionales
    - Política de eliminación: solo contactos de fuente 'google'
    """

    PERSON_FIELDS = [
        'names',
        'emailAddresses',
        'phoneNumbers',
        'organizations',
        'addresses',
        'photos',
        'metadata'
    ]

    def __init__(self, subscription: ContactSubscription):
        """
        Inicializa el servicio.

        Args:
            subscription: Suscripción de contactos del usuario
        """
        self.subscription = subscription
        self.user = subscription.user
        self.auth_service = GoogleAuthService(self.user)
        self._service = None

    @property
    def service(self):
        """Cliente de Google People API (lazy loading)."""
        if self._service is None:
            self._service = self.auth_service.get_people_service()
        return self._service

    def sync(self) -> Dict[str, Any]:
        """
        Ejecuta sincronización de contactos de Google → Contact model.

        Returns:
            Dict con estadísticas:
            {
                'created': int,
                'updated': int,
                'deleted': int,
                'skipped': int,
                'errors': List[str]
            }
        """
        stats = {
            'created': 0,
            'updated': 0,
            'deleted': 0,
            'skipped': 0,
            'errors': []
        }

        try:
            if self.subscription.sync_token:
                stats = self._sync_incremental(stats)
            else:
                stats = self._sync_full(stats)

            self.subscription.last_synced_at = timezone.now()
            self.subscription.last_error = ''
            self.subscription.error_count = 0
            self.subscription.save(update_fields=[
                'last_synced_at', 'last_error', 'error_count', 'updated_at'
            ])

            logger.info(
                f"Sync de contactos completado para usuario {self.user.id}: {stats}"
            )

        except HttpError as e:
            if e.resp.status == 410:
                # Token expirado, reiniciar sync
                logger.warning("SyncToken de contactos expirado, reiniciando sync")
                self.subscription.sync_token = None
                self.subscription.save(update_fields=['sync_token'])
                return self.sync()
            else:
                self._handle_error(e, stats)

        except GoogleAuthError as e:
            self._handle_error(e, stats)

        except Exception as e:
            self._handle_error(e, stats)

        return stats

    def _sync_full(self, stats: Dict) -> Dict:
        """Sincronización completa de contactos."""
        page_token = None

        while True:
            response = self.service.people().connections().list(
                resourceName='people/me',
                pageSize=1000,
                personFields=','.join(self.PERSON_FIELDS),
                pageToken=page_token,
                requestSyncToken=True
            ).execute()

            contacts = response.get('connections', [])
            logger.debug(f"Procesando {len(contacts)} contactos de Google")

            for contact_data in contacts:
                try:
                    self._upsert_contact(contact_data, stats)
                except Exception as e:
                    error_msg = f"Error procesando contacto: {e}"
                    logger.error(error_msg)
                    stats['errors'].append(error_msg)

            page_token = response.get('nextPageToken')
            if not page_token:
                sync_token = response.get('nextSyncToken')
                if sync_token:
                    self.subscription.sync_token = sync_token
                    self.subscription.save(update_fields=['sync_token'])
                break

        return stats

    def _sync_incremental(self, stats: Dict) -> Dict:
        """Sincronización incremental de contactos."""
        response = self.service.people().connections().list(
            resourceName='people/me',
            pageSize=1000,
            personFields=','.join(self.PERSON_FIELDS),
            syncToken=self.subscription.sync_token,
            requestSyncToken=True
        ).execute()

        contacts = response.get('connections', [])
        logger.debug(f"Sync incremental: {len(contacts)} contactos modificados")

        for contact_data in contacts:
            try:
                metadata = contact_data.get('metadata', {})
                if metadata.get('deleted'):
                    self._handle_deleted_contact(contact_data, stats)
                else:
                    self._upsert_contact(contact_data, stats)
            except Exception as e:
                error_msg = f"Error procesando contacto: {e}"
                logger.error(error_msg)
                stats['errors'].append(error_msg)

        new_token = response.get('nextSyncToken')
        if new_token:
            self.subscription.sync_token = new_token
            self.subscription.save(update_fields=['sync_token'])

        return stats

    @transaction.atomic
    def _upsert_contact(self, contact_data: Dict, stats: Dict):
        """
        Crea o actualiza un Contact directamente en apps/contacts.
        """
        resource_name = contact_data['resourceName']

        # Extraer datos principales
        names = contact_data.get('names', [])
        primary_name = names[0] if names else {}

        emails = contact_data.get('emailAddresses', [])
        primary_email = emails[0].get('value', '') if emails else ''

        phones = contact_data.get('phoneNumbers', [])
        primary_phone = phones[0].get('value', '') if phones else ''

        orgs = contact_data.get('organizations', [])
        primary_org = orgs[0] if orgs else {}

        addresses = contact_data.get('addresses', [])
        primary_address = addresses[0] if addresses else {}

        # Preparar datos para Contact
        contact_defaults = {
            'first_name': primary_name.get('givenName', ''),
            'last_name': primary_name.get('familyName', ''),
            'company_name': primary_org.get('name', ''),
            'job_title': primary_org.get('title', ''),
            'primary_email': primary_email,
            'primary_phone': primary_phone,
            'address': primary_address.get('streetAddress', ''),
            'city': primary_address.get('city', ''),
            'state': primary_address.get('region', ''),
            'country': primary_address.get('country', ''),
            'postal_code': primary_address.get('postalCode', ''),
            # Campos de sincronización Google
            'google_etag': contact_data.get('etag', ''),
            'google_synced_at': timezone.now(),
            'google_raw_data': contact_data,
            'source': 'google',
            'contact_type': 'person',
        }

        # Buscar contacto existente por google_resource_name
        contact, created = Contact.objects.update_or_create(
            created_by=self.user,
            google_resource_name=resource_name,
            defaults=contact_defaults
        )

        if created:
            stats['created'] += 1
            logger.info(f"Nuevo contacto creado: {contact}")
        else:
            stats['updated'] += 1
            logger.debug(f"Contacto actualizado: {contact}")

        # Sincronizar emails adicionales
        self._sync_contact_emails(contact, emails)

        # Sincronizar teléfonos adicionales
        self._sync_contact_phones(contact, phones)

    def _sync_contact_emails(self, contact: Contact, emails: List[Dict]):
        """
        Sincroniza emails adicionales del contacto.
        """
        if len(emails) <= 1:
            return  # Solo hay email principal, ya guardado

        for email_data in emails[1:]:  # Skip primary
            email_value = email_data.get('value', '')
            if not email_value:
                continue

            email_type = email_data.get('type', 'other')
            label_map = {
                'work': 'work',
                'home': 'personal',
                'other': 'other',
            }

            ContactEmail.objects.update_or_create(
                contact=contact,
                email=email_value,
                defaults={
                    'label': label_map.get(email_type, 'other'),
                    'is_primary': False,
                }
            )

    def _sync_contact_phones(self, contact: Contact, phones: List[Dict]):
        """
        Sincroniza teléfonos adicionales del contacto.
        """
        if len(phones) <= 1:
            return  # Solo hay teléfono principal

        for phone_data in phones[1:]:  # Skip primary
            phone_value = phone_data.get('value', '')
            if not phone_value:
                continue

            phone_type = phone_data.get('type', 'other')
            label_map = {
                'mobile': 'mobile',
                'work': 'work',
                'home': 'home',
                'other': 'other',
            }

            ContactPhone.objects.update_or_create(
                contact=contact,
                phone=phone_value,
                defaults={
                    'label': label_map.get(phone_type, 'other'),
                    'is_primary': False,
                }
            )

    def _handle_deleted_contact(self, contact_data: Dict, stats: Dict):
        """
        Maneja contactos eliminados en Google.

        POLÍTICA:
        - Contactos con source='google' se eliminan (soft delete)
        - Contactos con source='manual' se desvinculan pero se conservan
        """
        resource_name = contact_data['resourceName']

        try:
            contact = Contact.objects.get(
                created_by=self.user,
                google_resource_name=resource_name
            )

            if contact.source == 'google':
                # Soft delete (BaseModel)
                contact.delete()
                stats['deleted'] += 1
                logger.info(f"Contacto eliminado (sync Google): {contact}")
            else:
                # Desvincular de Google pero conservar
                contact.google_resource_name = ''
                contact.google_etag = ''
                contact.google_synced_at = None
                contact.google_raw_data = {}
                contact.save(update_fields=[
                    'google_resource_name',
                    'google_etag',
                    'google_synced_at',
                    'google_raw_data',
                    'updated_at'
                ])
                stats['skipped'] += 1
                logger.info(
                    f"Contacto desvinculado de Google (fuente manual): {contact}"
                )

        except Contact.DoesNotExist:
            pass

    def _handle_error(self, error: Exception, stats: Dict):
        """Maneja errores de sincronización."""
        error_msg = str(error)[:500]
        logger.error(f"Error en sync de contactos: {error_msg}")

        self.subscription.error_count += 1
        self.subscription.last_error = error_msg
        self.subscription.save(update_fields=['error_count', 'last_error', 'updated_at'])

        stats['errors'].append(error_msg)

    def get_sync_stats(self) -> Dict[str, Any]:
        """
        Obtiene estadísticas de sincronización.

        Returns:
            Dict con estadísticas del estado actual
        """
        google_contacts_count = Contact.objects.filter(
            created_by=self.user,
            source='google',
            is_deleted=False
        ).count()

        return {
            'total_google_contacts': google_contacts_count,
            'last_synced_at': self.subscription.last_synced_at,
            'sync_enabled': self.subscription.sync_enabled,
            'has_errors': bool(self.subscription.last_error),
            'error_count': self.subscription.error_count,
        }
