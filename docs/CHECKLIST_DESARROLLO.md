# ✅ Checklist de Desarrollo - Frontend Giras

> Guía paso a paso para el desarrollo del frontend

---

## 📦 Fase 0: Preparación del Backend

### Backend Setup

- [ ] Backend corriendo en `http://127.0.0.1:8000`
- [ ] Crear superusuario
  ```bash
  python manage.py createsuperuser
  ```
- [ ] Verificar admin funciona: `http://127.0.0.1:8000/admin/`
- [ ] Crear 2-3 usuarios de prueba
- [ ] Crear 1-2 tours de ejemplo
- [ ] Crear 5-10 eventos de ejemplo
- [ ] Verificar CORS configurado para localhost:5173

### Documentación

- [ ] Leer `PLAN_INTEGRACION_FRONTEND.md`
- [ ] Revisar `API_ENDPOINTS.md`
- [ ] Revisar `FRONTEND_CODE_EXAMPLES.md`

### Testing Backend

- [ ] Probar login endpoint con Postman/curl
  ```bash
  curl -X POST http://127.0.0.1:8000/api/auth/login/ \
    -H "Content-Type: application/json" \
    -d '{"email":"admin@test.com","password":"admin123"}'
  ```
- [ ] Probar endpoint de tours
- [ ] Probar endpoint de eventos

---

## 🚀 Fase 1: Proyecto Frontend Base

### Inicializar Proyecto

- [ ] Crear proyecto Vue con Vite
  ```bash
  cd /Users/nubedeideas/Documents/dev/giras/
  npm create vite@latest frontend -- --template vue
  cd frontend
  npm install
  ```

### Instalar Dependencias Core

- [ ] Vue Router
  ```bash
  npm install vue-router@4
  ```
- [ ] Pinia (State Management)
  ```bash
  npm install pinia
  ```
- [ ] Axios
  ```bash
  npm install axios
  ```
- [ ] Day.js
  ```bash
  npm install dayjs
  ```

### Instalar UI Framework (elegir uno)

**Opción 1: PrimeVue (Recomendado)**
- [ ] Instalar PrimeVue
  ```bash
  npm install primevue primeicons
  ```

**Opción 2: Element Plus**
- [ ] Instalar Element Plus
  ```bash
  npm install element-plus @element-plus/icons-vue
  ```

**Opción 3: Vuetify 3**
- [ ] Instalar Vuetify
  ```bash
  npm install vuetify@next @mdi/font
  ```

### Configuración

- [ ] Crear archivo `.env.development`
  ```env
  VITE_API_BASE_URL=http://127.0.0.1:8000
  VITE_API_TIMEOUT=30000
  ```
- [ ] Configurar `vite.config.js` (copiar del documento de ejemplos)
- [ ] Configurar alias `@` para imports

### Estructura de Carpetas

- [ ] Crear carpeta `src/api/`
- [ ] Crear carpeta `src/stores/`
- [ ] Crear carpeta `src/router/`
- [ ] Crear carpeta `src/views/`
- [ ] Crear carpeta `src/components/common/`
- [ ] Crear carpeta `src/components/layout/`
- [ ] Crear carpeta `src/composables/`
- [ ] Crear carpeta `src/utils/`

### Primer Test

- [ ] Levantar dev server: `npm run dev`
- [ ] Verificar que abre en `http://localhost:5173`
- [ ] Ver página inicial de Vite

---

## 🔐 Fase 2: Autenticación

### API Layer

- [ ] Crear `src/api/axios-instance.js` (copiar del documento de ejemplos)
- [ ] Crear `src/api/auth.api.js`
- [ ] Probar que axios se conecta al backend

### State Management

- [ ] Configurar Pinia en `main.js`
- [ ] Crear `src/stores/auth.store.js` (copiar del documento de ejemplos)
- [ ] Implementar:
  - [ ] Estado: user, accessToken, refreshToken, isLoading, error
  - [ ] Getter: isAuthenticated, userFullName
  - [ ] Action: login()
  - [ ] Action: logout()
  - [ ] Action: register()
  - [ ] Action: fetchCurrentUser()

### Router

- [ ] Crear `src/router/index.js` (copiar del documento de ejemplos)
- [ ] Configurar rutas básicas:
  - [ ] `/` → redirect a `/dashboard`
  - [ ] `/login`
  - [ ] `/register`
  - [ ] `/dashboard`
