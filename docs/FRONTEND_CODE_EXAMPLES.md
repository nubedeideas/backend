# Ejemplos de Código Frontend - Giras

> Código listo para copiar y usar en el proyecto Vue

---

## 📦 Configuración Inicial

### package.json (dependencias básicas)

```json
{
  "name": "giras-frontend",
  "version": "1.0.0",
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "vite build",
    "preview": "vite preview",
    "test": "vitest",
    "lint": "eslint . --ext .vue,.js,.jsx,.cjs,.mjs --fix --ignore-path .gitignore"
  },
  "dependencies": {
    "vue": "^3.4.0",
    "vue-router": "^4.2.0",
    "pinia": "^2.1.0",
    "axios": "^1.6.0",
    "dayjs": "^1.11.0",
    "primevue": "^3.50.0",
    "primeicons": "^6.0.0"
  },
  "devDependencies": {
    "@vitejs/plugin-vue": "^5.0.0",
    "vite": "^5.0.0",
    "vitest": "^1.0.0"
  }
}
```

### vite.config.js

```javascript
import { fileURLToPath, URL } from 'node:url';
import { defineConfig } from 'vite';
import vue from '@vitejs/plugin-vue';

export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url))
    }
  },
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
        secure: false,
      },
    },
  },
});
```

---

## 🔧 Configuración de Axios

### src/api/axios-instance.js

```javascript
import axios from 'axios';
import router from '@/router';

const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
    'Accept': 'application/json',
  },
});

// Request interceptor
apiClient.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('access_token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Response interceptor
apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;

    // Token expirado
    if (error.response?.status === 401 && !originalRequest._retry) {
      originalRequest._retry = true;

      try {
        const refreshToken = localStorage.getItem('refresh_token');

        if (!refreshToken) {
          throw new Error('No refresh token');
        }

        const { data } = await axios.post(
          `${import.meta.env.VITE_API_BASE_URL}/api/auth/token/refresh/`,
          { refresh: refreshToken }
        );

        localStorage.setItem('access_token', data.access);

        originalRequest.headers.Authorization = `Bearer ${data.access}`;
        return apiClient(originalRequest);
      } catch (refreshError) {
        localStorage.removeItem('access_token');
        localStorage.removeItem('refresh_token');
        router.push('/login');
        return Promise.reject(refreshError);
      }
    }

    return Promise.reject(error);
  }
);

export default apiClient;
```

---

## 🔐 Auth Store

### src/stores/auth.store.js

```javascript
import { defineStore } from 'pinia';
import { ref, computed } from 'vue';
import apiClient from '@/api/axios-instance';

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

  const userInitials = computed(() => {
    if (!user.value) return '';
    const first = user.value.first_name?.[0] || '';
    const last = user.value.last_name?.[0] || '';
    return (first + last).toUpperCase();
  });

  // Actions
  async function login(credentials) {
    isLoading.value = true;
    error.value = null;

    try {
      const { data } = await apiClient.post('/api/auth/login/', credentials);

      accessToken.value = data.access;
      refreshToken.value = data.refresh;
      user.value = data.user;

      localStorage.setItem('access_token', data.access);
      localStorage.setItem('refresh_token', data.refresh);

      return data;
    } catch (err) {
      error.value = err.response?.data?.detail || 'Error al iniciar sesión';
      throw err;
    } finally {
      isLoading.value = false;
    }
  }

  async function register(userData) {
    isLoading.value = true;
    error.value = null;

    try {
      const { data } = await apiClient.post('/api/auth/register/', userData);
      return data;
    } catch (err) {
      error.value = err.response?.data?.detail || 'Error al registrarse';
      throw err;
    } finally {
      isLoading.value = false;
    }
  }

  async function logout() {
    try {
      await apiClient.post('/api/auth/logout/');
    } catch (err) {
      console.error('Error al cerrar sesión:', err);
    } finally {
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
      const { data } = await apiClient.get('/api/auth/me/');
      user.value = data;
      return data;
    } catch (err) {
      error.value = err.response?.data?.detail;
      throw err;
    } finally {
      isLoading.value = false;
    }
  }

  function clearError() {
    error.value = null;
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
    userInitials,
    // Actions
    login,
    register,
    logout,
    fetchCurrentUser,
    clearError,
  };
});
```

