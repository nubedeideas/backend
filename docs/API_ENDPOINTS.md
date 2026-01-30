# API Reference - Giras Backend

> Documentación completa de la API REST para integración con frontend.
>
> **Base URL:** `http://127.0.0.1:8000` (desarrollo)
> **Versión:** 1.0.0
> **Última actualización:** 15 de enero de 2026

---

## Tabla de Contenidos

1. [Autenticación](#-autenticación)
2. [Tours](#-tours)
3. [Eventos](#-eventos)
4. [Venues](#-venues)
5. [Actividades](#-actividades)
6. [Contactos](#-contactos)
7. [Notificaciones](#-notificaciones)
8. [Suscripciones](#-suscripciones)
9. [Wallet Passes](#-wallet-passes)
10. [Reportes](#-reportes)
11. [Mensajería](#-mensajería)
12. [Configuración](#️-configuración)
13. [Webhooks](#-webhooks)
14. [Referencia General](#-referencia-general)

---

## Autenticación

Giras utiliza JWT (JSON Web Tokens) para autenticación. Soporta múltiples métodos de login.

### Headers Requeridos

```http
Authorization: Bearer {access_token}
Content-Type: application/json
```

### Magic Link (Email)

#### Solicitar Magic Link

```http
POST /api/auth/magic-link/request/
Content-Type: application/json

{
  "email": "usuario@example.com"
}
```

**Response 200:**
```json
{
  "message": "Magic link enviado a usuario@example.com",
  "expires_in": 900
}
```

#### Verificar Magic Link

```http
POST /api/auth/magic-link/verify/
Content-Type: application/json

{
  "token": "abc123def456..."
}
```

**Response 200:**
```json
{
  "access": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "user": {
    "uuid": "123e4567-e89b-12d3-a456-426614174000",
    "email": "usuario@example.com",
    "first_name": "Juan",
    "last_name": "Pérez",
    "is_verified": true
  }
}
```

### Google OAuth

```http
POST /api/auth/google/
Content-Type: application/json

{
  "access_token": "ya29.a0AfH6SMB..."
}
```

**Response 200:** Igual que Magic Link verify.

### Telegram

```http
POST /api/auth/telegram/
Content-Type: application/json

{
  "id": 123456789,
  "first_name": "Juan",
  "username": "juanperez",
  "auth_date": 1609459200,
  "hash": "abc123..."
}
```

### Refresh Token

```http
POST /api/auth/token/refresh/
Content-Type: application/json

{
  "refresh": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
}
```

**Response 200:**
```json
{
  "access": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
}
```

### Usuario Actual

```http
GET /api/auth/me/
Authorization: Bearer {access_token}
```

**Response 200:**
```json
{
  "uuid": "123e4567-e89b-12d3-a456-426614174000",
  "email": "usuario@example.com",
  "first_name": "Juan",
  "last_name": "Pérez",
  "phone_number": "+34612345678",
  "avatar": "https://storage.example.com/avatars/user.jpg",
  "timezone": "Europe/Madrid",
  "language": "es",
  "is_verified": true,
  "created_at": "2026-01-01T10:00:00Z"
}
```

### Logout

```http
POST /api/auth/logout/
Authorization: Bearer {access_token}
```

---

## Tours

Gestión de giras musicales.

**Base path:** `/api/tours/`

### Listar Tours

```http
GET /api/tours/
Authorization: Bearer {access_token}
```

**Query Parameters:**

| Parámetro | Tipo | Descripción |
|-----------|------|-------------|
| `status` | string | `planning`, `active`, `completed`, `cancelled` |
| `search` | string | Búsqueda en nombre y descripción |
| `ordering` | string | `start_date`, `-start_date`, `name`, `-name` |
| `page` | integer | Página (default: 1) |
| `page_size` | integer | Items por página (default: 20, max: 100) |

**Response 200:**
```json
{
  "count": 15,
  "next": "http://api.example.com/api/tours/?page=2",
  "previous": null,
  "results": [
    {
      "uuid": "123e4567-e89b-12d3-a456-426614174000",
      "name": "World Tour 2026",
      "artist_name": "Artista",
      "start_date": "2026-03-01",
      "end_date": "2026-12-31",
      "status": "active",
      "events_count": 45,
      "members_count": 12
    }
  ]
}
```

### Crear Tour

```http
POST /api/tours/
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "name": "World Tour 2026",
  "description": "Gira mundial 2026",
  "artist_name": "Nombre del Artista",
  "genre": "Rock",
  "start_date": "2026-03-01",
  "end_date": "2026-12-31",
  "status": "planning",
  "budget": "1000000.00",
  "currency": "USD",
  "team_size": 25
}
```

**Response 201:**
```json
{
  "uuid": "123e4567-e89b-12d3-a456-426614174000",
  "name": "World Tour 2026",
  "description": "Gira mundial 2026",
  "artist_name": "Nombre del Artista",
  "genre": "Rock",
  "start_date": "2026-03-01",
  "end_date": "2026-12-31",
  "status": "planning",
  "budget": "1000000.00",
  "currency": "USD",
  "team_size": 25,
  "owner": {
    "uuid": "...",
    "email": "owner@example.com"
  },
  "created_at": "2026-01-15T10:00:00Z"
}
```

### Obtener Tour

```http
GET /api/tours/{uuid}/
Authorization: Bearer {access_token}
```

### Actualizar Tour

```http
PATCH /api/tours/{uuid}/
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "name": "Nuevo nombre",
  "status": "active"
}
```

### Eliminar Tour

```http
DELETE /api/tours/{uuid}/
Authorization: Bearer {access_token}
```

**Response 204:** No Content

### Acciones de Tour

#### Activar Tour

```http
POST /api/tours/{uuid}/activate/
Authorization: Bearer {access_token}
```

#### Completar Tour

```http
POST /api/tours/{uuid}/complete/
Authorization: Bearer {access_token}
```

#### Cancelar Tour

```http
POST /api/tours/{uuid}/cancel/
Authorization: Bearer {access_token}
```

#### Estadísticas del Tour

```http
GET /api/tours/{uuid}/stats/
Authorization: Bearer {access_token}
```

**Response 200:**
```json
{
  "total_events": 45,
  "completed_events": 12,
  "upcoming_events": 33,
  "cancelled_events": 0,
  "total_venues": 40,
  "total_contacts": 150,
  "total_activities": 230,
  "budget_spent": "350000.00",
  "budget_remaining": "650000.00"
}
```

#### Mis Tours (como miembro)

```http
GET /api/tours/my_tours/
Authorization: Bearer {access_token}
```

### Miembros del Tour

#### Listar Miembros

```http
GET /api/tours/members/
Authorization: Bearer {access_token}

Query params:
  - tour: {tour_uuid}
```

#### Invitar Miembro

```http
POST /api/tours/{uuid}/invite_member/
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "email": "miembro@example.com",
  "role": "manager",
  "position": "Tour Manager"
}
```

**Roles disponibles:**
- `owner` - Propietario (automático)
- `admin` - Administrador
- `manager` - Manager
- `member` - Miembro
- `viewer` - Solo lectura

#### Cambiar Rol de Miembro

```http
POST /api/tours/members/{uuid}/change_role/
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "role": "admin"
}
```

#### Desactivar Miembro

```http
POST /api/tours/members/{uuid}/deactivate/
Authorization: Bearer {access_token}
```

#### Reactivar Miembro

```http
POST /api/tours/members/{uuid}/reactivate/
Authorization: Bearer {access_token}
```

---

## Eventos

Gestión de eventos/conciertos dentro de tours.

**Base path:** `/api/events/`

### Listar Eventos

```http
GET /api/events/
Authorization: Bearer {access_token}
```

**Query Parameters:**

| Parámetro | Tipo | Descripción |
|-----------|------|-------------|
| `tour` | UUID | Filtrar por tour |
| `status` | string | `draft`, `scheduled`, `confirmed`, `in_progress`, `completed`, `cancelled`, `postponed` |
| `venue` | UUID | Filtrar por venue |
| `category` | UUID | Filtrar por categoría |
| `date_after` | datetime | Eventos después de esta fecha |
| `date_before` | datetime | Eventos antes de esta fecha |
| `upcoming` | boolean | Solo eventos futuros |
| `past` | boolean | Solo eventos pasados |
| `is_featured` | boolean | Solo destacados |
| `city` | string | Filtrar por ciudad |
| `country` | string | Filtrar por país |
| `search` | string | Búsqueda en título, descripción, venue |

**Response 200:**
```json
{
  "count": 45,
  "next": null,
  "previous": null,
  "results": [
    {
      "uuid": "123e4567-e89b-12d3-a456-426614174000",
      "title": "Concierto en Madrid",
      "date": "2026-06-15T21:00:00Z",
      "status": "confirmed",
      "venue": {
        "uuid": "...",
        "name": "WiZink Center",
        "city": "Madrid"
      },
      "category": {
        "uuid": "...",
        "name": "Concierto",
        "icon": "music"
      },
      "is_featured": true,
      "is_sold_out": false
    }
  ]
}
```

### Crear Evento

```http
POST /api/events/
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "tour": "{tour_uuid}",
  "category": "{category_uuid}",
  "venue": "{venue_uuid}",
  "title": "Concierto en Madrid",
  "description": "Show principal en Madrid",
  "date": "2026-06-15T21:00:00Z",
  "doors_open_time": "19:30:00",
  "show_start_time": "21:00:00",
  "expected_end_time": "23:30:00",
  "status": "scheduled",
  "ticket_price_min": "45.00",
  "ticket_price_max": "120.00",
  "currency": "EUR",
  "expected_attendance": 15000,
  "is_featured": true
}
```

### Acciones de Evento

#### Confirmar Evento

```http
POST /api/events/{uuid}/confirm/
Authorization: Bearer {access_token}
```

#### Cancelar Evento

```http
POST /api/events/{uuid}/cancel/
Authorization: Bearer {access_token}
```

#### Completar Evento

```http
POST /api/events/{uuid}/complete/
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "actual_attendance": 14500
}
```

#### Estadísticas del Evento

```http
GET /api/events/{uuid}/stats/
Authorization: Bearer {access_token}
```

#### Eventos Próximos

```http
GET /api/events/upcoming/
Authorization: Bearer {access_token}
```

#### Eventos Pasados

```http
GET /api/events/past/
Authorization: Bearer {access_token}
```

#### Eventos de Hoy

```http
GET /api/events/today/
Authorization: Bearer {access_token}
```

#### Estadísticas Generales

```http
GET /api/events/stats/
Authorization: Bearer {access_token}

Query params:
  - tour: {tour_uuid}
```

**Response 200:**
```json
{
  "total": 45,
  "by_status": {
    "draft": 5,
    "scheduled": 10,
    "confirmed": 25,
    "completed": 5
  },
  "upcoming": 30,
  "past": 15
}
```

### Categorías de Eventos

```http
GET /api/events/categories/
Authorization: Bearer {access_token}
```

**Response 200:**
```json
[
  {
    "uuid": "...",
    "name": "Concierto",
    "slug": "concierto",
    "icon": "music",
    "color": "#10B981",
    "description": "Eventos de música en vivo"
  }
]
```

---

## Venues

Gestión de locaciones/venues.

**Base path:** `/api/events/venues/`

### Listar Venues

```http
GET /api/events/venues/
Authorization: Bearer {access_token}
```

**Query Parameters:**

| Parámetro | Tipo | Descripción |
|-----------|------|-------------|
| `city` | string | Filtrar por ciudad |
| `country` | string | Filtrar por país |
| `venue_type` | string | `stadium`, `arena`, `theater`, `club`, `outdoor`, `other` |
| `min_capacity` | integer | Capacidad mínima |
| `max_capacity` | integer | Capacidad máxima |
| `is_verified` | boolean | Solo venues verificados |
| `has_coordinates` | boolean | Solo con geolocalización |
| `has_events` | boolean | Solo con eventos |
| `search` | string | Búsqueda en nombre, ciudad, dirección |

**Response 200:**
```json
{
  "count": 150,
  "results": [
    {
      "uuid": "...",
      "name": "WiZink Center",
      "venue_type": "arena",
      "capacity": 17000,
      "address": "Av. Felipe II, s/n",
      "city": "Madrid",
      "country": "Spain",
      "latitude": 40.4378,
      "longitude": -3.6795,
      "is_verified": true,
      "events_count": 12
    }
  ]
}
```

### Crear Venue

```http
POST /api/events/venues/
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "name": "WiZink Center",
  "venue_type": "arena",
  "capacity": 17000,
  "address": "Av. Felipe II, s/n",
  "city": "Madrid",
  "state": "Madrid",
  "country": "Spain",
  "postal_code": "28009",
  "latitude": 40.4378,
  "longitude": -3.6795,
  "timezone": "Europe/Madrid",
  "website": "https://wizinkcenter.es",
  "phone": "+34914440000",
  "email": "info@wizinkcenter.es"
}
```

### Estadísticas de Venues

```http
GET /api/events/venues/stats/
Authorization: Bearer {access_token}
```

### Eventos en Venue

```http
GET /api/events/venues/{uuid}/events/
Authorization: Bearer {access_token}
```

---

## Actividades

Sistema unificado de actividades (vuelos, soundchecks, reuniones, etc.).

**Base path:** `/api/events/activities/`

### Listar Actividades

```http
GET /api/events/activities/
Authorization: Bearer {access_token}
```

**Query Parameters:**

| Parámetro | Tipo | Descripción |
|-----------|------|-------------|
| `tour` | UUID | Filtrar por tour |
| `event` | UUID | Filtrar por evento |
| `activity_type` | UUID | Filtrar por tipo |
| `activity_type_code` | string | Código del tipo (`flight`, `soundcheck`, etc.) |
| `category` | string | `logistics`, `production`, `media`, `meetings`, `fan`, `personal`, `other` |
| `status` | string | `draft`, `scheduled`, `confirmed`, `in_progress`, `completed`, `cancelled`, `delayed` |
| `priority` | string | `low`, `normal`, `high`, `urgent` |
| `scheduled_after` | datetime | Actividades después de esta fecha |
| `scheduled_before` | datetime | Actividades antes de esta fecha |
| `upcoming` | boolean | Solo futuras |
| `past` | boolean | Solo pasadas |
| `all_day` | boolean | Solo de día completo |

**Response 200:**
```json
{
  "count": 230,
  "results": [
    {
      "uuid": "...",
      "title": "Vuelo Madrid - Barcelona",
      "activity_type": {
        "uuid": "...",
        "code": "flight",
        "name": "Vuelo",
        "icon": "plane",
        "color": "#3B82F6",
        "has_destination": true
      },
      "scheduled_at": "2026-06-15T08:00:00Z",
      "end_at": "2026-06-15T09:15:00Z",
      "timezone": "Europe/Madrid",
      "status": "confirmed",
      "priority": "high",
      "location_name": "MAD",
      "destination_name": "BCN",
      "destination_timezone": "Europe/Madrid",
      "metadata": {
        "flight_number": "IB1234",
        "airline": "Iberia",
        "terminal": "T4"
      }
    }
  ]
}
```

### Crear Actividad

```http
POST /api/events/activities/
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "tour": "{tour_uuid}",
  "event": "{event_uuid}",
  "activity_type": "{activity_type_uuid}",
  "title": "Soundcheck",
  "description": "Prueba de sonido antes del show",
  "scheduled_at": "2026-06-15T16:00:00Z",
  "end_at": "2026-06-15T18:00:00Z",
  "timezone": "Europe/Madrid",
  "status": "scheduled",
  "priority": "high",
  "venue": "{venue_uuid}",
  "location_name": "WiZink Center",
  "notes": "Equipo debe estar 30 min antes"
}
```

### Crear Actividad de Vuelo

```http
POST /api/events/activities/
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "tour": "{tour_uuid}",
  "activity_type": "{flight_activity_type_uuid}",
  "title": "Vuelo Madrid - Barcelona",
  "scheduled_at": "2026-06-15T08:00:00Z",
  "end_at": "2026-06-15T09:15:00Z",
  "timezone": "Europe/Madrid",
  "destination_timezone": "Europe/Madrid",
  "location_name": "MAD",
  "location_address": "Aeropuerto Adolfo Suárez Madrid-Barajas",
  "destination_name": "BCN",
  "destination_address": "Aeropuerto Josep Tarradellas Barcelona-El Prat",
  "status": "confirmed",
  "metadata": {
    "flight_number": "IB1234",
    "airline": "Iberia",
    "terminal": "T4",
    "gate": "K76",
    "booking_reference": "ABC123"
  }
}
```

### Acciones de Actividad

#### Completar Actividad

```http
POST /api/events/activities/{uuid}/complete/
Authorization: Bearer {access_token}
```

#### Cancelar Actividad

```http
POST /api/events/activities/{uuid}/cancel/
Authorization: Bearer {access_token}
```

#### Actualizar Estado

```http
POST /api/events/activities/{uuid}/update_status/
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "status": "in_progress"
}
```

#### Actividades Próximas

```http
GET /api/events/activities/upcoming/
Authorization: Bearer {access_token}

Query params:
  - tour: {tour_uuid}
  - days: 7 (default)
```

#### Actividades por Fecha

```http
GET /api/events/activities/by_date/
Authorization: Bearer {access_token}

Query params:
  - tour: {tour_uuid}
  - start_date: 2026-06-01
  - end_date: 2026-06-30
```

**Response 200:**
```json
{
  "2026-06-15": [
    {"uuid": "...", "title": "Vuelo...", "scheduled_at": "..."},
    {"uuid": "...", "title": "Soundcheck...", "scheduled_at": "..."}
  ],
  "2026-06-16": [
    {"uuid": "...", "title": "..."}
  ]
}
```

### Tipos de Actividad

```http
GET /api/events/activity-types/
Authorization: Bearer {access_token}
```

**Response 200:**
```json
[
  {
    "uuid": "...",
    "code": "flight",
    "name": "Vuelo",
    "category": "logistics",
    "icon": "plane",
    "color": "#3B82F6",
    "has_destination": true,
    "has_duration": true,
    "is_system": true,
    "default_duration_minutes": 120,
    "metadata_schema": {
      "flight_number": {"type": "string", "required": true},
      "airline": {"type": "string", "required": true}
    }
  }
]
```

#### Tipos por Categoría

```http
GET /api/events/activity-types/by_category/
Authorization: Bearer {access_token}
```

**Response 200:**
```json
{
  "logistics": [
    {"code": "flight", "name": "Vuelo", "icon": "plane"},
    {"code": "ground_transport", "name": "Transporte Terrestre", "icon": "car"}
  ],
  "production": [
    {"code": "soundcheck", "name": "Soundcheck", "icon": "volume"},
    {"code": "rehearsal", "name": "Ensayo", "icon": "music"}
  ]
}
```

---

## Contactos

Gestión de contactos del tour.

**Base path:** `/api/contacts/`

### Listar Contactos

```http
GET /api/contacts/
Authorization: Bearer {access_token}
```

**Query Parameters:**

| Parámetro | Tipo | Descripción |
|-----------|------|-------------|
| `search` | string | Búsqueda en nombre, email, empresa |
| `role` | UUID | Filtrar por rol |
| `group` | UUID | Filtrar por grupo |
| `is_favorite` | boolean | Solo favoritos |
| `is_emergency` | boolean | Solo emergencia |
| `tour` | UUID | Contactos asociados a tour |

**Response 200:**
```json
{
  "count": 150,
  "results": [
    {
      "uuid": "...",
      "first_name": "Carlos",
      "last_name": "García",
      "company": "Eventos Premium",
      "position": "Director",
      "primary_email": "carlos@eventospremium.com",
      "primary_phone": "+34612345678",
      "roles": [{"uuid": "...", "name": "Promotor"}],
      "is_favorite": true,
      "is_emergency": false
    }
  ]
}
```

### Crear Contacto

```http
POST /api/contacts/
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "first_name": "Carlos",
  "last_name": "García",
  "company": "Eventos Premium",
  "position": "Director",
  "roles": ["{role_uuid}"],
  "is_favorite": true,
  "notes": "Contacto principal para Madrid"
}
```

### Acciones de Contacto

#### Añadir a Tour

```http
POST /api/contacts/{uuid}/add_to_tour/
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "tour": "{tour_uuid}"
}
```

#### Añadir Email

```http
POST /api/contacts/{uuid}/add_email/
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "email": "carlos.personal@gmail.com",
  "label": "Personal",
  "is_primary": false
}
```

#### Añadir Teléfono

```http
POST /api/contacts/{uuid}/add_phone/
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "phone": "+34699887766",
  "phone_type": "mobile",
  "label": "Personal",
  "is_primary": false
}
```

#### Favoritos

```http
GET /api/contacts/favorites/
Authorization: Bearer {access_token}
```

#### Emergencia

```http
GET /api/contacts/emergency/
Authorization: Bearer {access_token}
```

#### Estadísticas

```http
GET /api/contacts/stats/
Authorization: Bearer {access_token}
```

### Roles de Contacto

```http
GET /api/contacts/roles/
POST /api/contacts/roles/
```

### Grupos de Contactos

```http
GET /api/contacts/groups/
POST /api/contacts/groups/
GET /api/contacts/groups/{uuid}/contacts/
```

---

## Notificaciones

Sistema de notificaciones multicanal.

**Base path:** `/api/notifications/`

### Listar Notificaciones

```http
GET /api/notifications/
Authorization: Bearer {access_token}
```

**Query Parameters:**

| Parámetro | Tipo | Descripción |
|-----------|------|-------------|
| `tour` | UUID | Filtrar por tour |
| `status` | string | `draft`, `scheduled`, `sent`, `failed`, `cancelled` |
| `channel` | string | `email`, `sms`, `push`, `in_app`, `whatsapp` |
| `notification_type` | string | `info`, `warning`, `alert`, `reminder` |
| `priority` | string | `low`, `normal`, `high`, `urgent` |

**Response 200:**
```json
{
  "count": 50,
  "results": [
    {
      "uuid": "...",
      "title": "Recordatorio: Soundcheck mañana",
      "message": "El soundcheck está programado para las 16:00",
      "notification_type": "reminder",
      "channel": "email",
      "priority": "normal",
      "status": "sent",
      "sent_at": "2026-06-14T10:00:00Z",
      "recipients_count": 12
    }
  ]
}
```

### Crear Notificación

```http
POST /api/notifications/
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "tour": "{tour_uuid}",
  "title": "Cambio de horario",
  "message": "El soundcheck se ha adelantado a las 15:00",
  "notification_type": "alert",
  "channel": "email",
  "priority": "high",
  "recipients": ["{user_uuid_1}", "{user_uuid_2}"],
  "scheduled_for": "2026-06-15T08:00:00Z"
}
```

### Acciones

#### Enviar Notificación

```http
POST /api/notifications/{uuid}/send/
Authorization: Bearer {access_token}
```

**Response 200:**
```json
{
  "uuid": "...",
  "status": "sent",
  "sent_at": "2026-06-15T10:00:00Z",
  "recipients_sent": 12,
  "recipients_failed": 0
}
```

**Response 403 (Límite alcanzado):**
```json
{
  "error": "Límite de notificaciones alcanzado",
  "detail": "Límite de 100 notificaciones alcanzado",
  "usage": {
    "used": 100,
    "limit": 100,
    "remaining": 0
  }
}
```

#### Cancelar Notificación

```http
POST /api/notifications/{uuid}/cancel/
Authorization: Bearer {access_token}
```

#### Bandeja de Entrada (Usuario)

```http
GET /api/notifications/inbox/
Authorization: Bearer {access_token}
```

#### Marcar como Leídas

```http
POST /api/notifications/mark_as_read/
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "notification_uuids": ["{uuid_1}", "{uuid_2}"]
}
```

#### Estadísticas

```http
GET /api/notifications/stats/
Authorization: Bearer {access_token}

Query params:
  - tour: {tour_uuid}
```

### Templates de Notificación

```http
GET /api/notifications/templates/
POST /api/notifications/templates/
POST /api/notifications/templates/{uuid}/preview/
```

### Reglas de Notificación

```http
GET /api/notifications/rules/
POST /api/notifications/rules/
POST /api/notifications/rules/{uuid}/toggle/
```

---

## Suscripciones

Gestión de planes y límites de notificaciones.

**Base path:** `/api/subscriptions/`

### Planes Disponibles

```http
GET /api/subscriptions/plans/
```

**Response 200:**
```json
[
  {
    "uuid": "...",
    "code": "free",
    "name": "Free",
    "description": "Plan gratuito con funcionalidades básicas",
    "monthly_notification_limit": 100,
    "price_monthly": "0.00",
    "price_yearly": "0.00",
    "currency": "USD",
    "features": {
      "max_tours": 1,
      "max_team_members": 5,
      "support": "community",
      "analytics": false
    },
    "is_default": true
  },
  {
    "uuid": "...",
    "code": "pro",
    "name": "Pro",
    "monthly_notification_limit": 10000,
    "price_monthly": "79.99",
    "price_yearly": "799.99"
  },
  {
    "uuid": "...",
    "code": "enterprise",
    "name": "Enterprise",
    "monthly_notification_limit": 0,
    "price_monthly": "199.99"
  }
]
```

> **Nota:** `monthly_notification_limit: 0` significa ilimitado.

### Mi Suscripción

```http
GET /api/subscriptions/me/
Authorization: Bearer {access_token}
```

**Response 200:**
```json
{
  "uuid": "...",
  "plan": {
    "uuid": "...",
    "code": "pro",
    "name": "Pro",
    "monthly_notification_limit": 10000
  },
  "status": "active",
  "billing_period": "monthly",
  "current_period_start": "2026-01-01T00:00:00Z",
  "current_period_end": "2026-02-01T00:00:00Z",
  "notifications_used": 2500,
  "notifications_remaining": 7500,
  "usage_percentage": 25.0
}
```

### Mi Uso de Notificaciones

```http
GET /api/subscriptions/me/usage/
Authorization: Bearer {access_token}
```

**Response 200:**
```json
{
  "plan_code": "pro",
  "plan_name": "Pro",
  "notifications_used": 2500,
  "monthly_limit": 10000,
  "remaining": 7500,
  "usage_percentage": 25.0,
  "period_start": "2026-01-01T00:00:00Z",
  "period_end": "2026-02-01T00:00:00Z",
  "is_unlimited": false,
  "is_active": true
}
```

### Verificar Límite

```http
GET /api/subscriptions/me/check-limit/?count=50
Authorization: Bearer {access_token}
```

**Response 200:**
```json
{
  "allowed": true,
  "reason": "OK",
  "remaining": 7500,
  "limit": 10000,
  "used": 2500
}
```

**Response 200 (Límite alcanzado):**
```json
{
  "allowed": false,
  "reason": "Límite de 10000 notificaciones alcanzado",
  "remaining": 0,
  "limit": 10000,
  "used": 10000
}
```

### Historial de Uso

```http
GET /api/subscriptions/me/history/
Authorization: Bearer {access_token}
```

### Historial de Pagos

```http
GET /api/subscriptions/me/payments/
Authorization: Bearer {access_token}
```

### Cambiar Plan

```http
POST /api/subscriptions/me/change-plan/
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "plan_code": "pro"
}
```

**Response 200 (Requiere pago):**
```json
{
  "status": "payment_required",
  "message": "Se requiere pago para activar este plan",
  "plan": {
    "code": "pro",
    "name": "Pro",
    "price_monthly": "79.99"
  },
  "current_plan": {
    "code": "free",
    "name": "Free"
  }
}
```

### Cancelar Suscripción

```http
POST /api/subscriptions/me/cancel/
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "reason": "Ya no necesito el servicio"
}
```

---

## Wallet Passes

Pases digitales para Apple Wallet y Google Wallet.

**Base path:** `/api/wallet-passes/`

### Listar Passes

```http
GET /api/wallet-passes/
Authorization: Bearer {access_token}

Query params:
  - event: {event_uuid}
  - status: active|redeemed|expired
  - pass_type: event_ticket|backstage|vip|crew
```

### Crear Pass

```http
POST /api/wallet-passes/
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "template": "{template_uuid}",
  "event": "{event_uuid}",
  "holder_name": "Juan Pérez",
  "holder_email": "juan@example.com",
  "pass_type": "event_ticket",
  "metadata": {
    "seat": "A-15",
    "section": "VIP",
    "gate": "Norte"
  }
}
```

### Descargar Pass

```http
GET /api/wallet-passes/{uuid}/download/
Authorization: Bearer {access_token}
```

**Response:** Archivo `.pkpass` (Apple) o JSON (Google)

### Canjear Pass

```http
POST /api/wallet-passes/{uuid}/redeem/
Authorization: Bearer {access_token}
```

---

## Reportes

Generación de reportes.

**Base path:** `/api/reports/`

### Listar Reportes

```http
GET /api/reports/
Authorization: Bearer {access_token}

Query params:
  - tour: {tour_uuid}
  - report_type: financial|events|attendance|activities
  - status: pending|processing|completed|failed
```

### Generar Reporte

```http
POST /api/reports/templates/{uuid}/generate/
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "tour": "{tour_uuid}",
  "date_from": "2026-01-01",
  "date_to": "2026-12-31",
  "format": "pdf"
}
```

### Descargar Reporte

```http
GET /api/reports/{uuid}/download/
Authorization: Bearer {access_token}
```

---

## Mensajería

Chat y comunicación en tiempo real.

**Base path:** `/api/messaging/`

### Conversaciones

```http
GET /api/messaging/conversations/
POST /api/messaging/conversations/

Query params:
  - conversation_type: direct|group|channel
  - tour: {tour_uuid}
```

### Mensajes

```http
GET /api/messaging/conversations/{uuid}/messages/
POST /api/messaging/messages/
```

### Reacciones

```http
POST /api/messaging/messages/{uuid}/react/
Content-Type: application/json

{
  "emoji": "👍"
}
```

### Typing Indicator

```http
POST /api/messaging/typing/start/
POST /api/messaging/typing/stop/
```

---

## Configuración

Preferencias y configuraciones.

**Base path:** `/api/settings/`

### Preferencias de Usuario

```http
GET /api/settings/preferences/me/
PATCH /api/settings/preferences/me/
Authorization: Bearer {access_token}

{
  "language": "es",
  "timezone": "Europe/Madrid",
  "theme": "dark",
  "date_format": "DD/MM/YYYY",
  "time_format": "24h"
}
```

### Preferencias de Notificaciones

```http
GET /api/settings/notification-preferences/me/
POST /api/settings/notification-preferences/bulk-update/

{
  "preferences": [
    {
      "notification_type": "event_reminder",
      "email_enabled": true,
      "push_enabled": true,
      "sms_enabled": false
    }
  ]
}
```

### Feature Flags

```http
GET /api/settings/features/my-features/
Authorization: Bearer {access_token}
```

**Response 200:**
```json
{
  "features": {
    "wallet_passes": true,
    "real_time_chat": true,
    "advanced_reports": false,
    "api_access": true
  }
}
```

### Configuraciones de App (Admin)

```http
GET /api/settings/app/
```

### Configuraciones de Tour

```http
GET /api/settings/tour/?tour={tour_uuid}
```

### Integraciones

```http
GET /api/settings/integrations/
```

---

## Webhooks

Endpoints para recibir webhooks externos.

### Webhook de Pago

```http
POST /api/subscriptions/webhooks/payment/
Content-Type: application/json
X-Webhook-Signature: {hmac_signature}

{
  "payment_id": "ext_123456",
  "user_email": "user@example.com",
  "amount": 79.99,
  "currency": "USD",
  "payment_date": "2026-01-15T10:30:00Z",
  "authorization_code": "AUTH123",
  "plan_code": "pro",
  "billing_period": "monthly",
  "subscription_id": "sub_external_123"
}
```

**Response 200:**
```json
{
  "status": "success",
  "message": "Pago procesado correctamente",
  "payment_id": "123e4567-e89b-12d3-a456-426614174000"
}
```

### Webhook de Reembolso

```http
POST /api/subscriptions/webhooks/refund/
Content-Type: application/json
X-Webhook-Signature: {hmac_signature}

{
  "payment_id": "ext_123456",
  "refund_amount": 79.99,
  "refund_date": "2026-01-20T10:30:00Z",
  "reason": "Customer request"
}
```

---

## API Admin

Endpoints administrativos (requiere `is_superuser=true`).

**Base path:** `/api/admin/`

### Suscripciones

```http
GET /api/admin/subscriptions/
GET /api/admin/subscriptions/{uuid}/
GET /api/admin/subscriptions/stats/
POST /api/admin/subscriptions/{uuid}/change-plan/
POST /api/admin/subscriptions/{uuid}/renew/
POST /api/admin/subscriptions/{uuid}/reset-usage/
POST /api/admin/subscriptions/{uuid}/activate/
POST /api/admin/subscriptions/{uuid}/expire/
```

### Pagos

```http
GET /api/admin/payments/
GET /api/admin/payments/{uuid}/
```

### Uso de Notificaciones

```http
GET /api/admin/notification-usage/
```

---

## Referencia General

### Paginación

Todas las listas usan paginación estándar:

```json
{
  "count": 150,
  "next": "http://api.example.com/api/resource/?page=2",
  "previous": null,
  "results": [...]
}
```

**Query Parameters:**
- `page`: Número de página (default: 1)
- `page_size`: Items por página (default: 20, max: 100)

### Ordenamiento

```http
GET /api/resource/?ordering=-created_at    # Descendente
GET /api/resource/?ordering=name            # Ascendente
GET /api/resource/?ordering=-status,name    # Múltiple
```

### Búsqueda

```http
GET /api/resource/?search=texto+de+busqueda
```

### Filtros Múltiples

```http
GET /api/contacts/?role={uuid}&is_favorite=true&search=carlos
```

### Formato de UUIDs

Todos los UUIDs tienen formato estándar:
```
123e4567-e89b-12d3-a456-426614174000
```

### Formato de Fechas

- **Date:** `2026-01-15`
- **DateTime:** `2026-01-15T10:30:00Z` (ISO 8601 con timezone UTC)
- **Time:** `21:00:00`

### Códigos de Estado HTTP

| Código | Descripción |
|--------|-------------|
| `200` | OK - Solicitud exitosa |
| `201` | Created - Recurso creado |
| `204` | No Content - Delete exitoso |
| `400` | Bad Request - Datos inválidos |
| `401` | Unauthorized - Token inválido/expirado |
| `403` | Forbidden - Sin permisos |
| `404` | Not Found - Recurso no encontrado |
| `429` | Too Many Requests - Rate limit excedido |
| `500` | Internal Server Error |

### Formato de Errores

```json
{
  "detail": "Mensaje de error general",
  "errors": {
    "field_name": ["Error específico del campo"],
    "another_field": ["Otro error"]
  }
}
```

### Soft Deletes

Todos los recursos usan soft delete. Al eliminar:
- `is_deleted` se marca como `true`
- `deleted_at` se establece con la fecha actual
- El recurso no aparece en listados normales

### Campos Automáticos

Todos los modelos incluyen:
- `uuid`: Identificador público único
- `created_at`: Fecha de creación
- `updated_at`: Fecha de última actualización
- `is_deleted`: Estado de eliminación lógica

### Rate Limiting

- **Autenticados:** 1000 requests/hora
- **No autenticados:** 100 requests/hora

---

## Resumen de Endpoints

| Módulo | Base Path | Descripción |
|--------|-----------|-------------|
| Auth | `/api/auth/` | Autenticación y usuarios |
| Tours | `/api/tours/` | Gestión de giras |
| Events | `/api/events/` | Eventos y conciertos |
| Venues | `/api/events/venues/` | Locaciones |
| Activities | `/api/events/activities/` | Actividades (vuelos, etc.) |
| Contacts | `/api/contacts/` | Contactos |
| Notifications | `/api/notifications/` | Notificaciones |
| Subscriptions | `/api/subscriptions/` | Planes y suscripciones |
| Wallet Passes | `/api/wallet-passes/` | Pases digitales |
| Reports | `/api/reports/` | Reportes |
| Messaging | `/api/messaging/` | Chat |
| Settings | `/api/settings/` | Configuración |
| Admin | `/api/admin/` | Administración |

---

**Última actualización:** 15 de enero de 2026
