# Patrones de URLs para Giras

**Última actualización:** Enero 2025

---

## 📋 Convención de URLs

Giras utiliza un patrón de URLs **simple y directo sin versionado** en la ruta.

### ✅ Patrón Correcto

```
/api/{module}/{resource}/
```

### ❌ NO Usar

```
/api/v1/{module}/          ← NO usar versionado en URL
/api/{module}/v1/          ← NO usar versionado en URL
```

---

## 🎯 Ejemplos por Módulo

### **Tours Module**

```
GET    /api/tours/                        - Listar tours
POST   /api/tours/                        - Crear tour
GET    /api/tours/{uuid}/                 - Detalle de tour
PUT    /api/tours/{uuid}/                 - Actualizar tour
PATCH  /api/tours/{uuid}/                 - Actualización parcial
DELETE /api/tours/{uuid}/                 - Eliminar tour

# Acciones custom
POST   /api/tours/{uuid}/activate/        - Activar tour
POST   /api/tours/{uuid}/complete/        - Completar tour
GET    /api/tours/{uuid}/stats/           - Estadísticas

# Sub-recursos
GET    /api/tours/members/                - Listar miembros
POST   /api/tours/members/                - Añadir miembro
GET    /api/tours/members/{uuid}/         - Detalle de miembro
PATCH  /api/tours/members/{uuid}/         - Actualizar miembro
```

### **Events Module**

```
# Eventos
GET    /api/events/                       - Listar eventos
POST   /api/events/                       - Crear evento
GET    /api/events/{uuid}/                - Detalle de evento
PUT    /api/events/{uuid}/                - Actualizar evento
PATCH  /api/events/{uuid}/                - Actualización parcial
DELETE /api/events/{uuid}/                - Eliminar evento

# Acciones de eventos
POST   /api/events/{uuid}/confirm/        - Confirmar evento
POST   /api/events/{uuid}/cancel/         - Cancelar evento
POST   /api/events/{uuid}/complete/       - Completar evento
GET    /api/events/{uuid}/stats/          - Estadísticas del evento
GET    /api/events/upcoming/              - Eventos próximos
GET    /api/events/past/                  - Eventos pasados
GET    /api/events/today/                 - Eventos de hoy
GET    /api/events/stats/                 - Estadísticas generales

# Categorías de eventos
GET    /api/events/categories/            - Listar categorías
POST   /api/events/categories/            - Crear categoría
GET    /api/events/categories/{uuid}/     - Detalle de categoría
PUT    /api/events/categories/{uuid}/     - Actualizar categoría
DELETE /api/events/categories/{uuid}/     - Eliminar categoría

# Venues
GET    /api/events/venues/                - Listar venues
POST   /api/events/venues/                - Crear venue
GET    /api/events/venues/{uuid}/         - Detalle de venue
PUT    /api/events/venues/{uuid}/         - Actualizar venue
DELETE /api/events/venues/{uuid}/         - Eliminar venue
GET    /api/events/venues/stats/          - Estadísticas de venues
GET    /api/events/venues/{uuid}/events/  - Eventos en un venue

# Vuelos
GET    /api/events/flights/               - Listar vuelos
POST   /api/events/flights/               - Crear vuelo
GET    /api/events/flights/{uuid}/        - Detalle de vuelo
PUT    /api/events/flights/{uuid}/        - Actualizar vuelo
DELETE /api/events/flights/{uuid}/        - Eliminar vuelo
GET    /api/events/flights/upcoming/      - Vuelos próximos
POST   /api/events/flights/{uuid}/check-in/ - Check-in de vuelo

# Setlists
GET    /api/events/setlists/              - Listar setlists
POST   /api/events/setlists/              - Crear setlist
GET    /api/events/setlists/{uuid}/       - Detalle de setlist
PUT    /api/events/setlists/{uuid}/       - Actualizar setlist
DELETE /api/events/setlists/{uuid}/       - Eliminar setlist
POST   /api/events/setlists/{uuid}/add-song/ - Añadir canción
DELETE /api/events/setlists/{uuid}/remove-song/{song_id}/ - Eliminar canción
POST   /api/events/setlists/{uuid}/reorder/ - Reordenar canciones
```

### **Contacts Module**