---

## 🎸 Tours Store

### src/stores/tours.store.js

```javascript
import { defineStore } from 'pinia';
import { ref, computed } from 'vue';
import apiClient from '@/api/axios-instance';

export const useToursStore = defineStore('tours', () => {
  // State
  const tours = ref([]);
  const currentTour = ref(null);
  const isLoading = ref(false);
  const error = ref(null);
  const pagination = ref({
    count: 0,
    next: null,
    previous: null,
    page: 1,
    pageSize: 20,
  });

  // Getters
  const activeTours = computed(() =>
    tours.value.filter(tour => tour.status === 'active')
  );

  const upcomingTours = computed(() =>
    tours.value.filter(tour => tour.status === 'planning')
  );

  // Actions
  async function fetchTours(params = {}) {
    isLoading.value = true;
    error.value = null;

    try {
      const { data } = await apiClient.get('/api/tours/', { params });

      tours.value = data.results;
      pagination.value = {
        count: data.count,
        next: data.next,
        previous: data.previous,
        page: params.page || 1,
        pageSize: params.page_size || 20,
      };

      return data;
    } catch (err) {
      error.value = err.response?.data?.detail || 'Error al cargar tours';
      throw err;
    } finally {
      isLoading.value = false;
    }
  }

  async function fetchTour(uuid) {
    isLoading.value = true;
    error.value = null;

    try {
      const { data } = await apiClient.get(`/api/tours/${uuid}/`);
      currentTour.value = data;
      return data;
    } catch (err) {
      error.value = err.response?.data?.detail || 'Error al cargar tour';
      throw err;
    } finally {
      isLoading.value = false;
    }
  }

  async function createTour(tourData) {
    isLoading.value = true;
    error.value = null;

    try {
      const { data } = await apiClient.post('/api/tours/', tourData);
      tours.value.unshift(data);
      return data;
    } catch (err) {
      error.value = err.response?.data?.detail || 'Error al crear tour';
      throw err;
    } finally {
      isLoading.value = false;
    }
  }

  async function updateTour(uuid, tourData) {
    isLoading.value = true;
    error.value = null;

    try {
      const { data } = await apiClient.patch(`/api/tours/${uuid}/`, tourData);

      const index = tours.value.findIndex(t => t.uuid === uuid);
      if (index !== -1) {
        tours.value[index] = data;
      }

      if (currentTour.value?.uuid === uuid) {
        currentTour.value = data;
      }

      return data;
    } catch (err) {
      error.value = err.response?.data?.detail || 'Error al actualizar tour';
      throw err;
    } finally {
      isLoading.value = false;
    }
  }

  async function deleteTour(uuid) {
    isLoading.value = true;
    error.value = null;

    try {
      await apiClient.delete(`/api/tours/${uuid}/`);
      tours.value = tours.value.filter(t => t.uuid !== uuid);

      if (currentTour.value?.uuid === uuid) {
        currentTour.value = null;
      }
    } catch (err) {
      error.value = err.response?.data?.detail || 'Error al eliminar tour';
      throw err;
    } finally {
      isLoading.value = false;
    }
  }

  async function fetchTourStats(uuid) {
    try {
      const { data } = await apiClient.get(`/api/tours/${uuid}/stats/`);
      return data;
    } catch (err) {
      console.error('Error al cargar estadísticas:', err);
      throw err;
    }
  }

  function clearError() {
    error.value = null;
  }

  return {
    // State
    tours,
    currentTour,
    isLoading,
    error,
    pagination,
    // Getters
    activeTours,
    upcomingTours,
    // Actions
    fetchTours,
    fetchTour,
    createTour,
    updateTour,
    deleteTour,
    fetchTourStats,
    clearError,
  };
});
```

