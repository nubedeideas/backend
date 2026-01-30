# 🚀 Guía de Inicio - Integración Frontend

## 📚 ¿Por dónde empezar?

¡Bienvenido al proyecto Giras! Tienes 4 documentos principales para guiarte en el desarrollo del frontend:

---

## 📖 Documentos Disponibles

### 1️⃣ **PLAN_INTEGRACION_FRONTEND.md** (28KB) ⭐ EMPEZAR AQUÍ
> **Plan completo de 6 fases con toda la estrategia**

**Cuándo leerlo**: AHORA - Es tu hoja de ruta completa

**Contiene**:
- ✅ Fase 0: Preparación del Backend (COMPLETADA)
- ⏳ Fase 1: Configuración del Proyecto Frontend (2-3 días)
- ⏳ Fase 2: Autenticación e Integración Base (3-5 días)
- ⏳ Fase 3: Desarrollo Modular (4-6 semanas)
- ⏳ Fase 4: Integración Avanzada (2-3 semanas)
- ⏳ Fase 5: Testing y Optimización (2 semanas)
- ⏳ Fase 6: Deployment (1 semana)

**Lee esto primero para entender la estrategia completa.**

---

### 2️⃣ **CHECKLIST_DESARROLLO.md** (14KB) ⭐ USAR DURANTE TODO EL DESARROLLO
> **Checklist ejecutable con más de 200 tareas**

**Cuándo usarlo**: Durante todo el desarrollo - marca cada tarea cuando la completes

**Contiene**:
- ✅ Tareas paso a paso
- ✅ Comandos específicos para ejecutar
- ✅ Tests para cada funcionalidad
- ✅ Métricas de éxito

**Abre este documento y ve marcando cada checkbox conforme avanzas.**

---

### 3️⃣ **API_ENDPOINTS.md** (10KB) ⭐ REFERENCIA RÁPIDA
> **Documentación de todos los endpoints del backend**

**Cuándo usarlo**: Cuando necesites saber cómo llamar a un endpoint específico

**Contiene**:
- 🔐 Auth endpoints (login, register, refresh)
- 🎸 Tours endpoints (CRUD + stats)
- 📅 Events endpoints (CRUD + calendar)
- 👥 Contacts endpoints (CRUD + favorites)
- 🔔 Notifications endpoints
- 🎫 Wallet Passes endpoints
- 📊 Reports endpoints
- 💬 Messaging endpoints
- ⚙️ Settings endpoints

**Ten este documento abierto en una pestaña para consulta rápida.**

---

### 4️⃣ **FRONTEND_CODE_EXAMPLES.md** (22KB) ⭐ COPIAR Y PEGAR
> **Código listo para usar en el proyecto Vue**

**Cuándo usarlo**: Cuando estés implementando un componente o servicio

**Contiene**:
- 📦 Configuración de package.json y vite.config.js
- 🔧 Axios instance con interceptores
- 🔐 Auth Store completo (Pinia)
- 🎸 Tours Store completo (Pinia)
- 🛣️ Router con guards
- 🎨 Componentes: LoadingSpinner, ErrorMessage
- 🏗️ Composables: useToast, useApi
- 📱 Vista completa de Login

**Copia y pega el código, ajusta según tus necesidades.**

---

## 🏁 Inicio Rápido (15 minutos)

### Paso 1: Verificar Backend (2 min)

```bash
cd /Users/nubedeideas/Documents/dev/giras/backend
source venv/bin/activate
python manage.py runserver

# Debe estar corriendo en http://127.0.0.1:8000
```

### Paso 2: Crear Proyecto Frontend (5 min)

```bash
cd /Users/nubedeideas/Documents/dev/giras/
npm create vite@latest frontend -- --template vue
cd frontend
npm install
```

### Paso 3: Instalar Dependencias Básicas (3 min)

```bash
npm install vue-router@4 pinia axios dayjs
npm install primevue primeicons  # UI framework
```

### Paso 4: Configurar Variables de Entorno (1 min)

```bash
# Crear archivo .env.development
echo "VITE_API_BASE_URL=http://127.0.0.1:8000" > .env.development
```