- [ ] Implementar navigation guard para auth
- [ ] Implementar navigation guard para guest

### Componentes Base

- [ ] Crear `src/components/common/LoadingSpinner.vue`
- [ ] Crear `src/components/common/ErrorMessage.vue`

### Vistas de Auth

- [ ] Crear `src/views/auth/LoginView.vue` (copiar del documento de ejemplos)
- [ ] Crear `src/views/auth/RegisterView.vue`
- [ ] Implementar formulario de login
- [ ] Implementar formulario de registro
- [ ] Agregar validación de campos
- [ ] Mostrar errores del backend

### Testing Auth

- [ ] Probar login con usuario existente
- [ ] Verificar que guarda token en localStorage
- [ ] Verificar que redirige a dashboard después de login
- [ ] Probar logout
- [ ] Verificar que limpia localStorage al logout
- [ ] Probar acceso a ruta protegida sin auth (debe redirigir a login)
- [ ] Probar registro de nuevo usuario

---

## 🎸 Fase 3A: Módulo de Tours (Semana 1-2)

### API Services

- [ ] Crear `src/api/tours.api.js`
- [ ] Implementar métodos:
  - [ ] `getTours(params)`
  - [ ] `getTour(uuid)`
  - [ ] `createTour(data)`
  - [ ] `updateTour(uuid, data)`
  - [ ] `deleteTour(uuid)`
  - [ ] `getTourMembers(uuid)`
  - [ ] `getTourStats(uuid)`

### Store

- [ ] Crear `src/stores/tours.store.js` (copiar del documento de ejemplos)
- [ ] Implementar:
  - [ ] Estado: tours, currentTour, isLoading, error, pagination
  - [ ] Getters: activeTours, upcomingTours
  - [ ] Actions: fetchTours, fetchTour, createTour, updateTour, deleteTour

### Componentes

- [ ] Crear `src/components/tours/TourCard.vue`
  - [ ] Mostrar: nombre, artista, fechas, status
  - [ ] Acciones: ver detalle, editar, eliminar
- [ ] Crear `src/components/tours/TourForm.vue`
  - [ ] Campos: nombre, artista, descripción, fechas, presupuesto
  - [ ] Validación
  - [ ] Manejo de errores
- [ ] Crear `src/components/tours/TourStats.vue`
  - [ ] Mostrar estadísticas del tour

### Vistas

- [ ] Crear `src/views/tours/TourListView.vue`
  - [ ] Lista de tours con TourCard
  - [ ] Filtros: status, búsqueda
  - [ ] Paginación
  - [ ] Botón "Crear Tour"
- [ ] Crear `src/views/tours/TourDetailView.vue`
  - [ ] Información completa del tour
  - [ ] Estadísticas
  - [ ] Lista de eventos del tour
  - [ ] Lista de miembros
  - [ ] Botones: editar, eliminar
- [ ] Crear `src/views/tours/TourFormView.vue`
  - [ ] Modo crear
  - [ ] Modo editar
  - [ ] Usar TourForm component

### Testing Tours

- [ ] Listar tours
- [ ] Crear tour nuevo
- [ ] Ver detalle de tour
- [ ] Editar tour
- [ ] Eliminar tour (soft delete)
- [ ] Verificar filtros funcionan
- [ ] Verificar paginación funciona
- [ ] Verificar búsqueda funciona

---

## 📅 Fase 3B: Módulo de Events (Semana 2-3)

### API Services

- [ ] Crear `src/api/events.api.js`
- [ ] Implementar CRUD básico
- [ ] Implementar `getEventsByTour(tourUuid)`
- [ ] Implementar `getEventsCalendar(params)`

### Store

- [ ] Crear `src/stores/events.store.js`
- [ ] Implementar estado y actions similares a tours

### Componentes

- [ ] Crear `src/components/events/EventCard.vue`
- [ ] Crear `src/components/events/EventForm.vue`
- [ ] Crear `src/components/events/EventCalendar.vue` (opcional: usar FullCalendar)

### Vistas

- [ ] Crear `src/views/events/EventListView.vue`
- [ ] Crear `src/views/events/EventDetailView.vue`
- [ ] Crear `src/views/events/EventFormView.vue`

### Integración con Tours

- [ ] En TourDetailView, mostrar eventos del tour
- [ ] Botón "Agregar Evento" en TourDetailView

### Testing Events

