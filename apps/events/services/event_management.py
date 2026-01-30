"""
Servicio de gestión de eventos.

Maneja la lógica de negocio relacionada con eventos,
creación, actualización, y gestión de estados.
"""

from django.db import transaction
from django.utils import timezone
from django.core.exceptions import ValidationError
import logging

from apps.events.models import Event, EventCategory, Venue, Setlist, SetlistSong
from apps.tours.models import Tour

logger = logging.getLogger(__name__)


class EventManagementService:
    """
    Servicio para gestión de eventos.

    Proporciona métodos para crear, actualizar y gestionar
    el ciclo de vida de los eventos.

    Ejemplo de uso:
        ```python
        service = EventManagementService()
        event = service.create_event(
            tour=tour,
            venue=venue,
            category=category,
            title="Summer Concert",
            date=datetime.now() + timedelta(days=30)
        )
        ```
    """

    @transaction.atomic
    def create_event(
        self,
        tour: Tour,
        venue: Venue,
        category: EventCategory,
        title: str,
        date,
        **kwargs
    ) -> Event:
        """
        Crea un nuevo evento.

        Args:
            tour: Tour al que pertenece
            venue: Lugar del evento
            category: Categoría del evento
            title: Título del evento
            date: Fecha y hora del evento
            **kwargs: Campos adicionales

        Returns:
            Event: Evento creado

        Raises:
            ValidationError: Si los datos son inválidos
        """
        # Validar que la fecha sea futura para eventos confirmados
        status = kwargs.get('status', 'draft')
        if status in ['scheduled', 'confirmed'] and date < timezone.now():
            raise ValidationError(
                'La fecha debe ser futura para eventos programados o confirmados.'
            )

        # Crear evento
        event = Event.objects.create(
            tour=tour,
            venue=venue,
            category=category,
            title=title,
            date=date,
            **kwargs
        )

        logger.info(
            f"Event created: {event.title}",
            extra={
                'event_id': event.id,
                'tour_id': tour.id,
                'venue_id': venue.id
            }
        )

        return event

    @transaction.atomic
    def duplicate_event(self, event: Event, new_date=None) -> Event:
        """
        Duplica un evento existente.

        Crea una copia del evento con una nueva fecha.
        No copia setlists ni vuelos.

        Args:
            event: Evento a duplicar
            new_date: Nueva fecha (opcional)

        Returns:
            Event: Evento duplicado
        """
        # Preparar datos para duplicación
        event_data = {
            'tour': event.tour,
            'venue': event.venue,
            'category': event.category,
            'title': f"{event.title} (Copia)",
            'description': event.description,
            'date': new_date or event.date,
            'doors_open_time': event.doors_open_time,
            'show_start_time': event.show_start_time,
            'expected_end_time': event.expected_end_time,
            'status': 'draft',  # Siempre empieza como borrador
            'ticket_price_min': event.ticket_price_min,
            'ticket_price_max': event.ticket_price_max,
            'currency': event.currency,
            'expected_attendance': event.expected_attendance,
            'technical_rider': event.technical_rider,
            'hospitality_rider': event.hospitality_rider,
        }

        duplicated_event = Event.objects.create(**event_data)

        logger.info(
            f"Event duplicated: {event.title} -> {duplicated_event.title}",
            extra={
                'original_event_id': event.id,
                'duplicated_event_id': duplicated_event.id
            }
        )

        return duplicated_event

    @transaction.atomic
    def confirm_event(self, event: Event) -> Event:
        """
        Confirma un evento.

        Cambia el estado a 'confirmed' y realiza validaciones.

        Args:
            event: Evento a confirmar

        Returns:
            Event: Evento confirmado

        Raises:
            ValidationError: Si el evento no puede ser confirmado
        """
        if event.status not in ['draft', 'scheduled']:
            raise ValidationError(
                'Solo se pueden confirmar eventos en borrador o programados'
            )

        if event.date < timezone.now():
            raise ValidationError(
                'No se puede confirmar un evento con fecha pasada'
            )

        event.status = 'confirmed'
        event.save(update_fields=['status'])

        logger.info(
            f"Event confirmed: {event.title}",
            extra={'event_id': event.id}
        )

        return event

    @transaction.atomic
    def cancel_event(self, event: Event, reason: str = None) -> Event:
        """
        Cancela un evento.

        Cambia el estado a 'cancelled' y registra la razón.

        Args:
            event: Evento a cancelar
            reason: Razón de cancelación (opcional)

        Returns:
            Event: Evento cancelado

        Raises:
            ValidationError: Si el evento no puede ser cancelado
        """
        if not event.can_be_cancelled():
            raise ValidationError(
                'Este evento no puede ser cancelado en su estado actual'
            )

        event.status = 'cancelled'

        if reason:
            cancellation_note = f"\n\n[{timezone.now().strftime('%Y-%m-%d %H:%M')}] Cancelado: {reason}"
            event.notes = (event.notes or '') + cancellation_note

        event.save(update_fields=['status', 'notes'])

        logger.warning(
            f"Event cancelled: {event.title}",
            extra={
                'event_id': event.id,
                'reason': reason
            }
        )

        # TODO: Enviar notificaciones a miembros del tour
        # TODO: Enviar emails a compradores de tickets (si aplica)

        return event

    @transaction.atomic
    def complete_event(self, event: Event, actual_attendance: int = None) -> Event:
        """
        Marca un evento como completado.

        Registra asistencia real y cambia estado a 'completed'.

        Args:
            event: Evento a completar
            actual_attendance: Asistencia real (opcional)

        Returns:
            Event: Evento completado

        Raises:
            ValidationError: Si el evento no puede ser completado
        """
        if not event.can_be_completed():
            raise ValidationError(
                'Este evento no puede ser completado en su estado actual'
            )

        event.status = 'completed'

        if actual_attendance is not None:
            event.actual_attendance = actual_attendance

        event.save(update_fields=['status', 'actual_attendance'])

        logger.info(
            f"Event completed: {event.title}",
            extra={
                'event_id': event.id,
                'actual_attendance': actual_attendance
            }
        )

        # TODO: Calcular revenue si hay datos de tickets
        # TODO: Generar reporte automático del evento

        return event

    @transaction.atomic
    def postpone_event(self, event: Event, new_date, reason: str = None) -> Event:
        """
        Pospone un evento a una nueva fecha.

        Cambia la fecha y marca como postponed.

        Args:
            event: Evento a posponer
            new_date: Nueva fecha
            reason: Razón del cambio (opcional)

        Returns:
            Event: Evento pospuesto

        Raises:
            ValidationError: Si el evento no puede ser pospuesto
        """
        if event.status not in ['draft', 'scheduled', 'confirmed']:
            raise ValidationError(
                'Solo se pueden posponer eventos que no hayan ocurrido'
            )

        if new_date < timezone.now():
            raise ValidationError(
                'La nueva fecha debe ser futura'
            )

        old_date = event.date
        event.date = new_date
        event.status = 'postponed'

        if reason:
            postpone_note = (
                f"\n\n[{timezone.now().strftime('%Y-%m-%d %H:%M')}] "
                f"Pospuesto de {old_date.strftime('%Y-%m-%d')} a {new_date.strftime('%Y-%m-%d')}: {reason}"
            )
            event.notes = (event.notes or '') + postpone_note

        event.save(update_fields=['date', 'status', 'notes'])

        logger.warning(
            f"Event postponed: {event.title}",
            extra={
                'event_id': event.id,
                'old_date': old_date,
                'new_date': new_date,
                'reason': reason
            }
        )

        # TODO: Enviar notificaciones de cambio de fecha

        return event

    @transaction.atomic
    def create_setlist_for_event(
        self,
        event: Event,
        setlist_type: str = 'main',
        songs: list = None,
        **kwargs
    ) -> Setlist:
        """
        Crea un setlist para un evento.

        Args:
            event: Evento del setlist
            setlist_type: Tipo de setlist (main, encore, etc.)
            songs: Lista de canciones con formato:
                [
                    {'song_title': 'Song 1', 'duration_minutes': 4},
                    {'song_title': 'Song 2', 'artist': 'Cover Artist', 'is_cover': True}
                ]
            **kwargs: Campos adicionales del setlist

        Returns:
            Setlist: Setlist creado
        """
        setlist = Setlist.objects.create(
            event=event,
            type=setlist_type,
            **kwargs
        )

        if songs:
            for index, song_data in enumerate(songs, start=1):
                SetlistSong.objects.create(
                    setlist=setlist,
                    order=index,
                    **song_data
                )

        logger.info(
            f"Setlist created for event: {event.title}",
            extra={
                'event_id': event.id,
                'setlist_id': setlist.id,
                'songs_count': len(songs) if songs else 0
            }
        )

        return setlist

    def get_event_summary(self, event: Event) -> dict:
        """
        Obtiene un resumen completo del evento.

        Args:
            event: Evento a resumir

        Returns:
            dict: Resumen del evento con estadísticas
        """
        setlists = event.setlists.all()
        flights = event.flights.all()

        total_songs = sum(s.get_total_songs() for s in setlists)
        total_duration = sum(s.get_total_duration() for s in setlists)

        summary = {
            'event': {
                'uuid': str(event.uuid),
                'title': event.title,
                'date': event.date,
                'status': event.status,
                'venue': {
                    'name': event.venue.name,
                    'city': event.venue.city,
                    'country': event.venue.country,
                    'capacity': event.venue.capacity
                },
                'category': event.category.name,
            },
            'timing': {
                'doors_open': event.doors_open_time,
                'show_start': event.show_start_time,
                'expected_end': event.expected_end_time,
                'is_today': event.is_today(),
                'days_until': event.days_until(),
            },
            'attendance': {
                'expected': event.expected_attendance,
                'actual': event.actual_attendance,
                'venue_capacity': event.venue.capacity,
                'is_sold_out': event.is_sold_out,
            },
            'setlists': {
                'count': setlists.count(),
                'total_songs': total_songs,
                'total_duration_minutes': total_duration,
            },
            'flights': {
                'count': flights.count(),
            },
            'tickets': {
                'price_range': event.get_ticket_price_range(),
                'ticket_url': event.ticket_url,
            }
        }

        return summary

    def get_events_needing_attention(self, tour: Tour) -> dict:
        """
        Obtiene eventos que requieren atención.

        Identifica eventos con información faltante o problemas.

        Args:
            tour: Tour a revisar

        Returns:
            dict: Eventos categorizados por tipo de atención
        """
        events = tour.events.filter(
            status__in=['draft', 'scheduled', 'confirmed']
        )

        attention_needed = {
            'missing_venue_info': [],
            'missing_setlist': [],
            'missing_flight_info': [],
            'no_ticket_info': [],
            'past_due_confirmation': [],
        }

        for event in events:
            # Venue sin información completa
            if not event.venue.address or not event.venue.latitude:
                attention_needed['missing_venue_info'].append({
                    'event_uuid': str(event.uuid),
                    'title': event.title,
                    'date': event.date
                })

            # Sin setlist
            if not event.setlists.exists():
                attention_needed['missing_setlist'].append({
                    'event_uuid': str(event.uuid),
                    'title': event.title,
                    'date': event.date
                })

            # Sin vuelos (si el evento es en otra ciudad/país)
            # TODO: Implementar lógica más sofisticada

            # Sin información de tickets
            if not event.ticket_url and not event.ticket_price_min:
                attention_needed['no_ticket_info'].append({
                    'event_uuid': str(event.uuid),
                    'title': event.title,
                    'date': event.date
                })

            # Eventos programados hace más de 7 días sin confirmar
            days_until = event.days_until()
            if event.status == 'scheduled' and days_until <= 7:
                attention_needed['past_due_confirmation'].append({
                    'event_uuid': str(event.uuid),
                    'title': event.title,
                    'date': event.date,
                    'days_until': days_until
                })

        return attention_needed