```
# Contactos
GET    /api/contacts/                     - Listar contactos
POST   /api/contacts/                     - Crear contacto
GET    /api/contacts/{uuid}/              - Detalle de contacto
PUT    /api/contacts/{uuid}/              - Actualizar contacto
PATCH  /api/contacts/{uuid}/              - Actualización parcial
DELETE /api/contacts/{uuid}/              - Eliminar contacto

# Acciones de contactos
POST   /api/contacts/{uuid}/add-to-tour/  - Añadir contacto a tour
POST   /api/contacts/{uuid}/add-email/    - Añadir email
POST   /api/contacts/{uuid}/add-phone/    - Añadir teléfono
GET    /api/contacts/favorites/           - Contactos favoritos
GET    /api/contacts/emergency/           - Contactos de emergencia
GET    /api/contacts/stats/               - Estadísticas

# Roles de contactos
GET    /api/contacts/roles/               - Listar roles
POST   /api/contacts/roles/               - Crear rol
GET    /api/contacts/roles/{uuid}/        - Detalle de rol
PUT    /api/contacts/roles/{uuid}/        - Actualizar rol
DELETE /api/contacts/roles/{uuid}/        - Eliminar rol

# Grupos de contactos
GET    /api/contacts/groups/              - Listar grupos
POST   /api/contacts/groups/              - Crear grupo
GET    /api/contacts/groups/{uuid}/       - Detalle de grupo
PUT    /api/contacts/groups/{uuid}/       - Actualizar grupo
DELETE /api/contacts/groups/{uuid}/       - Eliminar grupo
GET    /api/contacts/groups/{uuid}/contacts/ - Contactos del grupo
```

### **Notifications Module**

```
# Notificaciones
GET    /api/notifications/                - Listar notificaciones
POST   /api/notifications/                - Crear notificación
GET    /api/notifications/{uuid}/         - Detalle de notificación
PUT    /api/notifications/{uuid}/         - Actualizar notificación
DELETE /api/notifications/{uuid}/         - Eliminar notificación

# Acciones de notificaciones
POST   /api/notifications/{uuid}/send/    - Enviar notificación
POST   /api/notifications/{uuid}/cancel/  - Cancelar notificación
GET    /api/notifications/inbox/          - Bandeja de entrada
POST   /api/notifications/mark-as-read/   - Marcar como leído
GET    /api/notifications/stats/          - Estadísticas

# Templates de notificaciones
GET    /api/notifications/templates/      - Listar templates
POST   /api/notifications/templates/      - Crear template
GET    /api/notifications/templates/{uuid}/ - Detalle de template
PUT    /api/notifications/templates/{uuid}/ - Actualizar template
DELETE /api/notifications/templates/{uuid}/ - Eliminar template
POST   /api/notifications/templates/{uuid}/preview/ - Preview del template

# Reglas de notificaciones
GET    /api/notifications/rules/          - Listar reglas
POST   /api/notifications/rules/          - Crear regla
GET    /api/notifications/rules/{uuid}/   - Detalle de regla
PUT    /api/notifications/rules/{uuid}/   - Actualizar regla
DELETE /api/notifications/rules/{uuid}/   - Eliminar regla
POST   /api/notifications/rules/{uuid}/toggle/ - Activar/desactivar regla
```

### **Authentication Module**

```
POST   /api/auth/magic-link/request/      - Solicitar magic link
POST   /api/auth/magic-link/verify/       - Verificar magic link
POST   /api/auth/google/                  - Login con Google
POST   /api/auth/telegram/                - Login con Telegram
POST   /api/auth/logout/                  - Cerrar sesión
GET    /api/auth/me/                      - Usuario actual

GET    /api/users/                        - Listar usuarios
GET    /api/users/{uuid}/                 - Detalle de usuario
```

### **Wallet Passes Module**

```
# Pases digitales
GET    /api/wallet-passes/                       - Listar pases
POST   /api/wallet-passes/                       - Crear pase
GET    /api/wallet-passes/{uuid}/                - Detalle de pase
PUT    /api/wallet-passes/{uuid}/                - Actualizar pase
PATCH  /api/wallet-passes/{uuid}/                - Actualización parcial
DELETE /api/wallet-passes/{uuid}/                - Eliminar pase

# Acciones de pases
GET    /api/wallet-passes/{uuid}/download/       - Descargar archivo del pase
POST   /api/wallet-passes/{uuid}/redeem/         - Canjear/escanear pase
POST   /api/wallet-passes/{uuid}/revoke/         - Revocar pase
GET    /api/wallet-passes/{uuid}/verify/         - Verificar validez del pase
GET    /api/wallet-passes/my-passes/             - Mis pases
GET    /api/wallet-passes/stats/                 - Estadísticas de pases

# Templates de pases
GET    /api/wallet-passes/templates/             - Listar templates
POST   /api/wallet-passes/templates/             - Crear template
GET    /api/wallet-passes/templates/{uuid}/      - Detalle de template
PUT    /api/wallet-passes/templates/{uuid}/      - Actualizar template
PATCH  /api/wallet-passes/templates/{uuid}/      - Actualización parcial
DELETE /api/wallet-passes/templates/{uuid}/      - Eliminar template
POST   /api/wallet-passes/templates/{uuid}/toggle/ - Activar/desactivar template
GET    /api/wallet-passes/templates/{uuid}/passes/ - Pases del template
GET    /api/wallet-passes/templates/stats/       - Estadísticas de templates

# Actualizaciones de pases
GET    /api/wallet-passes/updates/               - Listar actualizaciones
GET    /api/wallet-passes/updates/{id}/          - Detalle de actualización
```