- [ ] Listar eventos
- [ ] Filtrar por tour
- [ ] Crear evento
- [ ] Editar evento
- [ ] Eliminar evento

---

## 👥 Fase 3C: Módulo de Contacts (Semana 3-4)

### API Services

- [ ] Crear `src/api/contacts.api.js`

### Store

- [ ] Crear `src/stores/contacts.store.js`

### Componentes

- [ ] Crear `src/components/contacts/ContactCard.vue`
- [ ] Crear `src/components/contacts/ContactForm.vue`
- [ ] Crear `src/components/contacts/ContactList.vue`

### Vistas

- [ ] Crear `src/views/contacts/ContactListView.vue`
  - [ ] Búsqueda
  - [ ] Filtros: tipo, favoritos, emergencias
- [ ] Crear `src/views/contacts/ContactDetailView.vue`
- [ ] Crear `src/views/contacts/ContactFormView.vue`

### Testing Contacts

- [ ] CRUD básico
- [ ] Búsqueda funciona
- [ ] Marcar/desmarcar favorito
- [ ] Marcar/desmarcar emergencia

---

## 🔔 Fase 3D: Módulo de Notifications (Semana 4)

### API Services

- [ ] Crear `src/api/notifications.api.js`

### Store

- [ ] Crear `src/stores/notifications.store.js`
- [ ] Implementar polling cada 30 segundos (opcional)

### Componentes

- [ ] Crear `src/components/notifications/NotificationBadge.vue`
  - [ ] Mostrar número de no leídas
  - [ ] En Navbar
- [ ] Crear `src/components/notifications/NotificationCenter.vue`
  - [ ] Dropdown con lista de notificaciones
- [ ] Crear `src/components/notifications/NotificationItem.vue`

### Testing Notifications

- [ ] Ver notificaciones
- [ ] Marcar como leída
- [ ] Marcar todas como leídas
- [ ] Badge actualiza correctamente

---

## 📊 Fase 3E: Dashboard (Semana 6)

### Componentes

- [ ] Crear `src/components/dashboard/StatsCard.vue`
- [ ] Crear `src/components/dashboard/RecentActivity.vue`
- [ ] Crear `src/components/dashboard/UpcomingEvents.vue`
- [ ] Crear `src/components/dashboard/QuickActions.vue`

### Vista Dashboard

- [ ] Crear `src/views/dashboard/DashboardView.vue`
- [ ] Integrar todos los widgets
- [ ] Mostrar estadísticas generales
- [ ] Mostrar próximos eventos
- [ ] Acciones rápidas: crear tour, crear evento, etc.

### Gráficas (Opcional)

- [ ] Instalar Chart.js
  ```bash
  npm install chart.js vue-chartjs
  ```
- [ ] Agregar gráfica de eventos por mes
- [ ] Agregar gráfica de presupuesto

---

## 🎨 Fase 4: UI/UX Refinement

### Layout Global

- [ ] Crear `src/components/layout/DefaultLayout.vue`
  - [ ] Navbar
  - [ ] Sidebar
  - [ ] Main content area
  - [ ] Footer
- [ ] Crear `src/components/layout/Navbar.vue`
  - [ ] Logo
  - [ ] Menú principal
  - [ ] NotificationBadge
  - [ ] User dropdown con logout
- [ ] Crear `src/components/layout/Sidebar.vue`
  - [ ] Navegación principal
  - [ ] Enlaces: Dashboard, Tours, Events, Contacts, etc.

### Estilos Globales

- [ ] Crear `src/assets/styles/variables.css`
  - [ ] Colores
  - [ ] Tipografía
  - [ ] Espaciados
- [ ] Crear `src/assets/styles/main.css`
  - [ ] Reset CSS
  - [ ] Estilos globales
- [ ] Aplicar tema consistente

### Responsive Design

- [ ] Verificar responsive en móvil (< 768px)
- [ ] Verificar responsive en tablet (768px - 1024px)
- [ ] Verificar responsive en desktop (> 1024px)
- [ ] Sidebar colapsable en móvil

### Accesibilidad

- [ ] Verificar navegación por teclado funciona
- [ ] Agregar ARIA labels donde sea necesario
- [ ] Verificar contraste de colores
- [ ] Agregar focus states visibles

---

## ⚡ Fase 5: Optimización

### Performance

- [ ] Implementar lazy loading de rutas
  ```javascript
  component: () => import('@/views/TourListView.vue')
  ```