---

## 🛣️ Router Configuration

### src/router/index.js

```javascript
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
    meta: { requiresGuest: true, layout: 'auth' },
  },
  {
    path: '/register',
    name: 'Register',
    component: () => import('@/views/auth/RegisterView.vue'),
    meta: { requiresGuest: true, layout: 'auth' },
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
  {
    path: '/tours/create',
    name: 'TourCreate',
    component: () => import('@/views/tours/TourFormView.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/tours/:uuid',
    name: 'TourDetail',
    component: () => import('@/views/tours/TourDetailView.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/tours/:uuid/edit',
    name: 'TourEdit',
    component: () => import('@/views/tours/TourFormView.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/events',
    name: 'Events',
    component: () => import('@/views/events/EventListView.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/contacts',
    name: 'Contacts',
    component: () => import('@/views/contacts/ContactListView.vue'),
    meta: { requiresAuth: true },
  },
  {
    path: '/:pathMatch(.*)*',
    name: 'NotFound',
    component: () => import('@/views/NotFoundView.vue'),
  },
];

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes,
  scrollBehavior(to, from, savedPosition) {
    if (savedPosition) {
      return savedPosition;
    } else {
      return { top: 0 };
    }
  },
});

// Navigation guards
router.beforeEach(async (to, from, next) => {
  const authStore = useAuthStore();

  // Rutas que requieren autenticación
  if (to.meta.requiresAuth && !authStore.isAuthenticated) {
    return next({
      name: 'Login',
      query: { redirect: to.fullPath },
    });
  }

  // Rutas solo para invitados
  if (to.meta.requiresGuest && authStore.isAuthenticated) {
    return next({ name: 'Dashboard' });
  }

  // Cargar usuario si está autenticado pero no tenemos datos
  if (authStore.isAuthenticated && !authStore.user) {
    try {
      await authStore.fetchCurrentUser();
    } catch (error) {
      console.error('Error al cargar usuario:', error);
      await authStore.logout();
      return next({ name: 'Login' });
    }
  }

  next();
});

export default router;
```

---

## 🎨 Componentes Básicos

### src/components/common/LoadingSpinner.vue

```vue
<template>
  <div class="loading-spinner" :class="sizeClass">
    <div class="spinner"></div>
    <p v-if="message" class="message">{{ message }}</p>
  </div>
</template>

<script setup>
import { computed } from 'vue';

const props = defineProps({
  size: {
    type: String,
    default: 'medium',
    validator: (value) => ['small', 'medium', 'large'].includes(value),
  },
  message: {
    type: String,
    default: '',
  },
});

const sizeClass = computed(() => `size-${props.size}`);
</script>

<style scoped>
.loading-spinner {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 2rem;
}

.spinner {
  border: 3px solid #f3f3f3;
  border-top: 3px solid #3498db;
  border-radius: 50%;
  animation: spin 1s linear infinite;
}

.size-small .spinner {
  width: 20px;
  height: 20px;
  border-width: 2px;
}

.size-medium .spinner {
  width: 40px;
  height: 40px;
}

.size-large .spinner {
  width: 60px;
  height: 60px;
  border-width: 4px;
}

.message {
  margin-top: 1rem;
  color: #666;
  font-size: 0.9rem;
}

@keyframes spin {
  0% { transform: rotate(0deg); }
  100% { transform: rotate(360deg); }
}
</style>
```

### src/components/common/ErrorMessage.vue