### **Reports Module**

```
# Reportes
GET    /api/reports/                             - Listar reportes
POST   /api/reports/                             - Crear reporte
GET    /api/reports/{uuid}/                      - Detalle de reporte
PUT    /api/reports/{uuid}/                      - Actualizar reporte
PATCH  /api/reports/{uuid}/                      - Actualización parcial
DELETE /api/reports/{uuid}/                      - Eliminar reporte

# Acciones de reportes
GET    /api/reports/{uuid}/download/             - Descargar archivo del reporte
POST   /api/reports/{uuid}/regenerate/           - Regenerar reporte
POST   /api/reports/{uuid}/share/                - Compartir reporte
GET    /api/reports/my-reports/                  - Mis reportes
GET    /api/reports/shared-with-me/              - Reportes compartidos conmigo
GET    /api/reports/recent/                      - Reportes recientes (30 días)
GET    /api/reports/stats/                       - Estadísticas de reportes

# Templates de reportes
GET    /api/reports/templates/                   - Listar templates
POST   /api/reports/templates/                   - Crear template
GET    /api/reports/templates/{uuid}/            - Detalle de template
PUT    /api/reports/templates/{uuid}/            - Actualizar template
PATCH  /api/reports/templates/{uuid}/            - Actualización parcial
DELETE /api/reports/templates/{uuid}/            - Eliminar template
POST   /api/reports/templates/{uuid}/generate/   - Generar reporte desde template
POST   /api/reports/templates/{uuid}/duplicate/  - Duplicar template
POST   /api/reports/templates/{uuid}/toggle-favorite/ - Marcar/desmarcar favorito
GET    /api/reports/templates/favorites/         - Templates favoritos
GET    /api/reports/templates/my-templates/      - Mis templates

# Reportes programados
GET    /api/reports/scheduled/                   - Listar reportes programados
POST   /api/reports/scheduled/                   - Crear reporte programado
GET    /api/reports/scheduled/{uuid}/            - Detalle de programado
PUT    /api/reports/scheduled/{uuid}/            - Actualizar programado
PATCH  /api/reports/scheduled/{uuid}/            - Actualización parcial
DELETE /api/reports/scheduled/{uuid}/            - Eliminar programado
POST   /api/reports/scheduled/{uuid}/execute/    - Ejecutar manualmente
POST   /api/reports/scheduled/{uuid}/toggle/     - Activar/desactivar

# Reportes compartidos
GET    /api/reports/shares/                      - Listar compartidos
GET    /api/reports/shares/{id}/                 - Detalle de compartido
```

### **Messaging Module**

```
# Conversaciones
GET    /api/messaging/conversations/                - Listar conversaciones
POST   /api/messaging/conversations/                - Crear conversación
GET    /api/messaging/conversations/{uuid}/         - Detalle de conversación
PUT    /api/messaging/conversations/{uuid}/         - Actualizar conversación
PATCH  /api/messaging/conversations/{uuid}/         - Actualización parcial
DELETE /api/messaging/conversations/{uuid}/         - Eliminar conversación

# Acciones de conversaciones
POST   /api/messaging/conversations/{uuid}/add-members/ - Agregar miembros
POST   /api/messaging/conversations/{uuid}/remove-member/ - Eliminar miembro
POST   /api/messaging/conversations/{uuid}/leave/   - Salir de conversación
POST   /api/messaging/conversations/{uuid}/archive/ - Archivar conversación
POST   /api/messaging/conversations/{uuid}/unarchive/ - Desarchivar conversación
POST   /api/messaging/conversations/{uuid}/mark-as-read/ - Marcar como leído
GET    /api/messaging/conversations/{uuid}/members/ - Listar miembros
GET    /api/messaging/conversations/direct/         - Conversaciones directas
GET    /api/messaging/conversations/groups/         - Grupos y canales
GET    /api/messaging/conversations/stats/          - Estadísticas

# Mensajes
GET    /api/messaging/messages/                     - Listar mensajes
POST   /api/messaging/messages/                     - Enviar mensaje
GET    /api/messaging/messages/{uuid}/              - Detalle de mensaje
PUT    /api/messaging/messages/{uuid}/              - Actualizar mensaje
PATCH  /api/messaging/messages/{uuid}/              - Actualización parcial
DELETE /api/messaging/messages/{uuid}/              - Eliminar mensaje

# Acciones de mensajes
POST   /api/messaging/messages/{uuid}/react/        - Reaccionar a mensaje
DELETE /api/messaging/messages/{uuid}/unreact/      - Quitar reacción
GET    /api/messaging/messages/{uuid}/replies/      - Ver respuestas (hilos)
POST   /api/messaging/messages/{uuid}/mark-as-read/ - Marcar como leído
GET    /api/messaging/messages/search/              - Buscar mensajes

# Indicadores de escritura (typing)
POST   /api/messaging/typing/start/                 - Iniciar escritura
POST   /api/messaging/typing/stop/                  - Detener escritura
GET    /api/messaging/typing/{conversation_uuid}/   - Ver quién está escribiendo
```

