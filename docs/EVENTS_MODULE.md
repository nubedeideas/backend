## Módulo de Eventos - Giras

**Última actualización:** Enero 2026

---

## 📋 Tabla de Contenidos

- [Introducción](#introducción)
- [Modelos](#modelos)
- [API Endpoints](#api-endpoints)
- [Servicios](#servicios)
- [Filtros](#filtros)
- [Ejemplos de Uso](#ejemplos-de-uso)

---

## 🎯 Introducción

El módulo de **Eventos** gestiona todos los eventos de las giras musicales, incluyendo:

- **Conciertos y shows**
- **Venues** (lugares de eventos)
- **Vuelos** asociados a eventos
- **Setlists** (listas de canciones)
- **Categorías** de eventos

### Características Principales

✅ Gestión completa del ciclo de vida de eventos
✅ Soporte para múltiples categorías de eventos
✅ Geolocalización de venues
✅ Gestión de vuelos y logística
✅ Setlists con canciones y tiempos
✅ Estadísticas y reportes
✅ Filtros avanzados

---

## 📊 Modelos

### EventCategory

Categorías de eventos (concierto, festival, meet & greet, etc.)

```python
EventCategory:
    - name: Nombre de la categoría
    - slug: Slug para URLs
    - description: Descripción
    - icon: Icono (e.g., 'music', 'mic')
    - color: Color hex para UI
    - is_active: Si está activa
```

**Ejemplo:**
```python
category = EventCategory.objects.create(
    name="Concierto",
    slug="concierto",
    icon="music",
    color="#3B82F6"
)
```

### Venue

Lugares donde se realizan los eventos (estadios, arenas, clubes)

```python
Venue:
    - name: Nombre del venue
    - venue_type: Tipo (stadium, arena, theater, club, etc.)
    - capacity: Capacidad máxima
    - address: Dirección completa
    - city: Ciudad
    - state: Estado/provincia
    - country: País
    - postal_code: Código postal
    - latitude/longitude: Coordenadas
    - website, phone, email: Contacto
    - is_verified: Si está verificado
```

**Métodos útiles:**
- `get_full_address()`: Retorna dirección completa formateada
- `get_coordinates()`: Retorna tupla (lat, lng)

**Ejemplo:**
```python
venue = Venue.objects.create(
    name="Madison Square Garden",
    venue_type="arena",
    capacity=20000,
    city="New York",
    country="USA",
    latitude=Decimal("40.7505"),
    longitude=Decimal("-73.9934")
)
```

### Event

Evento principal (concierto, show)

```python
Event:
    - tour: Tour al que pertenece (ForeignKey)
    - category: Categoría del evento (ForeignKey)
    - venue: Lugar del evento (ForeignKey)
    - title: Título del evento
    - description: Descripción detallada
    - date: Fecha y hora
    - doors_open_time: Hora de apertura
    - show_start_time: Hora de inicio
    - expected_end_time: Hora de fin
    - status: Estado (draft, scheduled, confirmed, cancelled, etc.)
    - ticket_price_min/max: Rango de precios
    - currency: Moneda
    - ticket_url: URL para comprar tickets
    - expected_attendance: Asistencia esperada
    - actual_attendance: Asistencia real
    - is_featured: Si está destacado
    - is_sold_out: Si está agotado
```

**Estados posibles:**
- `draft`: Borrador
- `scheduled`: Programado
- `confirmed`: Confirmado
- `cancelled`: Cancelado
- `postponed`: Pospuesto
- `in_progress`: En progreso
- `completed`: Completado

**Métodos útiles:**
- `is_past()`: Verifica si ya pasó
- `is_today()`: Verifica si es hoy
- `is_upcoming()`: Verifica si es futuro
- `days_until()`: Días hasta el evento
- `can_be_cancelled()`: Si puede cancelarse
- `can_be_completed()`: Si puede completarse
- `get_ticket_price_range()`: Rango de precios formateado

**Ejemplo:**
```python
event = Event.objects.create(
    tour=tour,
    category=category,
    venue=venue,
    title="Summer Concert NYC",
    date=datetime(2024, 7, 15, 20, 0),
    status="confirmed",
    ticket_price_min=Decimal("50.00"),
    ticket_price_max=Decimal("150.00"),
    currency="USD",
    expected_attendance=18000
)
```

### Flight

Vuelos asociados a eventos para logística

```python
Flight:
    - event: Evento asociado (opcional)
    - tour: Tour asociado
    - flight_number: Número de vuelo
    - airline: Aerolínea
    - departure_airport: Aeropuerto de salida
    - arrival_airport: Aeropuerto de llegada
    - departure_time: Hora de salida
    - arrival_time: Hora de llegada
    - booking_reference: Código de reserva
    - status: Estado del vuelo
    - gate, terminal, seat_numbers: Info de embarque
    - cost: Costo
```

**Estados posibles:**
- `scheduled`, `confirmed`, `checked_in`, `boarding`, `departed`, `in_flight`, `landed`, `delayed`, `cancelled`

**Métodos útiles:**
- `get_duration()`: Retorna duración del vuelo
- `is_departed()`: Si ya despegó
- `is_arrived()`: Si ya llegó

### Setlist

Lista de canciones para un evento

```python
Setlist:
    - event: Evento del setlist
    - name: Nombre del setlist (opcional)
    - type: Tipo (main, encore, soundcheck)
    - notes: Notas adicionales
    - is_confirmed: Si está confirmado
```

**Métodos útiles:**
- `get_total_songs()`: Total de canciones
- `get_total_duration()`: Duración total en minutos

### SetlistSong

Canción individual en un setlist

```python
SetlistSong:
    - setlist: Setlist al que pertenece
    - song_title: Título de la canción
    - artist: Artista (si es cover)
    - order: Orden en el setlist
    - duration_minutes: Duración
    - is_cover: Si es una versión
```

---

## 🌐 API Endpoints

### Eventos

```
GET    /api/events/                     - Listar eventos
POST   /api/events/                     - Crear evento
GET    /api/events/{uuid}/              - Detalle de evento
PUT    /api/events/{uuid}/              - Actualizar evento
PATCH  /api/events/{uuid}/              - Actualización parcial
DELETE /api/events/{uuid}/              - Eliminar evento (soft delete)

# Acciones custom
POST   /api/events/{uuid}/confirm/      - Confirmar evento
POST   /api/events/{uuid}/cancel/       - Cancelar evento
POST   /api/events/{uuid}/complete/     - Completar evento
GET    /api/events/{uuid}/stats/        - Estadísticas del evento

# Filtros especiales
GET    /api/events/upcoming/            - Eventos próximos
GET    /api/events/past/                - Eventos pasados
GET    /api/events/today/               - Eventos de hoy
GET    /api/events/stats/               - Estadísticas generales
```

### Categorías

```
GET    /api/events/categories/          - Listar categorías
POST   /api/events/categories/          - Crear categoría
GET    /api/events/categories/{uuid}/   - Detalle de categoría
PUT    /api/events/categories/{uuid}/   - Actualizar categoría
DELETE /api/events/categories/{uuid}/   - Eliminar categoría
```

### Venues

```
GET    /api/events/venues/              - Listar venues
POST   /api/events/venues/              - Crear venue
GET    /api/events/venues/{uuid}/       - Detalle de venue
PUT    /api/events/venues/{uuid}/       - Actualizar venue
DELETE /api/events/venues/{uuid}/       - Eliminar venue

# Acciones custom
GET    /api/events/venues/stats/        - Estadísticas de venues
GET    /api/events/venues/{uuid}/events/ - Eventos en un venue
```

### Vuelos

```
GET    /api/events/flights/             - Listar vuelos
POST   /api/events/flights/             - Crear vuelo
GET    /api/events/flights/{uuid}/      - Detalle de vuelo
PUT    /api/events/flights/{uuid}/      - Actualizar vuelo
DELETE /api/events/flights/{uuid}/      - Eliminar vuelo

# Acciones custom
GET    /api/events/flights/upcoming/    - Vuelos próximos
POST   /api/events/flights/{uuid}/check-in/ - Marcar check-in
```

### Setlists

```
GET    /api/events/setlists/            - Listar setlists
POST   /api/events/setlists/            - Crear setlist
GET    /api/events/setlists/{uuid}/     - Detalle de setlist
PUT    /api/events/setlists/{uuid}/     - Actualizar setlist
DELETE /api/events/setlists/{uuid}/     - Eliminar setlist

# Acciones custom
POST   /api/events/setlists/{uuid}/add-song/    - Añadir canción
DELETE /api/events/setlists/{uuid}/remove-song/{song_id}/ - Eliminar canción
POST   /api/events/setlists/{uuid}/reorder/     - Reordenar canciones
```

---

## 🔧 Servicios

### EventManagementService

Servicio para gestión de eventos.

**Métodos principales:**

```python
from apps.events.services import EventManagementService

service = EventManagementService()

# Crear evento
event = service.create_event(
    tour=tour,
    venue=venue,
    category=category,
    title="Summer Concert",
    date=datetime.now() + timedelta(days=30)
)

# Duplicar evento
duplicated = service.duplicate_event(event, new_date=new_date)

# Confirmar evento
service.confirm_event(event)

# Cancelar evento
service.cancel_event(event, reason="Mal clima")

# Completar evento
service.complete_event(event, actual_attendance=15000)

# Posponer evento
service.postpone_event(event, new_date=new_date, reason="Conflicto de agenda")

# Crear setlist
setlist = service.create_setlist_for_event(
    event=event,
    setlist_type="main",
    songs=[
        {'song_title': 'Song 1', 'duration_minutes': 4},
        {'song_title': 'Song 2', 'duration_minutes': 5}
    ]
)

# Obtener resumen
summary = service.get_event_summary(event)

# Eventos que necesitan atención
attention = service.get_events_needing_attention(tour)
```

### VenueManagementService

Servicio para gestión de venues.

**Métodos principales:**

```python
from apps.events.services import VenueManagementService

service = VenueManagementService()

# Crear venue
venue = service.create_venue(
    name="Madison Square Garden",
    city="New York",
    country="USA",
    capacity=20000
)

# Actualizar coordenadas
service.update_venue_coordinates(
    venue,
    latitude=Decimal("40.7505"),
    longitude=Decimal("-73.9934")
)

# Verificar venue
service.verify_venue(venue)

# Buscar venues
venues = service.search_venues(
    query="Madison",
    city="New York",
    min_capacity=10000
)

# Encontrar venues cercanos
nearby = service.find_nearby_venues(
    latitude=Decimal("40.7505"),
    longitude=Decimal("-73.9934"),
    radius_km=50
)

# Estadísticas de venue
stats = service.get_venue_statistics(venue)

# Venues populares
popular = service.get_popular_venues(country="USA", limit=10)

# Sugerencias de completitud
suggestions = service.suggest_venue_completion(venue)

# Fusionar venues duplicados
service.merge_duplicate_venues(keep_venue, duplicate_venue)
```

---

## 🔍 Filtros

### EventFilter

Filtros disponibles para eventos:

```
# Búsqueda de texto
?search=summer

# Filtros de fecha
?date_after=2024-01-01
?date_before=2024-12-31

# Filtros de estado
?status=confirmed
?status=scheduled,confirmed  # Múltiple

# Filtros geográficos
?city=New York
?country=USA
?venue={venue_uuid}

# Filtros de categoría
?category={category_uuid}
?category_slug=concierto

# Filtros de tour
?tour={tour_uuid}

# Filtros booleanos
?is_featured=true
?is_sold_out=true

# Filtros de capacidad
?min_capacity=10000
?max_capacity=20000

# Filtros especiales
?upcoming=true
?past=true
?has_setlist=true
?has_flights=true
```

### VenueFilter

```
?search=madison
?city=New York
?country=USA
?venue_type=stadium
?min_capacity=10000
?is_verified=true
?has_coordinates=true
?has_events=true
```

### FlightFilter

```
?search=AA1234
?status=confirmed
?departure_after=2024-01-01
?airline=American
?departure_airport=LAX
?tour={tour_uuid}
?upcoming=true
```

---

## 💡 Ejemplos de Uso

### Ejemplo 1: Crear Evento Completo

```python
from apps.events.models import Event, EventCategory, Venue
from apps.events.services import EventManagementService
from datetime import datetime, timedelta
from decimal import Decimal

# Obtener objetos necesarios
tour = Tour.objects.get(uuid="...")
category = EventCategory.objects.get(slug="concierto")
venue = Venue.objects.get(uuid="...")

# Crear evento
service = EventManagementService()
event = service.create_event(
    tour=tour,
    venue=venue,
    category=category,
    title="Summer Night Concert",
    date=datetime.now() + timedelta(days=45),
    doors_open_time="19:00",
    show_start_time="20:00",
    expected_end_time="23:00",
    status="scheduled",
    ticket_price_min=Decimal("50.00"),
    ticket_price_max=Decimal("200.00"),
    currency="USD",
    ticket_url="https://tickets.example.com/event123",
    expected_attendance=15000
)

# Crear setlist
setlist = service.create_setlist_for_event(
    event=event,
    setlist_type="main",
    songs=[
        {'song_title': 'Opening Song', 'order': 1, 'duration_minutes': 4},
        {'song_title': 'Hit Single', 'order': 2, 'duration_minutes': 3},
        {'song_title': 'Ballad', 'order': 3, 'duration_minutes': 5},
    ],
    is_confirmed=False
)
```

### Ejemplo 2: Confirmar Evento via API

```bash
# Confirmar evento
curl -X POST https://api.giras.app/events/{uuid}/confirm/ \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json"
```

### Ejemplo 3: Cancelar Evento

```bash
# Cancelar evento
curl -X POST https://api.giras.app/events/{uuid}/cancel/ \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{
    "reason": "Mal clima previsto"
  }'
```

### Ejemplo 4: Listar Eventos Próximos

```bash
# Listar próximos 10 eventos
curl https://api.giras.app/events/upcoming/?limit=10 \
  -H "Authorization: Bearer {token}"
```

### Ejemplo 5: Filtrar Eventos

```bash
# Eventos confirmados en USA después de enero 2024
curl "https://api.giras.app/events/?status=confirmed&country=USA&date_after=2024-01-01" \
  -H "Authorization: Bearer {token}"
```

### Ejemplo 6: Obtener Estadísticas

```bash
# Estadísticas generales de eventos
curl https://api.giras.app/events/stats/ \
  -H "Authorization: Bearer {token}"

# Estadísticas de un evento específico
curl https://api.giras.app/events/{uuid}/stats/ \
  -H "Authorization: Bearer {token}"
```

### Ejemplo 7: Gestión de Setlist

```bash
# Añadir canción al setlist
curl -X POST https://api.giras.app/events/setlists/{uuid}/add-song/ \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{
    "song_title": "Encore Song",
    "duration_minutes": 6
  }'

# Reordenar canciones
curl -X POST https://api.giras.app/events/setlists/{uuid}/reorder/ \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{
    "song_orders": [
      {"song_id": 1, "order": 1},
      {"song_id": 3, "order": 2},
      {"song_id": 2, "order": 3}
    ]
  }'
```

---

## 🧪 Tests

Ejecutar tests del módulo:

```bash
# Todos los tests del módulo
pytest apps/events/tests/

# Solo tests de modelos
pytest apps/events/tests/test_models.py

# Con cobertura
pytest apps/events/tests/ --cov=apps.events --cov-report=html
```

---

## 📝 Notas Importantes

1. **Soft Delete**: Todos los modelos usan soft delete (BaseModel)
2. **UUIDs**: Todos los endpoints usan UUIDs, nunca IDs secuenciales
3. **Permisos**: Los usuarios solo ven eventos de tours donde son miembros
4. **Geolocalización**: Venues soportan coordenadas para mapas
5. **Estados**: Los eventos tienen un ciclo de vida con estados bien definidos
6. **Validaciones**: Los servicios incluyen validaciones de negocio

---

**Proyecto:** Giras Backend
**Módulo:** Events
**Documentación:** `/docs/EVENTS_MODULE.md`