### Paso 5: Copiar Configuración Base (3 min)

1. Copia `vite.config.js` desde **FRONTEND_CODE_EXAMPLES.md**
2. Crea carpeta `src/api/`
3. Copia `axios-instance.js` desde **FRONTEND_CODE_EXAMPLES.md**

### Paso 6: Iniciar Dev Server (1 min)

```bash
npm run dev

# Debe abrir en http://localhost:5173
```

**¡Listo! Ya tienes el proyecto base funcionando.**

---

## 📋 Plan de Desarrollo Recomendado

### Semana 1: Setup + Autenticación
1. Leer **PLAN_INTEGRACION_FRONTEND.md** (Fases 0-2)
2. Seguir **CHECKLIST_DESARROLLO.md** (Fase 0-2)
3. Implementar Login/Register
4. **Meta**: Login funcional con el backend

### Semana 2-3: Módulo de Tours
1. Leer Fase 3 del plan
2. Seguir checklist Fase 3A
3. Implementar CRUD de Tours
4. **Meta**: Gestión completa de tours

### Semana 4-5: Módulo de Events
1. Seguir checklist Fase 3B
2. Implementar CRUD de Events
3. Integrar con Tours
4. **Meta**: Calendario de eventos funcional

### Semana 6: Dashboard + Contacts
1. Seguir checklist Fase 3C y 3E
2. Implementar Dashboard
3. Implementar Contacts
4. **Meta**: Dashboard con estadísticas en tiempo real

### Semanas 7-8: Refinamiento + Otros Módulos
1. Notifications
2. UI/UX polish
3. Responsive design
4. **Meta**: App funcional completa

### Semanas 9-10: Testing + Deploy
1. Unit tests
2. E2E tests
3. Deploy a producción
4. **Meta**: App en producción

---

## 🆘 Recursos de Ayuda

### Backend ya está listo con:
- ✅ Django 4.2.11 + DRF 3.14.0
- ✅ Base de datos MySQL configurada
- ✅ Todas las migraciones aplicadas
- ✅ 9 módulos completos:
  - Authentication
  - Tours
  - Events
  - Contacts
  - Notifications
  - Wallet Passes
  - Reports
  - Messaging
  - Settings

### Endpoints disponibles:
- 🔐 `/api/auth/` - Autenticación
- 🎸 `/api/tours/` - Tours
- 📅 `/api/events/` - Eventos
- 👥 `/api/contacts/` - Contactos
- 🔔 `/api/notifications/` - Notificaciones
- Y más... (ver API_ENDPOINTS.md)

### Para probar endpoints:
```bash
# Login
curl -X POST http://127.0.0.1:8000/api/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@test.com","password":"admin123"}'

# Listar tours (con token)
curl http://127.0.0.1:8000/api/tours/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

---

## 💡 Consejos

### ✅ DO (Hacer)
- Lee el plan completo antes de empezar
- Sigue el orden sugerido de desarrollo
- Haz commits frecuentes
- Prueba cada funcionalidad antes de continuar
- Consulta API_ENDPOINTS.md constantemente

### ❌ DON'T (No hacer)
- No intentes hacer todo a la vez
- No te saltes la autenticación
- No ignores los estados de loading/error
- No olvides el responsive design
- No dejes tests para el final

---

## 📞 Siguiente Paso

**👉 Abre ahora: `PLAN_INTEGRACION_FRONTEND.md`**

Lee las Fases 0, 1 y 2 completamente antes de escribir código.

---

## 🎯 Objetivo Final

Una aplicación Vue 3 moderna, responsive y completa que permita a Tour Managers:

- 🎸 Gestionar tours y equipos
- 📅 Programar y organizar eventos
- 👥 Administrar contactos
- 🔔 Recibir notificaciones en tiempo real
- 🎫 Generar pases digitales
- 📊 Ver reportes y estadísticas
- 💬 Comunicarse con el equipo
- ⚙️ Personalizar configuraciones

**¡Buena suerte con el desarrollo!** 🚀

---

**Última actualización**: 13 de enero de 2026