```vue
<template>
  <div v-if="error" class="error-message" :class="typeClass">
    <i class="pi pi-exclamation-triangle"></i>
    <span>{{ message }}</span>
    <button v-if="dismissible" @click="$emit('dismiss')" class="dismiss-btn">
      <i class="pi pi-times"></i>
    </button>
  </div>
</template>

<script setup>
import { computed } from 'vue';

const props = defineProps({
  error: {
    type: [String, Object],
    default: null,
  },
  type: {
    type: String,
    default: 'error',
    validator: (value) => ['error', 'warning', 'info'].includes(value),
  },
  dismissible: {
    type: Boolean,
    default: true,
  },
});

defineEmits(['dismiss']);

const typeClass = computed(() => `type-${props.type}`);

const message = computed(() => {
  if (!props.error) return '';
  if (typeof props.error === 'string') return props.error;
  return props.error.message || 'Ocurrió un error';
});
</script>

<style scoped>
.error-message {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 1rem;
  border-radius: 8px;
  margin-bottom: 1rem;
  font-size: 0.95rem;
}

.type-error {
  background-color: #fee;
  border: 1px solid #fcc;
  color: #c33;
}

.type-warning {
  background-color: #fffbea;
  border: 1px solid #ffd666;
  color: #996600;
}

.type-info {
  background-color: #e6f7ff;
  border: 1px solid #91d5ff;
  color: #0050b3;
}

.dismiss-btn {
  margin-left: auto;
  background: none;
  border: none;
  cursor: pointer;
  padding: 0.25rem;
  opacity: 0.7;
  transition: opacity 0.2s;
}

.dismiss-btn:hover {
  opacity: 1;
}
</style>
```

---

## 🏗️ Composables

### src/composables/useToast.js

```javascript
import { ref } from 'vue';

const toasts = ref([]);
let toastId = 0;

export function useToast() {
  function addToast(message, type = 'info', duration = 3000) {
    const id = toastId++;
    const toast = { id, message, type, visible: true };

    toasts.value.push(toast);

    if (duration > 0) {
      setTimeout(() => {
        removeToast(id);
      }, duration);
    }

    return id;
  }

  function removeToast(id) {
    const index = toasts.value.findIndex(t => t.id === id);
    if (index !== -1) {
      toasts.value.splice(index, 1);
    }
  }

  function success(message, duration) {
    return addToast(message, 'success', duration);
  }

  function error(message, duration) {
    return addToast(message, 'error', duration);
  }

  function warning(message, duration) {
    return addToast(message, 'warning', duration);
  }

  function info(message, duration) {
    return addToast(message, 'info', duration);
  }

  function clear() {
    toasts.value = [];
  }

  return {
    toasts,
    addToast,
    removeToast,
    success,
    error,
    warning,
    info,
    clear,
  };
}
```

### src/composables/useApi.js

```javascript
import { ref } from 'vue';
import apiClient from '@/api/axios-instance';
import { useToast } from './useToast';

export function useApi() {
  const isLoading = ref(false);
  const error = ref(null);
  const toast = useToast();

  async function request(config, options = {}) {
    isLoading.value = true;
    error.value = null;

    const {
      showSuccessToast = false,
      successMessage = 'Operación exitosa',
      showErrorToast = true,
      errorMessage = null,
    } = options;

    try {
      const response = await apiClient(config);

      if (showSuccessToast) {
        toast.success(successMessage);
      }

      return response.data;
    } catch (err) {
      const message = errorMessage ||
                     err.response?.data?.detail ||
                     'Error al realizar la operación';

      error.value = message;

      if (showErrorToast) {
        toast.error(message);
      }

      throw err;
    } finally {
      isLoading.value = false;
    }
  }

  async function get(url, params = {}, options = {}) {
    return request({ method: 'GET', url, params }, options);
  }

  async function post(url, data = {}, options = {}) {
    return request({ method: 'POST', url, data }, options);
  }

  async function patch(url, data = {}, options = {}) {
    return request({ method: 'PATCH', url, data }, options);
  }

  async function del(url, options = {}) {
    return request({ method: 'DELETE', url }, options);
  }

  function clearError() {
    error.value = null;
  }

  return {
    isLoading,
    error,
    request,
    get,
    post,
    patch,
    del,
    clearError,
  };
}
```

