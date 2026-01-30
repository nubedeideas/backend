# API de Integraciones - Documentación Frontend

## Resumen

El módulo de integraciones permite sincronizar datos desde Google Calendar y Google People (Contacts) hacia Giras.

**Base URL:** `/api/integrations/`

**Autenticación:** Bearer Token (JWT)

```
Authorization: Bearer <access_token>
```

---

## Índice

1. [Calendar Subscriptions](#1-calendar-subscriptions)
2. [Imported Events](#2-imported-events)
3. [Contact Subscriptions](#3-contact-subscriptions)
4. [Webhooks](#4-webhooks)
5. [Flujos de Uso](#5-flujos-de-uso)
6. [Códigos de Error](#6-códigos-de-error)

---

## 1. Calendar Subscriptions

Gestiona las suscripciones a calendarios de Google Calendar.

### 1.1 Listar Calendarios Suscritos

```http
GET /api/integrations/calendars/
```

**Query Parameters:**

| Parámetro | Tipo | Descripción |
|-----------|------|-------------|
| `is_active` | boolean | Filtrar por estado activo |
| `sync_enabled` | boolean | Filtrar por sync habilitada |
| `ordering` | string | Ordenar por: `created_at`, `last_synced_at`, `-created_at`, `-last_synced_at` |
| `page` | int | Número de página |

**Response 200:**

```json
{
  "count": 2,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 1,
      "calendar_id": "primary",
      "calendar_name": "Mi Calendario Principal",
      "is_active": true,
      "sync_enabled": true,
      "last_synced_at": "2024-01-15T10:30:00Z",
      "sync_token": "...",
      "webhook_expiration": "2024-01-22T10:30:00Z",
      "webhook_status": "active",
      "has_valid_webhook": true,
      "error_count": 0,
      "last_error": "",
      "created_at": "2024-01-01T00:00:00Z",
      "updated_at": "2024-01-15T10:30:00Z"
    }
  ]
}
```

### 1.2 Crear Suscripción de Calendario

```http
POST /api/integrations/calendars/
```

**Request Body:**

```json
{
  "calendar_id": "primary",
  "calendar_name": "Mi Calendario Principal"
}
```

| Campo | Tipo | Requerido | Descripción |
|-------|------|-----------|-------------|
| `calendar_id` | string | Sí | ID del calendario en Google (`primary` o email) |
| `calendar_name` | string | No | Nombre descriptivo del calendario |

**Response 201:**

```json
{
  "id": 1,
  "calendar_id": "primary",
  "calendar_name": "Mi Calendario Principal",
  "is_active": true,
  "sync_enabled": true,
  "created_at": "2024-01-15T10:30:00Z"
}
```

### 1.3 Obtener Detalle de Calendario

```http
GET /api/integrations/calendars/{id}/
```

**Response 200:**

```json
{
  "id": 1,
  "calendar_id": "primary",
  "calendar_name": "Mi Calendario Principal",
  "is_active": true,
  "sync_enabled": true,
  "last_synced_at": "2024-01-15T10:30:00Z",
  "sync_token": "...",
  "webhook_expiration": "2024-01-22T10:30:00Z",
  "webhook_status": "active",
  "has_valid_webhook": true,
  "error_count": 0,
  "last_error": "",
  "created_at": "2024-01-01T00:00:00Z",
  "updated_at": "2024-01-15T10:30:00Z"
}
```

### 1.4 Actualizar Suscripción

```http
PATCH /api/integrations/calendars/{id}/
```

**Request Body:**

```json
{
  "calendar_name": "Nuevo Nombre",
  "sync_enabled": false
}
```

### 1.5 Eliminar Suscripción

```http
DELETE /api/integrations/calendars/{id}/
```

**Response 204:** No Content

> **Nota:** Usa soft delete. El registro se marca como `is_deleted=true`.

### 1.6 Sincronizar Calendario (Async)

Ejecuta sincronización en segundo plano.

```http
POST /api/integrations/calendars/{id}/sync/
```

**Response 200:**

```json
{
  "message": "Sincronización iniciada",
  "subscription_id": 1
}
```

### 1.7 Sincronizar Calendario (Sync)

Ejecuta sincronización y espera resultado.

```http
POST /api/integrations/calendars/{id}/sync_now/
```

**Response 200:**

```json
{
  "created": 5,
  "updated": 2,
  "deleted": 0,
  "routed": 4,
  "ambiguous": 1,
  "no_match": 2,
  "errors": []
}
```

### 1.8 Estado del Webhook

```http
GET /api/integrations/calendars/{id}/webhook_status/
```

**Response 200:**

```json
{
  "is_active": true,
  "channel_id": "abc123",
  "resource_id": "xyz789",
  "expiration": "2024-01-22T10:30:00Z",
  "expires_in_hours": 168.5
}
```

### 1.9 Registrar Webhook

```http
POST /api/integrations/calendars/{id}/register_webhook/
```

**Response 200:**

```json
{
  "message": "Registro de webhook iniciado",
  "subscription_id": 1
}
```

### 1.10 Detener Webhook

```http
POST /api/integrations/calendars/{id}/stop_webhook/
```

**Response 200:**

```json
{
  "message": "Webhook detenido"
}
```

### 1.11 Información del Calendario (Google)

```http
GET /api/integrations/calendars/{id}/calendar_info/
```

**Response 200:**

```json
{
  "id": "primary",
  "summary": "Mi Calendario",
  "description": "Calendario principal",
  "timeZone": "America/Mexico_City"
}
```

---

## 2. Imported Events

Gestiona los eventos importados desde Google Calendar.

### 2.1 Listar Eventos Importados

```http
GET /api/integrations/events/
```

**Query Parameters:**

| Parámetro | Tipo | Descripción |
|-----------|------|-------------|
| `subscription` | int | Filtrar por ID de suscripción |
| `import_status` | string | `pending`, `assigned`, `ambiguous`, `no_match`, `imported`, `ignored` |
| `tour` | int | Filtrar por ID de tour |
| `all_day` | boolean | Filtrar eventos de todo el día |
| `search` | string | Buscar en summary, description, location |
| `ordering` | string | `start_datetime`, `created_at`, `summary` (prefijo `-` para descendente) |
| `page` | int | Número de página |

**Response 200:**

```json
{
  "count": 15,
  "next": "/api/integrations/events/?page=2",
  "previous": null,
  "results": [
    {
      "id": 1,
      "summary": "Concierto en Madrid",
      "start_datetime": "2024-02-15T20:00:00Z",
      "end_datetime": "2024-02-15T23:00:00Z",
      "all_day": false,
      "location": "WiZink Center, Madrid",
      "import_status": "pending",
      "tour": null,
      "tour_name": null,
      "subscription_calendar": "Mi Calendario Principal",
      "giras_processed": false,
      "google_html_link": "https://calendar.google.com/event?eid=...",
      "created_at": "2024-01-15T10:30:00Z"
    }
  ]
}
```

### 2.2 Listar Eventos Pendientes

Eventos que requieren acción del usuario.

```http
GET /api/integrations/events/pending/
```

**Response 200:** Array de eventos con `import_status` en: `pending`, `ambiguous`, `no_match`

### 2.3 Listar Eventos Asignados

Eventos asignados a un tour pero no importados aún.

```http
GET /api/integrations/events/assigned/
```

**Response 200:** Array de eventos con `import_status = assigned`

### 2.4 Estadísticas de Importación

```http
GET /api/integrations/events/stats/
```

**Response 200:**

```json
{
  "pending": 5,
  "assigned": 3,
  "ambiguous": 2,
  "no_match": 1,
  "imported": 25,
  "ignored": 10
}
```

### 2.5 Obtener Detalle de Evento

```http
GET /api/integrations/events/{id}/
```

**Response 200:**

```json
{
  "id": 1,
  "subscription": 1,
  "subscription_calendar": "Mi Calendario Principal",
  "google_event_id": "abc123xyz",
  "google_calendar_id": "primary",
  "summary": "Concierto en Madrid",
  "description": "Show de la gira 2024",
  "location": "WiZink Center, Madrid",
  "start_datetime": "2024-02-15T20:00:00Z",
  "end_datetime": "2024-02-15T23:00:00Z",
  "all_day": false,
  "timezone": "Europe/Madrid",
  "is_recurring": false,
  "recurring_event_id": "",
  "recurrence_rule": "",
  "import_status": "assigned",
  "imported_as_type": null,
  "imported_as": null,
  "tour": 5,
  "tour_name": "Gira España 2024",
  "giras_processed": false,
  "google_html_link": "https://calendar.google.com/event?eid=...",
  "google_created_at": "2024-01-10T15:00:00Z",
  "google_updated_at": "2024-01-14T09:00:00Z",
  "created_at": "2024-01-15T10:30:00Z",
  "updated_at": "2024-01-15T10:30:00Z"
}
```

### 2.6 Asignar Tour a Evento

```http
POST /api/integrations/events/{id}/assign_tour/
```

**Request Body:**

```json
{
  "tour_id": 5
}
```

**Response 200:**

```json
{
  "message": "Tour asignado correctamente",
  "tour_id": 5,
  "tour_name": "Gira España 2024"
}
```

### 2.7 Importar como Event

Convierte el evento importado en un `Event` del sistema.

```http
POST /api/integrations/events/{id}/import_as_event/
```

**Request Body:**

```json
{
  "category_id": 1,
  "venue_id": 10,
  "status": "scheduled"
}
```

| Campo | Tipo | Requerido | Descripción |
|-------|------|-----------|-------------|
| `category_id` | int | No | ID de EventCategory (usa default si no se provee) |
| `venue_id` | int | No | ID de Venue existente |
| `status` | string | No | `scheduled`, `confirmed`, `cancelled` (default: `scheduled`) |

**Response 200:**

```json
{
  "message": "Evento creado correctamente",
  "event_id": 42,
  "event_title": "Concierto en Madrid"
}
```

**Error 400:**

```json
{
  "error": "El evento debe estar asignado a un tour antes de importar"
}
```

### 2.8 Importar como Activity

Convierte el evento importado en una `Activity` del sistema.

```http
POST /api/integrations/events/{id}/import_as_activity/
```

**Request Body:**

```json
{
  "activity_type_id": 3,
  "venue_id": null,
  "status": "scheduled",
  "priority": "normal"
}
```

| Campo | Tipo | Requerido | Descripción |
|-------|------|-----------|-------------|
| `activity_type_id` | int | Sí | ID de ActivityType |
| `venue_id` | int | No | ID de Venue existente |
| `status` | string | No | `scheduled`, `in_progress`, `completed`, `cancelled` |
| `priority` | string | No | `low`, `normal`, `high`, `urgent` |

**Response 200:**

```json
{
  "message": "Actividad creada correctamente",
  "activity_id": 15,
  "activity_title": "Soundcheck Madrid"
}
```

### 2.9 Ignorar Evento

Marca el evento como ignorado (no se importará).

```http
POST /api/integrations/events/{id}/ignore/
```

**Response 200:**

```json
{
  "message": "Evento marcado como ignorado"
}
```

---

## 3. Contact Subscriptions

Gestiona la sincronización de contactos de Google People.

> **Nota:** Cada usuario puede tener máximo una suscripción de contactos.

### 3.1 Listar Suscripción de Contactos

```http
GET /api/integrations/contacts/
```

**Response 200:**

```json
{
  "count": 1,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 1,
      "is_active": true,
      "sync_enabled": true,
      "last_synced_at": "2024-01-15T10:30:00Z",
      "error_count": 0,
      "last_error": "",
      "created_at": "2024-01-01T00:00:00Z",
      "updated_at": "2024-01-15T10:30:00Z"
    }
  ]
}
```

### 3.2 Crear Suscripción de Contactos

```http
POST /api/integrations/contacts/
```

**Request Body:**

```json
{
  "sync_enabled": true
}
```

**Response 201:**

```json
{
  "id": 1,
  "is_active": true,
  "sync_enabled": true,
  "last_synced_at": null,
  "error_count": 0,
  "last_error": "",
  "created_at": "2024-01-15T10:30:00Z",
  "updated_at": "2024-01-15T10:30:00Z"
}
```

**Error 400 (ya existe):**

```json
{
  "success": false,
  "error": {
    "message": "Ya existe una suscripción de contactos para este usuario",
    "status_code": 400
  }
}
```

### 3.3 Obtener Detalle

```http
GET /api/integrations/contacts/{id}/
```

### 3.4 Actualizar Suscripción

```http
PATCH /api/integrations/contacts/{id}/
```

**Request Body:**

```json
{
  "sync_enabled": false
}
```

### 3.5 Eliminar Suscripción

```http
DELETE /api/integrations/contacts/{id}/
```

### 3.6 Sincronizar Contactos (Async)

```http
POST /api/integrations/contacts/{id}/sync/
```

**Response 200:**

```json
{
  "message": "Sincronización de contactos iniciada",
  "subscription_id": 1
}
```

### 3.7 Sincronizar Contactos (Sync)

```http
POST /api/integrations/contacts/{id}/sync_now/
```

**Response 200:**

```json
{
  "created": 50,
  "updated": 10,
  "deleted": 2,
  "skipped": 0,
  "errors": []
}
```

### 3.8 Estadísticas de Contactos

```http
GET /api/integrations/contacts/{id}/stats/
```

**Response 200:**

```json
{
  "total_google_contacts": 150,
  "last_synced_at": "2024-01-15T10:30:00Z",
  "sync_enabled": true,
  "has_errors": false,
  "error_count": 0
}
```

---

## 4. Webhooks

Endpoint interno para recibir notificaciones de Google.

```http
POST /api/integrations/webhooks/google-calendar/
```

> **Nota:** Este endpoint es llamado automáticamente por Google. No debe ser invocado desde el frontend.

---

## 5. Flujos de Uso

### 5.1 Configurar Sincronización de Calendario

```
1. POST /api/integrations/calendars/
   → Crear suscripción con calendar_id

2. POST /api/integrations/calendars/{id}/register_webhook/
   → Registrar webhook para notificaciones push

3. POST /api/integrations/calendars/{id}/sync/
   → Ejecutar primera sincronización
```

### 5.2 Procesar Eventos Importados

```
1. GET /api/integrations/events/pending/
   → Obtener eventos pendientes de procesar

2. Para cada evento:
   a. Si el tour es claro:
      POST /api/integrations/events/{id}/assign_tour/

   b. Si el evento debe ignorarse:
      POST /api/integrations/events/{id}/ignore/

3. GET /api/integrations/events/assigned/
   → Obtener eventos asignados listos para importar

4. Para cada evento asignado:
   a. Si es un show/concierto:
      POST /api/integrations/events/{id}/import_as_event/

   b. Si es una actividad (soundcheck, entrevista, etc.):
      POST /api/integrations/events/{id}/import_as_activity/
```

### 5.3 Vista de Preview de Eventos

```
┌─────────────────────────────────────────────────────────────────┐
│  Eventos de Google Calendar                          [Sync ↻]  │
├─────────────────────────────────────────────────────────────────┤
│  📊 Pendientes: 5  |  Asignados: 3  |  Importados: 25          │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │ 📅 Concierto en Madrid                                  │   │
│  │ 15 Feb 2024, 20:00 - 23:00                              │   │
│  │ 📍 WiZink Center, Madrid                                │   │
│  │ ⚠️ Estado: Pendiente                                    │   │
│  │                                                         │   │
│  │ [Asignar a Tour ▼]  [Importar como ▼]  [Ignorar]       │   │
│  └─────────────────────────────────────────────────────────┘   │
│                                                                 │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │ 📅 Soundcheck Barcelona                                 │   │
│  │ 16 Feb 2024, 14:00 - 16:00                              │   │
│  │ 📍 Palau Sant Jordi                                     │   │
│  │ ✓ Asignado a: Gira España 2024                          │   │
│  │                                                         │   │
│  │ [Importar como Event]  [Importar como Activity]         │   │
│  └─────────────────────────────────────────────────────────┘   │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## 6. Códigos de Error

### Formato de Error Estándar

```json
{
  "success": false,
  "error": {
    "message": "Descripción del error",
    "status_code": 400,
    "details": { ... }
  }
}
```

### Códigos Comunes

| Código | Descripción |
|--------|-------------|
| 400 | Bad Request - Datos inválidos |
| 401 | Unauthorized - Token inválido o expirado |
| 403 | Forbidden - Sin permisos |
| 404 | Not Found - Recurso no encontrado |
| 500 | Internal Server Error |

### Errores Específicos de Integrations

| Error | Causa |
|-------|-------|
| "El evento debe estar asignado a un tour antes de importar" | Intentar importar sin asignar tour |
| "El evento no tiene tour asignado" | Tour es null |
| "No hay categorías de evento disponibles" | Sin EventCategory activas |
| "Sincronización deshabilitada para este calendario" | `sync_enabled = false` |
| "Ya existe una suscripción de contactos para este usuario" | Duplicado de ContactSubscription |
| "No tienes acceso a este tour" | Usuario sin permisos al tour |

---

## Estados de Import Status

| Estado | Descripción | Acción Requerida |
|--------|-------------|------------------|
| `pending` | Recién importado, sin procesar | Asignar tour o ignorar |
| `assigned` | Tour asignado | Importar como Event/Activity |
| `ambiguous` | Múltiples tours coinciden por fecha | Asignar tour manualmente |
| `no_match` | No coincide con ningún tour | Asignar tour manualmente o ignorar |
| `imported` | Ya convertido en Event/Activity | Ninguna |
| `ignored` | Marcado como ignorado | Ninguna |

---

## TypeScript Types

```typescript
// Calendar Subscription
interface CalendarSubscription {
  id: number;
  calendar_id: string;
  calendar_name: string;
  is_active: boolean;
  sync_enabled: boolean;
  last_synced_at: string | null;
  sync_token: string;
  webhook_expiration: string | null;
  webhook_status: 'not_registered' | 'active' | 'expired';
  has_valid_webhook: boolean;
  error_count: number;
  last_error: string;
  created_at: string;
  updated_at: string;
}

// Imported Event
interface ImportedEvent {
  id: number;
  summary: string;
  description: string;
  location: string;
  start_datetime: string;
  end_datetime: string | null;
  all_day: boolean;
  timezone: string;
  import_status: ImportStatus;
  tour: number | null;
  tour_name: string | null;
  subscription_calendar: string;
  giras_processed: boolean;
  google_html_link: string;
  is_recurring: boolean;
  imported_as_type: 'event' | 'activity' | null;
  imported_as: ImportedAs | null;
  created_at: string;
  updated_at: string;
}

type ImportStatus =
  | 'pending'
  | 'assigned'
  | 'ambiguous'
  | 'no_match'
  | 'imported'
  | 'ignored';

interface ImportedAs {
  type: 'event' | 'activity';
  id: number;
  title: string;
}

// Contact Subscription
interface ContactSubscription {
  id: number;
  is_active: boolean;
  sync_enabled: boolean;
  last_synced_at: string | null;
  error_count: number;
  last_error: string;
  created_at: string;
  updated_at: string;
}

// Stats
interface ImportStats {
  pending: number;
  assigned: number;
  ambiguous: number;
  no_match: number;
  imported: number;
  ignored: number;
}

interface SyncStats {
  created: number;
  updated: number;
  deleted: number;
  routed?: number;
  ambiguous?: number;
  no_match?: number;
  skipped?: number;
  errors: string[];
}

interface ContactStats {
  total_google_contacts: number;
  last_synced_at: string | null;
  sync_enabled: boolean;
  has_errors: boolean;
  error_count: number;
}
```
