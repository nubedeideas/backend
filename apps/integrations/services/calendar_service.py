"""
Servicio de sincronización con Google Calendar.

Implementa sincronización incremental usando syncToken
y ruteo automático de eventos a Tours.
"""

import logging
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any

from django.utils import timezone
from django.db import transaction
from googleapiclient.errors import HttpError

from apps.integrations.models import CalendarSubscription, ImportedEvent
from apps.integrations.services.google_auth import GoogleAuthService, GoogleAuthError
from apps.integrations.services.event_router import EventRouter

logger = logging.getLogger(__name__)


class CalendarSyncError(Exception):
    """Error durante sincronización de calendario."""
    pass


class CalendarService:
    """
    Servicio para sincronización de Google Calendar.

    Implementa sincronización incremental con syncToken siguiendo
    las mejores prácticas de la API de Google Calendar.

    Características:
    - Sincronización incremental (solo cambios desde última sync)
    - Manejo automático de token expirado (error 410)
    - Ruteo automático de eventos a Tours por fechas
    - Marcado de eventos procesados con propiedades extendidas
    """

    def __init__(self, subscription: CalendarSubscription):
        """
        Inicializa el servicio.

        Args:
            subscription: Suscripción de calendario a sincronizar
        """
        self.subscription = subscription
        self.user = subscription.user
        self.auth_service = GoogleAuthService(self.user)
        self.router = EventRouter(self.user)
        self._service = None

    @property
    def service(self):
        """Cliente de Google Calendar API (lazy loading)."""
        if self._service is None:
            self._service = self.auth_service.get_calendar_service()
        return self._service

    def sync(self) -> Dict[str, Any]:
        """
        Ejecuta sincronización incremental del calendario.

        Returns:
            Dict con estadísticas:
            {
                'created': int,
                'updated': int,
                'deleted': int,
                'routed': int,
                'ambiguous': int,
                'no_match': int,
                'errors': List[str]
            }
        """
        stats = {
            'created': 0,
            'updated': 0,
            'deleted': 0,
            'routed': 0,
            'ambiguous': 0,
            'no_match': 0,
            'errors': []
        }

        try:
            events = self._fetch_events()
            stats = self._process_events(events, stats)

            # Actualizar estado de la suscripción
            self.subscription.last_synced_at = timezone.now()
            self.subscription.error_count = 0
            self.subscription.last_error = ''
            self.subscription.save(update_fields=[
                'last_synced_at', 'error_count', 'last_error', 'updated_at'
            ])

            logger.info(
                f"Sync completado para calendar {self.subscription.calendar_id}: {stats}"
            )

        except HttpError as e:
            if e.resp.status == 410:
                # SyncToken expirado - hacer sync completa
                logger.warning(
                    f"SyncToken expirado para subscription {self.subscription.id}, "
                    "reiniciando sincronización completa"
                )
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

    def _fetch_events(self) -> List[Dict]:
        """
        Obtiene eventos de Google Calendar.

        Usa syncToken para sincronización incremental si está disponible.
        """
        all_events = []
        page_token = None

        request_params = {
            'calendarId': self.subscription.calendar_id,
            'singleEvents': True,
            'orderBy': 'startTime',
            'maxResults': 250,
        }

        if self.subscription.sync_token:
            # Sincronización incremental
            request_params['syncToken'] = self.subscription.sync_token
            logger.info(
                f"Ejecutando sync incremental para subscription {self.subscription.id}"
            )
        else:
            # Sincronización completa - eventos desde 30 días atrás
            time_min = (timezone.now() - timedelta(days=30)).isoformat()
            request_params['timeMin'] = time_min
            logger.info(
                f"Ejecutando sync completa para subscription {self.subscription.id}"
            )

        while True:
            if page_token:
                request_params['pageToken'] = page_token

            response = self.service.events().list(**request_params).execute()
            all_events.extend(response.get('items', []))

            page_token = response.get('nextPageToken')
            if not page_token:
                # Guardar nuevo syncToken
                new_sync_token = response.get('nextSyncToken')
                if new_sync_token:
                    self.subscription.sync_token = new_sync_token
                    self.subscription.save(update_fields=['sync_token'])
                break

        logger.debug(f"Obtenidos {len(all_events)} eventos de Google Calendar")
        return all_events

    def _process_events(self, events: List[Dict], stats: Dict) -> Dict[str, Any]:
        """
        Procesa lista de eventos de Google.
        """
        for event_data in events:
            try:
                # Evento eliminado
                if event_data.get('status') == 'cancelled':
                    self._handle_deleted_event(event_data, stats)
                    continue

                # Crear o actualizar ImportedEvent
                imported_event = self._upsert_imported_event(event_data, stats)

                # Ejecutar ruteo si está pendiente
                if imported_event and imported_event.import_status == 'pending':
                    self._route_event(imported_event, stats)

            except Exception as e:
                error_msg = f"Error procesando evento {event_data.get('id')}: {e}"
                logger.error(error_msg)
                stats['errors'].append(error_msg)

        return stats

    @transaction.atomic
    def _upsert_imported_event(
        self,
        event_data: Dict,
        stats: Dict
    ) -> Optional[ImportedEvent]:
        """
        Crea o actualiza un ImportedEvent.
        """
        google_event_id = event_data['id']

        # Parsear fechas
        start = event_data.get('start', {})
        end = event_data.get('end', {})

        all_day = 'date' in start
        if all_day:
            start_dt = datetime.fromisoformat(start['date'])
            # Hacer timezone-aware
            start_dt = timezone.make_aware(
                datetime.combine(start_dt, datetime.min.time())
            )
            end_dt = None
            if end.get('date'):
                end_date = datetime.fromisoformat(end['date'])
                end_dt = timezone.make_aware(
                    datetime.combine(end_date, datetime.min.time())
                )
            tz = 'UTC'
        else:
            start_str = start.get('dateTime', '')
            start_dt = datetime.fromisoformat(start_str.replace('Z', '+00:00'))

            end_str = end.get('dateTime', '')
            end_dt = datetime.fromisoformat(end_str.replace('Z', '+00:00')) if end_str else None

            tz = start.get('timeZone', 'UTC')

        # Extraer propiedades extendidas
        extended_props = event_data.get('extendedProperties', {})
        private_props = extended_props.get('private', {})

        # Verificar si ya fue procesado por Giras
        giras_processed = private_props.get('giras_gpass') == 'true'

        # Parsear fechas de Google
        google_created = None
        google_updated = None
        if event_data.get('created'):
            try:
                google_created = datetime.fromisoformat(
                    event_data['created'].replace('Z', '+00:00')
                )
            except (ValueError, TypeError):
                pass

        if event_data.get('updated'):
            try:
                google_updated = datetime.fromisoformat(
                    event_data['updated'].replace('Z', '+00:00')
                )
            except (ValueError, TypeError):
                pass

        defaults = {
            'google_calendar_id': self.subscription.calendar_id,
            'summary': event_data.get('summary', 'Sin título')[:500],
            'description': event_data.get('description', ''),
            'location': event_data.get('location', '')[:500],
            'start_datetime': start_dt,
            'end_datetime': end_dt,
            'all_day': all_day,
            'timezone': tz,
            'google_created_at': google_created,
            'google_updated_at': google_updated,
            'google_etag': event_data.get('etag', ''),
            'google_html_link': event_data.get('htmlLink', ''),
            'google_ical_uid': event_data.get('iCalUID', ''),
            'is_recurring': bool(event_data.get('recurringEventId')),
            'recurring_event_id': event_data.get('recurringEventId', ''),
            'recurrence_rule': ','.join(event_data.get('recurrence', [])),
            'extended_properties': extended_props,
            'giras_processed': giras_processed,
        }

        imported_event, created = ImportedEvent.objects.update_or_create(
            subscription=self.subscription,
            google_event_id=google_event_id,
            defaults=defaults
        )

        if created:
            stats['created'] += 1
            logger.info(f"Nuevo evento importado: {imported_event.summary}")
        else:
            stats['updated'] += 1
            # Si ya fue importado como Event/Activity, no cambiar el estado
            if imported_event.import_status == 'imported':
                return imported_event

        # Si tiene tour_id en propiedades extendidas, asignar directamente
        existing_tour_id = private_props.get('tour_id')
        if existing_tour_id:
            from apps.tours.models import Tour
            try:
                tour = Tour.objects.get(
                    uuid=existing_tour_id,
                    is_deleted=False
                )
                # Verificar que el usuario tenga acceso al tour
                if tour.owner == self.user or tour.members.filter(
                    user=self.user, is_active=True
                ).exists():
                    imported_event.tour = tour
                    imported_event.import_status = 'assigned'
                    imported_event.save(update_fields=[
                        'tour', 'import_status', 'updated_at'
                    ])
                    stats['routed'] += 1
            except Tour.DoesNotExist:
                pass

        return imported_event

    def _route_event(self, imported_event: ImportedEvent, stats: Dict):
        """
        Ejecuta lógica de ruteo para asignar evento a un Tour.
        """
        result = self.router.route_event(imported_event)

        if result['status'] == 'assigned':
            imported_event.tour = result['tour']
            imported_event.import_status = 'assigned'
            stats['routed'] += 1

            # Marcar en Google Calendar con tour_id
            self._mark_event_with_tour_id(imported_event, result['tour'])

        elif result['status'] == 'ambiguous':
            imported_event.import_status = 'ambiguous'
            stats['ambiguous'] += 1
            logger.warning(
                f"Evento ambiguo (múltiples tours coinciden): {imported_event.summary}"
            )

        elif result['status'] == 'no_match':
            imported_event.import_status = 'no_match'
            stats['no_match'] += 1
            logger.debug(f"Evento sin match de tour: {imported_event.summary}")

        imported_event.save(update_fields=['tour', 'import_status', 'updated_at'])

    def _mark_event_with_tour_id(self, imported_event: ImportedEvent, tour):
        """
        Escribe tour_id y giras_gpass en las propiedades extendidas de Google.
        """
        try:
            # Obtener propiedades actuales
            current_props = imported_event.extended_properties or {}
            private_props = current_props.get('private', {})

            # Añadir nuestras propiedades
            private_props['tour_id'] = str(tour.uuid)
            private_props['giras_gpass'] = 'true'

            # PATCH al evento de Google
            self.service.events().patch(
                calendarId=self.subscription.calendar_id,
                eventId=imported_event.google_event_id,
                body={
                    'extendedProperties': {
                        'private': private_props
                    }
                }
            ).execute()

            imported_event.giras_processed = True
            imported_event.extended_properties = {
                **current_props,
                'private': private_props
            }
            imported_event.save(update_fields=[
                'giras_processed', 'extended_properties', 'updated_at'
            ])

            logger.info(
                f"Marcado evento {imported_event.google_event_id} "
                f"con tour_id={tour.uuid}"
            )

        except HttpError as e:
            logger.error(f"Error marcando evento en Google: {e}")

    def _handle_deleted_event(self, event_data: Dict, stats: Dict):
        """
        Maneja eventos eliminados en Google.
        """
        google_event_id = event_data['id']

        deleted_count, _ = ImportedEvent.objects.filter(
            subscription=self.subscription,
            google_event_id=google_event_id
        ).delete()

        if deleted_count:
            stats['deleted'] += 1
            logger.info(f"Evento eliminado de Google: {google_event_id}")

    def _handle_error(self, error: Exception, stats: Dict):
        """
        Maneja errores de sincronización.
        """
        error_msg = str(error)[:500]
        logger.error(
            f"Error en sync para subscription {self.subscription.id}: {error_msg}"
        )

        self.subscription.error_count += 1
        self.subscription.last_error = error_msg
        self.subscription.save(update_fields=['error_count', 'last_error', 'updated_at'])

        stats['errors'].append(error_msg)

    def get_calendar_info(self) -> Optional[Dict]:
        """
        Obtiene información del calendario de Google.

        Returns:
            Dict con información del calendario o None si falla
        """
        try:
            calendar = self.service.calendars().get(
                calendarId=self.subscription.calendar_id
            ).execute()

            return {
                'id': calendar.get('id'),
                'summary': calendar.get('summary'),
                'description': calendar.get('description'),
                'timeZone': calendar.get('timeZone'),
            }
        except HttpError as e:
            logger.error(f"Error obteniendo info de calendario: {e}")
            return None
