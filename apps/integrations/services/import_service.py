"""
Servicio de importación de eventos.

Convierte ImportedEvent en Event o Activity según la selección del usuario.
"""

import logging
from typing import Dict, Any, Optional

from django.db import transaction
from django.utils import timezone

from apps.integrations.models import ImportedEvent
from apps.events.models import Event, Activity, ActivityType, EventCategory, Venue

logger = logging.getLogger(__name__)


class ImportError(Exception):
    """Error durante importación de evento."""
    pass


class ImportService:
    """
    Servicio para convertir ImportedEvent en Event o Activity.

    Cuando el usuario selecciona un evento de la vista previa,
    este servicio crea el objeto correspondiente en el sistema.
    """

    @transaction.atomic
    def import_as_event(
        self,
        imported_event: ImportedEvent,
        additional_data: Optional[Dict] = None
    ) -> Event:
        """
        Convierte un ImportedEvent en un Event.

        Args:
            imported_event: Evento importado a convertir
            additional_data: Datos adicionales del usuario:
                - category_id: ID de EventCategory
                - venue_id: ID de Venue (opcional)
                - status: Estado inicial del evento

        Returns:
            Event creado

        Raises:
            ImportError: Si falla la importación
        """
        if imported_event.import_status != 'assigned':
            raise ImportError(
                "El evento debe estar asignado a un tour antes de importar"
            )

        if not imported_event.tour:
            raise ImportError("El evento no tiene tour asignado")

        additional_data = additional_data or {}

        # Obtener categoría
        category_id = additional_data.get('category_id')
        if not category_id:
            # Usar categoría por defecto o la primera disponible
            category = EventCategory.objects.filter(is_active=True).first()
            if not category:
                raise ImportError("No hay categorías de evento disponibles")
        else:
            try:
                category = EventCategory.objects.get(id=category_id, is_active=True)
            except EventCategory.DoesNotExist:
                raise ImportError(f"Categoría {category_id} no encontrada")

        # Obtener o crear venue
        venue = self._get_or_create_venue(imported_event, additional_data)

        # Crear Event
        event = Event.objects.create(
            tour=imported_event.tour,
            category=category,
            venue=venue,
            title=imported_event.summary[:255],
            description=imported_event.description,
            date=imported_event.start_datetime,
            status=additional_data.get('status', 'scheduled'),
            notes=f"Importado desde Google Calendar: {imported_event.google_html_link}",
        )

        # Actualizar ImportedEvent
        imported_event.import_status = 'imported'
        imported_event.imported_as_type = 'event'
        imported_event.imported_event = event
        imported_event.save(update_fields=[
            'import_status',
            'imported_as_type',
            'imported_event',
            'updated_at'
        ])

        logger.info(
            f"ImportedEvent {imported_event.id} importado como Event {event.id}"
        )

        return event

    @transaction.atomic
    def import_as_activity(
        self,
        imported_event: ImportedEvent,
        activity_type_id: int,
        additional_data: Optional[Dict] = None
    ) -> Activity:
        """
        Convierte un ImportedEvent en una Activity.

        Args:
            imported_event: Evento importado a convertir
            activity_type_id: ID del ActivityType
            additional_data: Datos adicionales del usuario:
                - venue_id: ID de Venue (opcional)
                - status: Estado inicial
                - priority: Prioridad

        Returns:
            Activity creada

        Raises:
            ImportError: Si falla la importación
        """
        if imported_event.import_status != 'assigned':
            raise ImportError(
                "El evento debe estar asignado a un tour antes de importar"
            )

        if not imported_event.tour:
            raise ImportError("El evento no tiene tour asignado")

        additional_data = additional_data or {}

        # Obtener ActivityType
        try:
            activity_type = ActivityType.objects.get(id=activity_type_id)
        except ActivityType.DoesNotExist:
            raise ImportError(f"ActivityType {activity_type_id} no encontrado")

        # Obtener venue si se especificó
        venue = None
        venue_id = additional_data.get('venue_id')
        if venue_id:
            try:
                venue = Venue.objects.get(id=venue_id)
            except Venue.DoesNotExist:
                pass

        # Crear Activity
        activity = Activity.objects.create(
            tour=imported_event.tour,
            activity_type=activity_type,
            venue=venue,
            title=imported_event.summary[:200],
            description=imported_event.description,
            scheduled_at=imported_event.start_datetime,
            end_at=imported_event.end_datetime,
            timezone=imported_event.timezone,
            location_name=imported_event.location[:200] if imported_event.location else '',
            status=additional_data.get('status', 'scheduled'),
            priority=additional_data.get('priority', 'normal'),
            all_day=imported_event.all_day,
            external_id=imported_event.google_event_id,
            external_source='google_calendar',
            last_synced_at=timezone.now(),
            notes=f"Importado desde Google Calendar: {imported_event.google_html_link}",
        )

        # Actualizar ImportedEvent
        imported_event.import_status = 'imported'
        imported_event.imported_as_type = 'activity'
        imported_event.imported_activity = activity
        imported_event.save(update_fields=[
            'import_status',
            'imported_as_type',
            'imported_activity',
            'updated_at'
        ])

        logger.info(
            f"ImportedEvent {imported_event.id} importado como Activity {activity.id}"
        )

        return activity

    def _get_or_create_venue(
        self,
        imported_event: ImportedEvent,
        additional_data: Dict
    ) -> Venue:
        """
        Obtiene venue existente o crea uno nuevo basado en la ubicación.
        """
        venue_id = additional_data.get('venue_id')

        if venue_id:
            try:
                return Venue.objects.get(id=venue_id)
            except Venue.DoesNotExist:
                pass

        location = imported_event.location
        if not location:
            # Crear venue placeholder
            venue, _ = Venue.objects.get_or_create(
                name="Ubicación por definir",
                city="Por definir",
                country="Por definir",
                defaults={
                    'venue_type': 'other',
                }
            )
            return venue

        # Intentar encontrar venue existente por nombre
        existing = Venue.objects.filter(name__iexact=location[:255]).first()
        if existing:
            return existing

        # Crear nuevo venue
        venue = Venue.objects.create(
            name=location[:255],
            city="Por definir",
            country="Por definir",
            venue_type='other',
            notes=f"Creado automáticamente desde Google Calendar"
        )

        logger.info(f"Venue creado automáticamente: {venue.name}")
        return venue

    def mark_as_ignored(self, imported_event: ImportedEvent) -> bool:
        """
        Marca un evento como ignorado.

        El usuario decide no importar este evento.

        Args:
            imported_event: Evento a ignorar

        Returns:
            True si se marcó exitosamente
        """
        imported_event.import_status = 'ignored'
        imported_event.save(update_fields=['import_status', 'updated_at'])

        logger.info(f"ImportedEvent {imported_event.id} marcado como ignorado")
        return True

    def get_import_stats(self, user) -> Dict[str, int]:
        """
        Obtiene estadísticas de importación para un usuario.

        Args:
            user: Usuario

        Returns:
            Dict con conteos por estado
        """
        from django.db.models import Count

        stats = ImportedEvent.objects.filter(
            subscription__user=user
        ).values('import_status').annotate(
            count=Count('id')
        )

        result = {
            'pending': 0,
            'assigned': 0,
            'ambiguous': 0,
            'no_match': 0,
            'imported': 0,
            'ignored': 0,
        }

        for stat in stats:
            result[stat['import_status']] = stat['count']

        return result