---

## 📱 Vista de Login

### src/views/auth/LoginView.vue

```vue
<template>
  <div class="login-view">
    <div class="login-card">
      <div class="logo">
        <h1>🎸 Giras</h1>
        <p>Sistema de Gestión para Tour Managers</p>
      </div>

      <form @submit.prevent="handleLogin" class="login-form">
        <div class="form-group">
          <label for="email">Email</label>
          <input
            id="email"
            v-model="form.email"
            type="email"
            required
            placeholder="tu@email.com"
            :disabled="authStore.isLoading"
          />
        </div>

        <div class="form-group">
          <label for="password">Contraseña</label>
          <input
            id="password"
            v-model="form.password"
            type="password"
            required
            placeholder="••••••••"
            :disabled="authStore.isLoading"
          />
        </div>

        <ErrorMessage
          v-if="authStore.error"
          :error="authStore.error"
          @dismiss="authStore.clearError()"
        />

        <button
          type="submit"
          class="btn-primary"
          :disabled="authStore.isLoading"
        >
          <LoadingSpinner v-if="authStore.isLoading" size="small" />
          <span v-else>Iniciar Sesión</span>
        </button>
      </form>

      <div class="register-link">
        ¿No tienes cuenta?
        <router-link to="/register">Regístrate aquí</router-link>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue';
import { useRouter } from 'vue-router';
import { useAuthStore } from '@/stores/auth.store';
import LoadingSpinner from '@/components/common/LoadingSpinner.vue';
import ErrorMessage from '@/components/common/ErrorMessage.vue';

const router = useRouter();
const authStore = useAuthStore();

const form = ref({
  email: '',
  password: '',
});

async function handleLogin() {
  try {
    await authStore.login(form.value);

    const redirect = router.currentRoute.value.query.redirect || '/dashboard';
    router.push(redirect);
  } catch (error) {
    console.error('Error en login:', error);
  }
}
</script>

<style scoped>
.login-view {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  padding: 2rem;
}

.login-card {
  background: white;
  border-radius: 16px;
  padding: 3rem;
  width: 100%;
  max-width: 420px;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.3);
}

.logo {
  text-align: center;
  margin-bottom: 2rem;
}

.logo h1 {
  font-size: 2.5rem;
  margin-bottom: 0.5rem;
  color: #333;
}

.logo p {
  color: #666;
  font-size: 0.95rem;
}

.login-form {
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.form-group label {
  font-weight: 600;
  color: #333;
  font-size: 0.9rem;
}

.form-group input {
  padding: 0.75rem 1rem;
  border: 2px solid #e0e0e0;
  border-radius: 8px;
  font-size: 1rem;
  transition: border-color 0.3s;
}

.form-group input:focus {
  outline: none;
  border-color: #667eea;
}

.form-group input:disabled {
  background-color: #f5f5f5;
  cursor: not-allowed;
}

.btn-primary {
  padding: 0.875rem;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border: none;
  border-radius: 8px;
  font-size: 1rem;
  font-weight: 600;
  cursor: pointer;
  transition: transform 0.2s, box-shadow 0.2s;
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 48px;
}

.btn-primary:hover:not(:disabled) {
  transform: translateY(-2px);
  box-shadow: 0 10px 20px rgba(102, 126, 234, 0.4);
}

.btn-primary:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.register-link {
  text-align: center;
  margin-top: 1.5rem;
  color: #666;
  font-size: 0.9rem;
}

.register-link a {
  color: #667eea;
  text-decoration: none;
  font-weight: 600;
}

.register-link a:hover {
  text-decoration: underline;
}
</style>
```

---

**Última actualización**: 13 de enero de 2026

> **Nota**: Estos son ejemplos funcionales listos para usar. Ajusta los estilos según tu diseño y añade más funcionalidades según sea necesario.