### **Settings Module**

```
# Preferencias de usuario
GET    /api/settings/preferences/me/               - Mis preferencias
PUT    /api/settings/preferences/me/               - Actualizar preferencias
PATCH  /api/settings/preferences/me/               - Actualización parcial
POST   /api/settings/preferences/reset/            - Resetear a valores por defecto

# Configuraciones de aplicación (Admin)
GET    /api/settings/app/                          - Listar configuraciones
POST   /api/settings/app/                          - Crear configuración
GET    /api/settings/app/{uuid}/                   - Detalle de configuración
PUT    /api/settings/app/{uuid}/                   - Actualizar configuración
PATCH  /api/settings/app/{uuid}/                   - Actualización parcial
DELETE /api/settings/app/{uuid}/                   - Eliminar configuración
GET    /api/settings/app/public/                   - Configuraciones públicas
GET    /api/settings/app/by-category/              - Agrupar por categoría

# Configuraciones de tour
GET    /api/settings/tour/                         - Listar configuraciones
POST   /api/settings/tour/                         - Crear configuración
GET    /api/settings/tour/{uuid}/                  - Detalle de configuración
PUT    /api/settings/tour/{uuid}/                  - Actualizar configuración
PATCH  /api/settings/tour/{uuid}/                  - Actualización parcial
DELETE /api/settings/tour/{uuid}/                  - Eliminar configuración
GET    /api/settings/tour/by-tour/{tour_uuid}/     - Configuraciones de un tour

# Preferencias de notificaciones
GET    /api/settings/notification-preferences/     - Listar preferencias
POST   /api/settings/notification-preferences/     - Crear preferencia
GET    /api/settings/notification-preferences/{id}/ - Detalle
PUT    /api/settings/notification-preferences/{id}/ - Actualizar
PATCH  /api/settings/notification-preferences/{id}/ - Actualización parcial
DELETE /api/settings/notification-preferences/{id}/ - Eliminar
GET    /api/settings/notification-preferences/me/  - Mis preferencias
POST   /api/settings/notification-preferences/bulk-update/ - Actualización masiva
POST   /api/settings/notification-preferences/enable-all/ - Habilitar todas
POST   /api/settings/notification-preferences/disable-all/ - Deshabilitar todas

# Integraciones
GET    /api/settings/integrations/                 - Listar integraciones
POST   /api/settings/integrations/                 - Crear integración
GET    /api/settings/integrations/{uuid}/          - Detalle de integración
PUT    /api/settings/integrations/{uuid}/          - Actualizar integración
PATCH  /api/settings/integrations/{uuid}/          - Actualización parcial
DELETE /api/settings/integrations/{uuid}/          - Eliminar integración
POST   /api/settings/integrations/{uuid}/toggle/   - Activar/desactivar
POST   /api/settings/integrations/{uuid}/test/     - Probar conexión
GET    /api/settings/integrations/by-type/         - Agrupar por tipo

# Feature Flags (Admin)
GET    /api/settings/features/                     - Listar feature flags
POST   /api/settings/features/                     - Crear feature flag
GET    /api/settings/features/{uuid}/              - Detalle de feature flag
PUT    /api/settings/features/{uuid}/              - Actualizar feature flag
PATCH  /api/settings/features/{uuid}/              - Actualización parcial
DELETE /api/settings/features/{uuid}/              - Eliminar feature flag
POST   /api/settings/features/{uuid}/toggle/       - Activar/desactivar
POST   /api/settings/features/{uuid}/enable-for-user/ - Habilitar para usuario
POST   /api/settings/features/{uuid}/disable-for-user/ - Deshabilitar para usuario
POST   /api/settings/features/{uuid}/enable-for-tour/ - Habilitar para tour
POST   /api/settings/features/{uuid}/disable-for-tour/ - Deshabilitar para tour
GET    /api/settings/features/check/               - Verificar feature flag
GET    /api/settings/features/my-features/         - Features habilitados para mí
```

