"""
Servicio de gestión de venues.

Maneja la lógica de negocio relacionada con venues,
incluyendo geolocalización, verificación y estadísticas.
"""

from django.db import transaction
from django.db.models import Count, Q
from decimal import Decimal
import logging

from apps.events.models import Venue

logger = logging.getLogger(__name__)


class VenueManagementService:
    """
    Servicio para gestión de venues.

    Proporciona métodos para crear, verificar y gestionar venues.

    Ejemplo de uso:
        ```python
        service = VenueManagementService()
        venue = service.create_venue(
            name="Madison Square Garden",
            city="New York",
            country="USA",
            capacity=20000
        )
        ```
    """

    @transaction.atomic
    def create_venue(
        self,
        name: str,
        city: str,
        country: str,
        **kwargs
    ) -> Venue:
        """
        Crea un nuevo venue.

        Args:
            name: Nombre del venue
            city: Ciudad
            country: País
            **kwargs: Campos adicionales

        Returns:
            Venue: Venue creado
        """
        venue = Venue.objects.create(
            name=name,
            city=city,
            country=country,
            **kwargs
        )

        logger.info(
            f"Venue created: {venue.name}",
            extra={
                'venue_id': venue.id,
                'city': city,
                'country': country
            }
        )

        # TODO: Intentar geocodificar automáticamente si hay dirección

        return venue

    @transaction.atomic
    def update_venue_coordinates(
        self,
        venue: Venue,
        latitude: Decimal,
        longitude: Decimal
    ) -> Venue:
        """
        Actualiza las coordenadas de un venue.

        Args:
            venue: Venue a actualizar
            latitude: Latitud
            longitude: Longitud

        Returns:
            Venue: Venue actualizado
        """
        venue.latitude = latitude
        venue.longitude = longitude
        venue.save(update_fields=['latitude', 'longitude'])

        logger.info(
            f"Venue coordinates updated: {venue.name}",
            extra={
                'venue_id': venue.id,
                'latitude': float(latitude),
                'longitude': float(longitude)
            }
        )

        return venue

    @transaction.atomic
    def verify_venue(self, venue: Venue) -> Venue:
        """
        Marca un venue como verificado.

        Indica que la información del venue ha sido verificada.

        Args:
            venue: Venue a verificar

        Returns:
            Venue: Venue verificado
        """
        venue.is_verified = True
        venue.save(update_fields=['is_verified'])

        logger.info(
            f"Venue verified: {venue.name}",
            extra={'venue_id': venue.id}
        )

        return venue

    def search_venues(
        self,
        query: str = None,
        city: str = None,
        country: str = None,
        venue_type: str = None,
        min_capacity: int = None,
        has_coordinates: bool = None
    ):
        """
        Busca venues con múltiples criterios.

        Args:
            query: Búsqueda en nombre
            city: Filtrar por ciudad
            country: Filtrar por país
            venue_type: Filtrar por tipo
            min_capacity: Capacidad mínima
            has_coordinates: Solo venues con coordenadas

        Returns:
            QuerySet: Venues que coinciden
        """
        venues = Venue.objects.all()

        if query:
            venues = venues.filter(
                Q(name__icontains=query) |
                Q(city__icontains=query) |
                Q(address__icontains=query)
            )

        if city:
            venues = venues.filter(city__iexact=city)

        if country:
            venues = venues.filter(country__iexact=country)

        if venue_type:
            venues = venues.filter(venue_type=venue_type)

        if min_capacity:
            venues = venues.filter(capacity__gte=min_capacity)

        if has_coordinates is not None:
            if has_coordinates:
                venues = venues.filter(
                    latitude__isnull=False,
                    longitude__isnull=False
                )
            else:
                venues = venues.filter(
                    Q(latitude__isnull=True) | Q(longitude__isnull=True)
                )

        return venues.order_by('name')

    def find_nearby_venues(
        self,
        latitude: Decimal,
        longitude: Decimal,
        radius_km: int = 50
    ):
        """
        Encuentra venues cercanos a unas coordenadas.

        Usa la fórmula de Haversine para calcular distancia.

        Args:
            latitude: Latitud de referencia
            longitude: Longitud de referencia
            radius_km: Radio de búsqueda en kilómetros

        Returns:
            list: Venues cercanos con distancia
        """
        # TODO: Implementar búsqueda geográfica con PostGIS o similar
        # Por ahora retornamos venues con coordenadas

        venues = Venue.objects.filter(
            latitude__isnull=False,
            longitude__isnull=False
        )

        # Filtro simplificado (no es preciso, solo para demostración)
        # En producción usar PostGIS o similar
        lat_range = Decimal(radius_km) / Decimal('111')  # Aprox. 111km por grado
        lng_range = Decimal(radius_km) / Decimal('111')

        nearby = venues.filter(
            latitude__gte=latitude - lat_range,
            latitude__lte=latitude + lat_range,
            longitude__gte=longitude - lng_range,
            longitude__lte=longitude + lng_range
        )

        return list(nearby)

    def get_venue_statistics(self, venue: Venue) -> dict:
        """
        Obtiene estadísticas de un venue.

        Args:
            venue: Venue a analizar

        Returns:
            dict: Estadísticas del venue
        """
        events = venue.events.all()

        stats = {
            'venue': {
                'uuid': str(venue.uuid),
                'name': venue.name,
                'city': venue.city,
                'country': venue.country,
                'capacity': venue.capacity,
                'is_verified': venue.is_verified,
            },
            'events': {
                'total': events.count(),
                'upcoming': events.filter(
                    status__in=['scheduled', 'confirmed']
                ).count(),
                'completed': events.filter(status='completed').count(),
                'cancelled': events.filter(status='cancelled').count(),
            },
            'attendance': {
                'total': sum(
                    e.actual_attendance for e in events
                    if e.actual_attendance
                ),
                'average': None,
                'sold_out_count': events.filter(is_sold_out=True).count(),
            }
        }

        # Calcular promedio de asistencia
        events_with_attendance = [
            e for e in events if e.actual_attendance
        ]
        if events_with_attendance:
            total_attendance = sum(e.actual_attendance for e in events_with_attendance)
            stats['attendance']['average'] = total_attendance / len(events_with_attendance)

        return stats

    def get_popular_venues(self, country: str = None, limit: int = 10):
        """
        Obtiene los venues más populares (con más eventos).

        Args:
            country: Filtrar por país (opcional)
            limit: Número máximo de resultados

        Returns:
            QuerySet: Venues ordenados por popularidad
        """
        venues = Venue.objects.annotate(
            event_count=Count('events')
        ).filter(event_count__gt=0)

        if country:
            venues = venues.filter(country__iexact=country)

        venues = venues.order_by('-event_count')[:limit]

        return venues

    def suggest_venue_completion(self, venue: Venue) -> dict:
        """
        Sugiere campos faltantes en un venue.

        Analiza qué información falta y sugiere completarla.

        Args:
            venue: Venue a analizar

        Returns:
            dict: Campos faltantes y sugerencias
        """
        suggestions = {
            'missing_fields': [],
            'recommendations': [],
            'completeness_score': 100
        }

        fields_to_check = {
            'address': 'Agregar dirección completa',
            'postal_code': 'Agregar código postal',
            'latitude': 'Agregar coordenadas (latitud)',
            'longitude': 'Agregar coordenadas (longitud)',
            'capacity': 'Especificar capacidad del venue',
            'website': 'Agregar sitio web',
            'phone': 'Agregar teléfono de contacto',
            'email': 'Agregar email de contacto',
        }

        missing_count = 0

        for field, suggestion in fields_to_check.items():
            value = getattr(venue, field)
            if not value:
                suggestions['missing_fields'].append(field)
                suggestions['recommendations'].append(suggestion)
                missing_count += 1

        # Calcular score de completitud
        total_fields = len(fields_to_check)
        suggestions['completeness_score'] = int(
            ((total_fields - missing_count) / total_fields) * 100
        )

        # Recomendaciones adicionales
        if not venue.is_verified:
            suggestions['recommendations'].append(
                'Verificar información del venue'
            )

        if venue.events.count() == 0:
            suggestions['recommendations'].append(
                'Este venue aún no tiene eventos programados'
            )

        return suggestions

    def merge_duplicate_venues(self, keep_venue: Venue, duplicate_venue: Venue) -> Venue:
        """
        Fusiona dos venues duplicados.

        Mueve todos los eventos del duplicado al venue principal
        y elimina el duplicado.

        Args:
            keep_venue: Venue que se mantendrá
            duplicate_venue: Venue que se eliminará

        Returns:
            Venue: Venue principal actualizado
        """
        with transaction.atomic():
            # Mover eventos
            duplicate_venue.events.all().update(venue=keep_venue)

            # Completar información faltante del venue principal
            if not keep_venue.address and duplicate_venue.address:
                keep_venue.address = duplicate_venue.address

            if not keep_venue.phone and duplicate_venue.phone:
                keep_venue.phone = duplicate_venue.phone

            if not keep_venue.email and duplicate_venue.email:
                keep_venue.email = duplicate_venue.email

            if not keep_venue.latitude and duplicate_venue.latitude:
                keep_venue.latitude = duplicate_venue.latitude
                keep_venue.longitude = duplicate_venue.longitude

            keep_venue.save()

            # Eliminar duplicado (soft delete)
            duplicate_venue.delete()

            logger.info(
                f"Venues merged: {duplicate_venue.name} -> {keep_venue.name}",
                extra={
                    'keep_venue_id': keep_venue.id,
                    'duplicate_venue_id': duplicate_venue.id
                }
            )

        return keep_venue
