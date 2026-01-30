"""
Servicio de ruteo de eventos a Tours.

Determina a qué Tour debe asignarse un evento importado
basándose en la fecha del evento y los rangos de fechas de los Tours.
"""

import logging
from datetime import timedelta
from typing import Dict, Any, List, TYPE_CHECKING

from django.db.models import Q

if TYPE_CHECKING:
    from apps.tours.models import Tour
    from apps.integrations.models import ImportedEvent

logger = logging.getLogger(__name__)


class EventRouter:
    """
    Lógica de ruteo de eventos a Tours.

    Criterios de asignación (en orden de prioridad):
    1. Si tiene tour_id en propiedades extendidas → asignar directamente
    2. Si fecha cae en rango de UN solo Tour → asignar automáticamente
    3. Si fecha cae en múltiples Tours → marcar como ambiguo
    4. Si no coincide con ningún Tour → marcar como no_match

    El rango del Tour incluye DAYS_BEFORE_TOUR días antes del start_date
    para capturar eventos de preparación (viajes, ensayos, etc.).
    """

    # Días de margen antes del inicio del Tour
    DAYS_BEFORE_TOUR = 3

    def __init__(self, user):
        """
        Inicializa el router.

        Args:
            user: Usuario de Django para filtrar Tours
        """
        self.user = user

    def route_event(self, imported_event: 'ImportedEvent') -> Dict[str, Any]:
        """
        Determina a qué Tour debe asignarse un evento.

        Args:
            imported_event: Evento importado a rutear

        Returns:
            Dict con resultado del ruteo:
            {
                'status': 'assigned' | 'ambiguous' | 'no_match',
                'tour': Tour | None,
                'matching_tours': List[Tour]
            }
        """
        # Primero verificar si ya tiene tour_id en propiedades extendidas
        existing_tour_id = imported_event.get_tour_id_from_extended_properties()
        if existing_tour_id:
            tour = self._get_tour_by_uuid(existing_tour_id)
            if tour:
                return {
                    'status': 'assigned',
                    'tour': tour,
                    'matching_tours': [tour]
                }

        # Buscar por rango de fechas
        event_date = imported_event.start_datetime.date()
        matching_tours = self._find_matching_tours(event_date)

        if len(matching_tours) == 0:
            return {
                'status': 'no_match',
                'tour': None,
                'matching_tours': []
            }

        elif len(matching_tours) == 1:
            return {
                'status': 'assigned',
                'tour': matching_tours[0],
                'matching_tours': matching_tours
            }

        else:
            # Múltiples Tours coinciden - requiere asignación manual
            return {
                'status': 'ambiguous',
                'tour': None,
                'matching_tours': matching_tours
            }

    def _find_matching_tours(self, event_date) -> List['Tour']:
        """
        Encuentra Tours cuyo rango incluya la fecha del evento.

        El rango efectivo es:
        (start_date - DAYS_BEFORE_TOUR) hasta end_date

        Args:
            event_date: Fecha del evento a buscar

        Returns:
            Lista de Tours que coinciden con la fecha
        """
        from apps.tours.models import Tour, TourMember

        # Obtener IDs de tours donde el usuario es owner o miembro activo
        user_tour_ids = Tour.objects.filter(
            Q(owner=self.user) |
            Q(members__user=self.user, members__is_active=True)
        ).values_list('id', flat=True).distinct()

        # Buscar Tours activos donde la fecha del evento esté en el rango
        matching = Tour.objects.filter(
            id__in=user_tour_ids,
            status__in=['draft', 'active'],
            is_deleted=False,
        ).filter(
            # La fecha del evento debe ser >= (start_date - margen)
            start_date__lte=event_date + timedelta(days=self.DAYS_BEFORE_TOUR),
            # La fecha del evento debe ser <= end_date
            end_date__gte=event_date
        ).order_by('start_date')

        tours = list(matching)

        if tours:
            logger.debug(
                f"Encontrados {len(tours)} tours para fecha {event_date}: "
                f"{[t.name for t in tours]}"
            )

        return tours

    def _get_tour_by_uuid(self, tour_uuid: str) -> 'Tour':
        """
        Obtiene un Tour por UUID, verificando que el usuario tenga acceso.

        Args:
            tour_uuid: UUID del Tour

        Returns:
            Tour si existe y el usuario tiene acceso, None en caso contrario
        """
        from apps.tours.models import Tour

        try:
            return Tour.objects.filter(
                Q(owner=self.user) |
                Q(members__user=self.user, members__is_active=True)
            ).distinct().get(uuid=tour_uuid, is_deleted=False)
        except Tour.DoesNotExist:
            return None

    def reassign_event(
        self,
        imported_event: 'ImportedEvent',
        tour: 'Tour'
    ) -> bool:
        """
        Reasigna manualmente un evento a un Tour.

        Usado para resolver eventos ambiguos o corregir asignaciones.
        También actualiza las propiedades extendidas en Google Calendar.

        Args:
            imported_event: Evento a reasignar
            tour: Tour destino

        Returns:
            True si se reasignó exitosamente
        """
        imported_event.tour = tour
        imported_event.import_status = 'assigned'
        imported_event.save(update_fields=['tour', 'import_status', 'updated_at'])

        logger.info(
            f"Evento {imported_event.google_event_id} reasignado manualmente "
            f"a tour {tour.uuid}"
        )

        # Actualizar propiedades en Google Calendar
        try:
            from apps.integrations.services.calendar_service import CalendarService
            service = CalendarService(imported_event.subscription)
            service._mark_event_with_tour_id(imported_event, tour)
        except Exception as e:
            logger.warning(
                f"No se pudo actualizar propiedades en Google: {e}"
            )

        return True

    def get_ambiguous_events_for_user(self) -> List['ImportedEvent']:
        """
        Obtiene todos los eventos ambiguos del usuario.

        Returns:
            Lista de ImportedEvents con status 'ambiguous'
        """
        from apps.integrations.models import ImportedEvent

        return list(ImportedEvent.objects.filter(
            subscription__user=self.user,
            import_status='ambiguous'
        ).select_related('subscription').order_by('start_datetime'))
