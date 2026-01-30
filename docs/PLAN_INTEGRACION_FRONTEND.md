# Plan de Ejecución - Integración Frontend Vue + Backend Django

> **Proyecto**: Giras - Sistema de Gestión para Tour Managers
> **Backend**: Django 4.2.11 + DRF 3.14.0
> **Frontend**: Vue.js 3 (a desarrollar)
> **Fecha**: 13 de enero de 2026

---

## 📋 Índice

1. [Fase 0: Preparación del Backend](#fase-0-preparación-del-backend)
2. [Fase 1: Configuración del Proyecto Frontend](#fase-1-configuración-del-proyecto-frontend)
3. [Fase 2: Autenticación e Integración Base](#fase-2-autenticación-e-integración-base)
4. [Fase 3: Desarrollo Modular](#fase-3-desarrollo-modular)
5. [Fase 4: Integración Avanzada](#fase-4-integración-avanzada)
6. [Fase 5: Testing y Optimización](#fase-5-testing-y-optimización)
7. [Fase 6: Deployment](#fase-6-deployment)
8. [Recursos y Referencias](#recursos-y-referencias)

---

## Fase 0: Preparación del Backend

**Duración estimada**: 1-2 días
**Estado**: ✅ COMPLETADO

### ✅ Tareas Completadas

- [x] Instalación de dependencias
- [x] Configuración de base de datos MySQL
- [x] Generación de migraciones para todos los módulos
- [x] Aplicación de migraciones
- [x] Verificación con `python manage.py check`

### 🔄 Tareas Pendientes

#### 1. Crear Superusuario para Pruebas
```bash
python manage.py createsuperuser
```

#### 2. Configurar CORS para Desarrollo
```python
# config/settings/development.py - Verificar configuración

CORS_ALLOW_ALL_ORIGINS = False
CORS_ALLOWED_ORIGINS = [
    'http://localhost:5173',  # Vite dev server
    'http://localhost:3000',  # Alternative port
    'http://127.0.0.1:5173',
    'http://127.0.0.1:3000',
]

CORS_ALLOW_CREDENTIALS = True
CORS_ALLOW_HEADERS = [
    'accept',
    'accept-encoding',
    'authorization',
    'content-type',
    'dnt',
    'origin',
    'user-agent',
    'x-csrftoken',
    'x-requested-with',
]
```

#### 3. Crear Datos de Prueba (Fixtures o Script)
```bash
# Crear script: scripts/seed_data.py
python manage.py shell < scripts/seed_data.py
```

**Datos necesarios**:
- 3-5 usuarios de prueba
- 2-3 tours de ejemplo
- 5-10 eventos por tour
- Algunos contactos
- Notificaciones de prueba

#### 4. Documentar Endpoints con Swagger/OpenAPI
```bash
# Instalar drf-spectacular (si no está)
pip install drf-spectacular

# Generar schema
python manage.py spectacular --file schema.yml
```

#### 5. Probar Endpoints con Postman/Thunder Client
- Crear colección de Postman con todos los endpoints
- Documentar flujo de autenticación
- Probar CRUD básico de cada módulo

---

## Fase 1: Configuración del Proyecto Frontend

**Duración estimada**: 2-3 días
**Prioridad**: ALTA

### 1.1 Inicializar Proyecto Vue

```bash
# Navegar al directorio raíz del proyecto
cd /Users/nubedeideas/Documents/dev/giras/

# Crear proyecto Vue con Vite
npm create vite@latest frontend -- --template vue

# O con Vue CLI (alternativa)
vue create frontend

cd frontend
npm install
```

**Configuración recomendada**:
- ✅ Vue 3
- ✅ Composition API
- ✅ TypeScript (opcional pero recomendado)
- ✅ Vue Router
- ✅ Pinia (state management)
- ✅ Vite (build tool)

### 1.2 Instalar Dependencias Esenciales

```bash
# Router y State Management
npm install vue-router@4 pinia

# HTTP Client
npm install axios

# UI Framework (elegir uno)
npm install primevue primeicons  # Opción 1: PrimeVue
# O
npm install vuetify@next        # Opción 2: Vuetify 3
# O
npm install element-plus        # Opción 3: Element Plus

# Utilidades
npm install dayjs               # Manejo de fechas
npm install vee-validate yup    # Validación de formularios
npm install @vueuse/core        # Vue composables utilities

# Dev dependencies
npm install -D @types/node
```

### 1.3 Estructura de Carpetas Propuesta

```
frontend/
├── public/
│   └── favicon.ico
├── src/
│   ├── api/                    # Servicios de API
│   │   ├── axios-instance.js
│   │   ├── auth.api.js
│   │   ├── tours.api.js
│   │   ├── events.api.js
│   │   ├── contacts.api.js
│   │   ├── notifications.api.js
│   │   ├── wallet-passes.api.js
│   │   ├── reports.api.js
│   │   ├── messaging.api.js
│   │   └── settings.api.js
│   │
│   ├── assets/                 # Imágenes, estilos globales
│   │   ├── styles/
│   │   │   ├── main.css
│   │   │   ├── variables.css
│   │   │   └── tailwind.css (si usas Tailwind)
│   │   └── images/
│   │
│   ├── components/             # Componentes reutilizables
│   │   ├── common/            # Botones, inputs, modales
│   │   ├── layout/            # Navbar, Sidebar, Footer
│   │   ├── tours/             # Componentes específicos de tours
│   │   ├── events/
│   │   ├── contacts/
│   │   └── ...
│   │
│   ├── composables/           # Lógica reutilizable
│   │   ├── useAuth.js
│   │   ├── useApi.js
│   │   ├── useToast.js
│   │   └── usePermissions.js
│   │
│   ├── layouts/               # Layouts de página
│   │   ├── DefaultLayout.vue
│   │   ├── AuthLayout.vue
│   │   └── DashboardLayout.vue
│   │
│   ├── router/                # Configuración de rutas
│   │   └── index.js
│   │
│   ├── stores/                # Pinia stores
│   │   ├── auth.store.js
│   │   ├── tours.store.js
│   │   ├── events.store.js
│   │   └── ...
│   │
│   ├── types/                 # TypeScript types (si usas TS)
│   │   └── index.ts
│   │
│   ├── utils/                 # Utilidades
│   │   ├── date.js
│   │   ├── format.js
│   │   └── validators.js
│   │
│   ├── views/                 # Páginas/Vistas
│   │   ├── auth/
│   │   │   ├── LoginView.vue
│   │   │   └── RegisterView.vue
│   │   ├── dashboard/
│   │   │   └── DashboardView.vue
│   │   ├── tours/
│   │   │   ├── TourListView.vue
│   │   │   ├── TourDetailView.vue
│   │   │   └── TourFormView.vue
│   │   ├── events/
│   │   ├── contacts/
│   │   └── ...
│   │
│   ├── App.vue
│   └── main.js
│
├── .env.development
├── .env.production
├── vite.config.js
└── package.json
```

### 1.4 Configurar Variables de Entorno

```env
# .env.development
VITE_API_BASE_URL=http://127.0.0.1:8000
VITE_API_TIMEOUT=30000
VITE_GOOGLE_MAPS_API_KEY=
```

```env
# .env.production
VITE_API_BASE_URL=https://api.giras.app
VITE_API_TIMEOUT=30000
VITE_GOOGLE_MAPS_API_KEY=
```

---

## Fase 2: Autenticación e Integración Base

**Duración estimada**: 3-5 días
**Prioridad**: CRÍTICA

### 2.1 Configurar Axios Instance

```javascript
// src/api/axios-instance.js
import axios from 'axios';

const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL,
  timeout: import.meta.env.VITE_API_TIMEOUT,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor - agregar token
apiClient.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('access_token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// Response interceptor - manejar errores y refresh token
apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;

    // Si el error es 401 y no hemos reintentado
    if (error.response?.status === 401 && !originalRequest._retry) {
      originalRequest._retry = true;

      try {
        const refreshToken = localStorage.getItem('refresh_token');
        const { data } = await axios.post(
          `${import.meta.env.VITE_API_BASE_URL}/api/auth/token/refresh/`,
          { refresh: refreshToken }
        );

        localStorage.setItem('access_token', data.access);
        apiClient.defaults.headers.common['Authorization'] = `Bearer ${data.access}`;
        originalRequest.headers['Authorization'] = `Bearer ${data.access}`;

        return apiClient(originalRequest);
      } catch (refreshError) {
        // Refresh falló, redirigir a login
        localStorage.removeItem('access_token');
        localStorage.removeItem('refresh_token');
        window.location.href = '/login';
        return Promise.reject(refreshError);
      }
    }

    return Promise.reject(error);
  }
);

export default apiClient;
```

### 2.2 Crear Servicio de Autenticación

```javascript
// src/api/auth.api.js
import apiClient from './axios-instance';

export const authApi = {
  // Login con email/password
  login(credentials) {
    return apiClient.post('/api/auth/login/', credentials);
  },

  // Registro
  register(userData) {
    return apiClient.post('/api/auth/register/', userData);
  },

  // Logout
  logout() {
    return apiClient.post('/api/auth/logout/');
  },

  // Refresh token
  refreshToken(refresh) {
    return apiClient.post('/api/auth/token/refresh/', { refresh });
  },

  // Obtener usuario actual
  getCurrentUser() {
    return apiClient.get('/api/auth/me/');
  },

  // Google OAuth
  googleLogin(tokenId) {
    return apiClient.post('/api/auth/google/', { token: tokenId });
  },

  // Magic Link
  requestMagicLink(email) {
    return apiClient.post('/api/auth/magic-link/request/', { email });
  },

  verifyMagicLink(token) {
    return apiClient.post('/api/auth/magic-link/verify/', { token });
  },
};
```

### 2.3 Crear Auth Store (Pinia)

```javascript
// src/stores/auth.store.js
import { defineStore } from 'pinia';
import { ref, computed } from 'vue';
import { authApi } from '@/api/auth.api';

export const useAuthStore = defineStore('auth', () => {
  // State
  const user = ref(null);
  const accessToken = ref(localStorage.getItem('access_token'));
  const refreshToken = ref(localStorage.getItem('refresh_token'));
  const isLoading = ref(false);
  const error = ref(null);

  // Getters
  const isAuthenticated = computed(() => !!accessToken.value);
  const userFullName = computed(() => {
    if (!user.value) return '';
    return `${user.value.first_name} ${user.value.last_name}`.trim();
  });

  // Actions
  async function login(credentials) {
    isLoading.value = true;
    error.value = null;

    try {
      const { data } = await authApi.login(credentials);

      accessToken.value = data.access;
      refreshToken.value = data.refresh;
      user.value = data.user;

      localStorage.setItem('access_token', data.access);
      localStorage.setItem('refresh_token', data.refresh);

      return data;
    } catch (err) {
      error.value = err.response?.data?.message || 'Error al iniciar sesión';
      throw err;
    } finally {
      isLoading.value = false;
    }
  }

  async function logout() {
    try {
      await authApi.logout();
    } catch (err) {
      console.error('Error al cerrar sesión:', err);
    } finally {
      // Limpiar estado local
      user.value = null;
      accessToken.value = null;
      refreshToken.value = null;
      localStorage.removeItem('access_token');
      localStorage.removeItem('refresh_token');
    }
  }

  async function fetchCurrentUser() {
    if (!accessToken.value) return;

    isLoading.value = true;
    try {
      const { data } = await authApi.getCurrentUser();
      user.value = data;
      return data;
    } catch (err) {
      error.value = err.response?.data?.message;
      throw err;
    } finally {
      isLoading.value = false;
    }
  }

  async function register(userData) {
    isLoading.value = true;
    error.value = null;

    try {
      const { data } = await authApi.register(userData);
      return data;
    } catch (err) {
      error.value = err.response?.data?.message || 'Error al registrarse';
      throw err;
    } finally {
      isLoading.value = false;
    }
  }

  return {
    // State
    user,
    accessToken,
    refreshToken,
    isLoading,
    error,
    // Getters
    isAuthenticated,
    userFullName,
    // Actions
    login,
    logout,
    fetchCurrentUser,
    register,
  };
});
```

### 2.4 Configurar Router con Guards

```javascript
// src/router/index.js
import { createRouter, createWebHistory } from 'vue-router';
import { useAuthStore } from '@/stores/auth.store';

const routes = [
  {
    path: '/',
    redirect: '/dashboard',
  },
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/auth/LoginView.vue'),
    meta: { requiresGuest: true },
  },
  {
    path: '/register',
    name: 'Register',
    component: () => import('@/views/auth/RegisterView.vue'),
    meta: { requiresGuest: true },
  },
  {
    path: '/dashboard',
    name: 'Dashboard',
    component: () => import('@/views/dashboard/DashboardView.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/tours',
    name: 'Tours',
    component: () => import('@/views/tours/TourListView.vue'),
    meta: { requiresAuth: true },
  },
  // ... más rutas
];

const router = createRouter({
  history: createWebHistory(),
  routes,
});

// Navigation guards
router.beforeEach(async (to, from, next) => {
  const authStore = useAuthStore();

  // Rutas que requieren autenticación
  if (to.meta.requiresAuth && !authStore.isAuthenticated) {
    return next({ name: 'Login', query: { redirect: to.fullPath } });
  }

  // Rutas solo para invitados (login/register)
  if (to.meta.requiresGuest && authStore.isAuthenticated) {
    return next({ name: 'Dashboard' });
  }

  // Si está autenticado pero no tenemos datos del usuario
  if (authStore.isAuthenticated && !authStore.user) {
    try {
      await authStore.fetchCurrentUser();
    } catch (error) {
      console.error('Error al obtener usuario:', error);
      await authStore.logout();
      return next({ name: 'Login' });
    }
  }

  next();
});

export default router;
```

### 2.5 Crear Vistas de Autenticación

```vue
<!-- src/views/auth/LoginView.vue -->
<template>
  <div class="login-container">
    <div class="login-card">
      <h1>Iniciar Sesión</h1>

      <form @submit.prevent="handleLogin">
        <div class="form-group">
          <label for="email">Email</label>
          <input
            id="email"
            v-model="credentials.email"
            type="email"
            required
            placeholder="tu@email.com"
          />
        </div>

        <div class="form-group">
          <label for="password">Contraseña</label>
          <input
            id="password"
            v-model="credentials.password"
            type="password"
            required
            placeholder="••••••••"
          />
        </div>

        <button
          type="submit"
          :disabled="authStore.isLoading"
          class="btn-primary"
        >
          {{ authStore.isLoading ? 'Iniciando sesión...' : 'Iniciar Sesión' }}
        </button>

        <p v-if="authStore.error" class="error-message">
          {{ authStore.error }}
        </p>
      </form>

      <div class="divider">O</div>

      <button @click="handleGoogleLogin" class="btn-google">
        Continuar con Google
      </button>

      <p class="register-link">
        ¿No tienes cuenta?
        <router-link to="/register">Regístrate aquí</router-link>
      </p>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue';
import { useRouter } from 'vue-router';
import { useAuthStore } from '@/stores/auth.store';

const router = useRouter();
const authStore = useAuthStore();

const credentials = ref({
  email: '',
  password: '',
});

async function handleLogin() {
  try {
    await authStore.login(credentials.value);
    router.push('/dashboard');
  } catch (error) {
    console.error('Error al iniciar sesión:', error);
  }
}

function handleGoogleLogin() {
  // Implementar OAuth de Google
  console.log('Google login');
}
</script>
```

---

## Fase 3: Desarrollo Modular

**Duración estimada**: 4-6 semanas
**Prioridad**: ALTA

### Orden de Desarrollo Recomendado

#### Semana 1-2: Módulo de Tours (Core)

**Prioridad**: CRÍTICA - Es la base del sistema

**Tareas**:
1. Crear servicios API para tours
2. Crear store de tours
3. Implementar lista de tours (TourListView)
4. Implementar detalle de tour (TourDetailView)
5. Implementar formulario crear/editar tour
6. Implementar gestión de miembros del tour

**Componentes clave**:
- `TourCard.vue` - Tarjeta de tour en lista
- `TourForm.vue` - Formulario crear/editar
- `TourMemberList.vue` - Lista de miembros
- `AddMemberModal.vue` - Modal para agregar miembros

**Ejemplo de servicio**:
```javascript
// src/api/tours.api.js
import apiClient from './axios-instance';

export const toursApi = {
  // Listar tours
  getTours(params = {}) {
    return apiClient.get('/api/tours/', { params });
  },

  // Obtener tour por UUID
  getTour(uuid) {
    return apiClient.get(`/api/tours/${uuid}/`);
  },

  // Crear tour
  createTour(tourData) {
    return apiClient.post('/api/tours/', tourData);
  },

  // Actualizar tour
  updateTour(uuid, tourData) {
    return apiClient.patch(`/api/tours/${uuid}/`, tourData);
  },

  // Eliminar tour (soft delete)
  deleteTour(uuid) {
    return apiClient.delete(`/api/tours/${uuid}/`);
  },

  // Obtener miembros del tour
  getTourMembers(uuid) {
    return apiClient.get(`/api/tours/${uuid}/members/`);
  },

  // Agregar miembro
  addMember(uuid, memberData) {
    return apiClient.post(`/api/tours/${uuid}/add-member/`, memberData);
  },

  // Estadísticas del tour
  getTourStats(uuid) {
    return apiClient.get(`/api/tours/${uuid}/stats/`);
  },
};
```

#### Semana 2-3: Módulo de Events

**Prioridad**: CRÍTICA

**Tareas**:
1. Crear servicios API para eventos
2. Crear store de eventos
3. Implementar lista de eventos con filtros
4. Implementar detalle de evento
5. Implementar formulario crear/editar evento
6. Implementar gestión de venues
7. Integrar calendario de eventos
8. Implementar gestión de flights (opcional)

**Componentes clave**:
- `EventCalendar.vue` - Calendario de eventos
- `EventCard.vue` - Tarjeta de evento
- `EventForm.vue` - Formulario
- `VenueSelector.vue` - Selector de venue
- `FlightManager.vue` - Gestión de vuelos

**Librerías sugeridas**:
- `@fullcalendar/vue3` - Calendario
- `vue-google-maps` - Mapas para venues

#### Semana 3-4: Módulo de Contacts

**Prioridad**: ALTA

**Tareas**:
1. Crear servicios API para contactos
2. Crear store de contactos
3. Implementar lista de contactos con búsqueda
4. Implementar detalle de contacto
5. Implementar formulario crear/editar contacto
6. Implementar gestión de grupos
7. Implementar favoritos y emergencias

**Componentes clave**:
- `ContactList.vue`
- `ContactCard.vue`
- `ContactForm.vue`
- `ContactGroupManager.vue`
- `ContactQuickActions.vue`

#### Semana 4: Módulo de Notifications

**Prioridad**: MEDIA

**Tareas**:
1. Crear servicios API para notificaciones
2. Crear store de notificaciones
3. Implementar centro de notificaciones
4. Implementar badge de notificaciones no leídas
5. Implementar templates de notificaciones (admin)
6. Polling o WebSocket para tiempo real

**Componentes clave**:
- `NotificationCenter.vue`
- `NotificationBadge.vue`
- `NotificationItem.vue`
- `NotificationPreferences.vue`

#### Semana 5: Módulos Complementarios

**Wallet Passes** (Prioridad: MEDIA)
- Lista de passes
- Generador de passes
- Vista previa de pass
- Estadísticas de descargas/escaneos

**Reports** (Prioridad: MEDIA)
- Lista de reportes
- Generador de reportes
- Vista de reporte
- Programador de reportes

**Messaging** (Prioridad: BAJA - puede ser fase 2)
- Lista de conversaciones
- Vista de conversación
- Chat en tiempo real
- Reacciones y threading

**Settings** (Prioridad: ALTA)
- Preferencias de usuario
- Configuración de tour
- Integraciones
- Feature flags

#### Semana 6: Dashboard

**Prioridad**: ALTA

**Tareas**:
1. Diseñar layout del dashboard
2. Implementar widgets de estadísticas
3. Implementar próximos eventos
4. Implementar actividad reciente
5. Implementar gráficas con Chart.js o similar

**Componentes**:
- `DashboardWidget.vue`
- `StatsCard.vue`
- `RecentActivity.vue`
- `UpcomingEvents.vue`
- `QuickActions.vue`

---

## Fase 4: Integración Avanzada

**Duración estimada**: 2-3 semanas

### 4.1 WebSocket para Tiempo Real

**Implementar**:
- Notificaciones en tiempo real
- Typing indicators en messaging
- Actualizaciones de eventos
- Presencia de usuarios

**Tecnología**: Django Channels + Socket.io o nativo WebSocket

```javascript
// src/utils/websocket.js
class WebSocketService {
  constructor() {
    this.socket = null;
    this.listeners = new Map();
  }

  connect(token) {
    const wsUrl = `ws://127.0.0.1:8000/ws/?token=${token}`;
    this.socket = new WebSocket(wsUrl);

    this.socket.onopen = () => {
      console.log('WebSocket conectado');
    };

    this.socket.onmessage = (event) => {
      const data = JSON.parse(event.data);
      this.handleMessage(data);
    };

    this.socket.onerror = (error) => {
      console.error('WebSocket error:', error);
    };

    this.socket.onclose = () => {
      console.log('WebSocket desconectado');
      // Reconectar después de 3 segundos
      setTimeout(() => this.connect(token), 3000);
    };
  }

  handleMessage(data) {
    const listeners = this.listeners.get(data.type) || [];
    listeners.forEach(callback => callback(data.payload));
  }

  on(eventType, callback) {
    if (!this.listeners.has(eventType)) {
      this.listeners.set(eventType, []);
    }
    this.listeners.get(eventType).push(callback);
  }

  emit(eventType, payload) {
    if (this.socket?.readyState === WebSocket.OPEN) {
      this.socket.send(JSON.stringify({ type: eventType, payload }));
    }
  }

  disconnect() {
    this.socket?.close();
  }
}

export default new WebSocketService();
```

### 4.2 Optimización de Rendimiento

**Implementar**:
- Lazy loading de rutas
- Virtualización de listas largas (`vue-virtual-scroller`)
- Caché de datos con TTL
- Debounce en búsquedas
- Prefetch de datos relacionados

### 4.3 Manejo de Errores Global

```javascript
// src/utils/error-handler.js
import { useToast } from '@/composables/useToast';

export function setupErrorHandler(app) {
  app.config.errorHandler = (err, instance, info) => {
    console.error('Error global:', err, info);

    const toast = useToast();

    if (err.response) {
      // Error de API
      const status = err.response.status;
      const message = err.response.data?.message || 'Error en el servidor';

      if (status === 401) {
        toast.error('Sesión expirada. Por favor inicia sesión nuevamente.');
      } else if (status === 403) {
        toast.error('No tienes permisos para realizar esta acción.');
      } else if (status === 404) {
        toast.error('Recurso no encontrado.');
      } else {
        toast.error(message);
      }
    } else if (err.request) {
      // Error de red
      toast.error('Error de conexión. Verifica tu internet.');
    } else {
      // Error de código
      toast.error('Ocurrió un error inesperado.');
    }
  };
}
```

### 4.4 Internacionalización (i18n)

```bash
npm install vue-i18n@9
```

```javascript
// src/i18n/index.js
import { createI18n } from 'vue-i18n';
import es from './locales/es.json';
import en from './locales/en.json';
import pt from './locales/pt.json';

export default createI18n({
  legacy: false,
  locale: 'es',
  fallbackLocale: 'en',
  messages: {
    es,
    en,
    pt,
  },
});
```

### 4.5 PWA (Progressive Web App)

```bash
npm install -D vite-plugin-pwa
```

**Implementar**:
- Service Worker para caché offline
- Manifest.json
- Instalación como app
- Notificaciones push

---

## Fase 5: Testing y Optimización

**Duración estimada**: 2 semanas

### 5.1 Testing Unitario

```bash
npm install -D vitest @vue/test-utils
```

**Cobertura mínima**: 70%

**Priorizar tests de**:
- Stores (lógica de negocio)
- Composables
- Utilidades
- Componentes críticos

### 5.2 Testing E2E

```bash
npm install -D cypress
# O
npm install -D playwright
```

**Flujos críticos a testear**:
- Login/logout
- Crear tour
- Crear evento
- Agregar contacto
- Enviar notificación

### 5.3 Auditoría de Rendimiento

**Herramientas**:
- Lighthouse
- Vue DevTools Performance
- Bundle analyzer

**Métricas objetivo**:
- First Contentful Paint: < 1.5s
- Time to Interactive: < 3.5s
- Largest Contentful Paint: < 2.5s
- Bundle size: < 500KB (gzipped)

### 5.4 Accesibilidad (a11y)

**Implementar**:
- ARIA labels
- Navegación por teclado
- Contraste adecuado
- Screen reader support

**Herramientas**:
- `eslint-plugin-vuejs-accessibility`
- `@axe-core/vue`

---

## Fase 6: Deployment

**Duración estimada**: 1 semana

### 6.1 Backend en Producción

**Opciones de hosting**:
1. **Railway** (recomendado para MVP)
   - Fácil deployment
   - MySQL incluido
   - $5-20/mes

2. **DigitalOcean App Platform**
   - Más control
   - $12-30/mes

3. **AWS / GCP** (para escalabilidad)
   - Más complejo
   - Costo variable

**Configurar**:
- Variables de entorno de producción
- Configurar HTTPS
- Configurar dominio
- Configurar S3 para media files
- Configurar Redis para caché

### 6.2 Frontend en Producción

**Opciones de hosting**:
1. **Vercel** (recomendado)
   - Deploy automático desde Git
   - CDN global
   - Gratis para proyectos pequeños

2. **Netlify**
   - Similar a Vercel
   - Buena integración con Vue

3. **Cloudflare Pages**
   - CDN de Cloudflare
   - Gratis

**Build para producción**:
```bash
npm run build
```

**Configurar**:
- Variables de entorno de producción
- Dominio personalizado
- Certificado SSL (automático)
- Redirects y rewrites

### 6.3 CI/CD

**GitHub Actions** (ejemplo):

```yaml
# .github/workflows/deploy.yml
name: Deploy

on:
  push:
    branches: [main]

jobs:
  deploy-frontend:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - uses: actions/setup-node@v2
        with:
          node-version: '18'
      - run: cd frontend && npm ci
      - run: cd frontend && npm run build
      - run: cd frontend && npm run test
      # Deploy a Vercel/Netlify

  deploy-backend:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - uses: actions/setup-python@v2
        with:
          python-version: '3.9'
      - run: cd backend && pip install -r requirements/production.txt
      - run: cd backend && python manage.py test
      # Deploy a Railway/DigitalOcean
```

---

## Recursos y Referencias

### Documentación Oficial
- [Vue 3 Docs](https://vuejs.org/)
- [Vue Router](https://router.vuejs.org/)
- [Pinia](https://pinia.vuejs.org/)
- [Vite](https://vitejs.dev/)
- [Django REST Framework](https://www.django-rest-framework.org/)

### UI Frameworks
- [PrimeVue](https://primevue.org/)
- [Vuetify](https://vuetifyjs.com/)
- [Element Plus](https://element-plus.org/)
- [Naive UI](https://www.naiveui.com/)

### Herramientas Útiles
- [VueUse](https://vueuse.org/) - Composables útiles
- [Chart.js](https://www.chartjs.org/) - Gráficas
- [FullCalendar](https://fullcalendar.io/) - Calendario
- [Day.js](https://day.js.org/) - Manejo de fechas
- [VeeValidate](https://vee-validate.logaretm.com/) - Validación

### Ejemplos y Templates
- [Vue 3 Admin Templates](https://github.com/topics/vue3-admin)
- [Vue Enterprise Boilerplate](https://github.com/chrisvfritz/vue-enterprise-boilerplate)

---

## Métricas de Éxito

### KPIs Técnicos
- ✅ 100% de endpoints integrados
- ✅ > 70% cobertura de tests
- ✅ < 3s tiempo de carga inicial
- ✅ 0 errores críticos en producción
- ✅ 95% uptime

### KPIs de Usuario
- ✅ Login < 2s
- ✅ Navegación fluida (60 FPS)
- ✅ Compatibilidad con Chrome, Firefox, Safari
- ✅ Responsive (móvil, tablet, desktop)

---

## Notas Adicionales

### Consideraciones de Seguridad
- ✅ Validación de inputs en frontend y backend
- ✅ Sanitización de HTML (XSS prevention)
- ✅ CSRF tokens en formularios
- ✅ Rate limiting en APIs
- ✅ Encriptación de datos sensibles

### Buenas Prácticas
- ✅ Commits semánticos (Conventional Commits)
- ✅ Code reviews obligatorios
- ✅ Documentar componentes complejos
- ✅ Mantener dependencias actualizadas
- ✅ Monitoreo de errores (Sentry)

---

**Última actualización**: 13 de enero de 2026
**Versión del documento**: 1.0