- [ ] Implementar debounce en búsquedas
- [ ] Optimizar renders con `v-memo` donde sea necesario
- [ ] Analizar bundle size
  ```bash
  npm run build
  npx vite-bundle-visualizer
  ```

### Caché

- [ ] Implementar caché de datos con TTL
- [ ] Usar `keepalive` para vistas que lo necesiten

### Manejo de Errores

- [ ] Crear composable `useToast.js`
- [ ] Implementar toast notifications
- [ ] Manejo global de errores 404
- [ ] Manejo global de errores 500
- [ ] Página de error 404
- [ ] Página de error general

### Loading States

- [ ] Skeleton loaders para listas
- [ ] Loading spinner para acciones
- [ ] Disable buttons durante loading

---

## 🧪 Fase 6: Testing

### Unit Tests

- [ ] Instalar Vitest
  ```bash
  npm install -D vitest @vue/test-utils
  ```
- [ ] Tests para auth.store
- [ ] Tests para tours.store
- [ ] Tests para composables
- [ ] Ejecutar tests: `npm run test`

### E2E Tests (Opcional)

- [ ] Instalar Cypress
  ```bash
  npm install -D cypress
  ```
- [ ] Test: Login flow
- [ ] Test: Crear tour
- [ ] Test: Crear evento
- [ ] Ejecutar tests: `npx cypress open`

---

## 🚀 Fase 7: Deployment

### Preparación

- [ ] Crear `.env.production`
  ```env
  VITE_API_BASE_URL=https://api.giras.app
  ```
- [ ] Build de producción
  ```bash
  npm run build
  ```
- [ ] Verificar que el build funciona localmente
  ```bash
  npm run preview
  ```

### Deploy Frontend

**Opción A: Vercel (Recomendado)**
- [ ] Crear cuenta en Vercel
- [ ] Conectar repositorio GitHub
- [ ] Configurar variables de entorno
- [ ] Deploy automático

**Opción B: Netlify**
- [ ] Crear cuenta en Netlify
- [ ] Conectar repositorio
- [ ] Configurar redirects para SPA
- [ ] Deploy

### Deploy Backend

**Opción A: Railway**
- [ ] Crear cuenta en Railway
- [ ] Deploy desde GitHub
- [ ] Configurar variables de entorno
- [ ] Conectar MySQL

**Opción B: DigitalOcean**
- [ ] Crear droplet
- [ ] Configurar servidor
- [ ] Deploy con Gunicorn + Nginx

### Post-Deploy

- [ ] Verificar frontend funciona en producción
- [ ] Verificar API se conecta correctamente
- [ ] Configurar dominio personalizado
- [ ] Configurar SSL (automático en Vercel/Netlify)
- [ ] Probar flujos críticos en producción

---

## 🔧 Módulos Adicionales (Opcional)

### Wallet Passes

- [ ] API services
- [ ] Store
- [ ] Componentes
- [ ] Vistas

### Reports

- [ ] API services
- [ ] Store
- [ ] Componentes
- [ ] Vistas

### Messaging

- [ ] API services
- [ ] Store
- [ ] WebSocket integration
- [ ] Componentes de chat
- [ ] Vista de conversaciones

### Settings

- [ ] Vista de preferencias
- [ ] Vista de configuración de tour
- [ ] Vista de integraciones

---

## 📊 Métricas de Éxito

### Funcionalidad

- [ ] Todos los módulos core funcionan (Auth, Tours, Events, Contacts)
- [ ] Sin errores en consola
- [ ] Todos los endpoints integrados

### Performance

- [ ] First Contentful Paint < 1.5s
- [ ] Time to Interactive < 3.5s
- [ ] Lighthouse score > 90

### Testing

- [ ] Cobertura de tests > 70%
- [ ] Todos los E2E tests pasan

### UX

- [ ] Responsive en todos los dispositivos
- [ ] Sin problemas de accesibilidad
- [ ] Navegación intuitiva

---

## 📝 Notas

- Marcar cada item cuando esté completado
- Hacer commits frecuentes con mensajes descriptivos
- Hacer code review antes de merge a main
- Documentar decisiones importantes
- Mantener este checklist actualizado

---

**Última actualización**: 13 de enero de 2026
**Progreso actual**: 0/200+ tareas completadas

¡Buena suerte con el desarrollo! 🚀