---

## 📝 Reglas de Construcción de URLs

### 1. Estructura Base

```python
# En api/urls.py
urlpatterns = [
    path('{module}/', include('apps.{module}.urls')),
]
```

### 2. Router del Módulo

```python
# En apps/{module}/urls.py
from rest_framework.routers import DefaultRouter
from .views import ResourceViewSet

router = DefaultRouter()

# Registrar en raíz para que quede /api/{module}/
router.register(r'', ResourceViewSet, basename='resource')

# Sub-recursos
router.register(r'sub-resource', SubResourceViewSet, basename='sub-resource')

urlpatterns = [
    path('', include(router.urls)),
]
```

**Resultado:**
- `/api/{module}/` → ResourceViewSet
- `/api/{module}/sub-resource/` → SubResourceViewSet

### 3. Identificadores

✅ **SIEMPRE usar UUID:**
```
/api/tours/{uuid}/              ← Correcto
```

❌ **NUNCA usar ID secuencial:**
```
/api/tours/123/                 ← Incorrecto
```

### 4. Acciones Custom

```python
# En el ViewSet
@action(detail=True, methods=['post'])
def activate(self, request, uuid=None):
    """POST /api/tours/{uuid}/activate/"""
    pass

@action(detail=False, methods=['get'])
def my_tours(self, request):
    """GET /api/tours/my_tours/"""
    pass
```

**Resultado:**
- Detail actions: `/api/tours/{uuid}/activate/`
- List actions: `/api/tours/my_tours/`

---

## 🔍 Filtros y Búsqueda

Los filtros se pasan como query parameters:

```
GET /api/tours/?status=active
GET /api/tours/?start_date_after=2024-01-01
GET /api/tours/?search=world+tour
GET /api/tours/?ordering=-created_at
GET /api/tours/?page=2&page_size=50
```

---

## 🎨 Convenciones de Nombres

### URLs (kebab-case)

```
/api/tours/members/              ← Correcto
/api/tours/tour-members/         ← Aceptable si es más claro
/api/tour_members/               ← Incorrecto (no usar snake_case)
/api/tourMembers/                ← Incorrecto (no usar camelCase)
```

### Acciones Custom (snake_case)

```python
@action(detail=True, methods=['post'])
def invite_member(self, request, uuid=None):
    """URL: /api/tours/{uuid}/invite_member/"""
    pass
```

---

## 🚫 Anti-patrones a Evitar

### ❌ NO: Versionado en URL

```
/api/v1/tours/                   ← NO hacer esto
/api/v2/tours/                   ← NO hacer esto
```

**Por qué:** El versionado se maneja mejor con:
- Headers: `Accept: application/vnd.giras.v2+json`
- Query params: `/api/tours/?version=2`
- Diferentes dominios: `api.giras.app` vs `api-v2.giras.app`

### ❌ NO: Verbos en URLs

```
/api/tours/create/               ← NO (usar POST /api/tours/)
/api/tours/get-all/              ← NO (usar GET /api/tours/)
/api/tours/delete/{uuid}/        ← NO (usar DELETE /api/tours/{uuid}/)
```

### ❌ NO: Rutas anidadas profundas

```
/api/tours/{uuid}/events/{uuid}/flights/{uuid}/     ← Demasiado anidado
```

**Mejor:**
```
/api/events/{uuid}/flights/                          ← Más simple
```

### ❌ NO: IDs secuenciales

```
/api/tours/1234/                 ← NUNCA exponer IDs numéricos
```

---

## ✅ Checklist para Nuevos Endpoints

Cuando crees un nuevo módulo, verifica:

- [ ] URLs sin versionado (`/api/{module}/` no `/api/v1/{module}/`)
- [ ] Usa UUID en URLs, nunca IDs secuenciales
- [ ] Router registrado en raíz del módulo
- [ ] Nombres en kebab-case para URLs
- [ ] Acciones custom en snake_case
- [ ] Documentación en docstrings de ViewSets
- [ ] Ejemplos de uso en comentarios

---

## 📚 Referencias

- [Documentación de API](./api/)
- [REST API Guidelines](https://restfulapi.net/)
- [Django REST Framework Routers](https://www.django-rest-framework.org/api-guide/routers/)

---

**Proyecto:** Giras Backend
**Mantenido por:** Equipo de Desarrollo
