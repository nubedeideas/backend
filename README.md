# 🎸 Giras - Backend API

**Micro SaaS para Tour Managers** - Automatiza la comunicación logística de equipos de 20+ personas en giras musicales.

---

## 📋 Tabla de Contenidos

- [Sobre el Proyecto](#sobre-el-proyecto)
- [Stack Tecnológico](#stack-tecnológico)
- [Arquitectura](#arquitectura)
- [Setup Inicial](#setup-inicial)
- [Comandos Esenciales](#comandos-esenciales)
- [Estructura del Proyecto](#estructura-del-proyecto)
- [Testing](#testing)
- [Documentación](#documentación)

---

## 🎯 Sobre el Proyecto

Giras es una plataforma que centraliza la gestión logística de giras musicales, permitiendo a Tour Managers:

- 📅 Sincronizar eventos con Google Calendar
- 🎫 Generar pases digitales (Apple/Google Wallet)
- 📱 Enviar notificaciones por WhatsApp/Email/SMS
- ✈️ Trackear vuelos en tiempo real
- 📊 Importar/exportar datos desde Excel/Google Sheets
- 🎵 Integración con Spotify para información de artistas
- 📝 Generar reportes automatizados (Night-Off Reports)

---

## 🛠️ Stack Tecnológico

### Backend
- **Framework**: Django 4.2.11 + Django REST Framework 3.14.0
- **Base de Datos**: MySQL 8.0+ (migración futura a PostgreSQL)
- **Cache/Queue**: Redis 7.x + Celery 5.3.4
- **Autenticación**: JWT (djangorestframework-simplejwt)

### APIs Externas
- Google Calendar API
- Google People API
- Google Sheets API
- Spotify API
- Twilio (WhatsApp Business)
- Cirium Flight API
- Telegram Bot API
- Apple/Google Wallet APIs

### Deployment
- **Server**: Gunicorn
- **Storage**: AWS S3
- **Monitoring**: Sentry

---

## 🏗️ Arquitectura

El proyecto está organizado en **10 módulos** independientes:

```
apps/
├── core/                # BaseModel, utilidades compartidas
├── authentication/      # Magic Link + OAuth + Telegram
├── tours/              # Tours + Spotify integration
├── events/             # Eventos + Calendar + Flights
├── contacts/           # Contactos + Google People
├── wallet_passes/      # Apple + Google Wallet
├── notifications/      # WhatsApp + Email + SMS
├── reports/            # Night-Off Reports
├── messaging/          # Mensajería interna
├── analytics/          # Métricas y estadísticas
└── settings/           # Configuración + Billing
```

### Principios de Arquitectura

✅ **UUID en URLs públicas** - `/api/tours/{uuid}/` (nunca `/api/tours/123/`)
✅ **BaseModel para todos los modelos** - Herencia obligatoria
✅ **Soft Delete por defecto** - No eliminaciones físicas
✅ **Queries optimizadas** - `.only()`, `.select_related()`, `.prefetch_related()`
✅ **Testing obligatorio** - Mínimo 80% de coverage
✅ **Documentación en español** - Código y docstrings

---

## 🚀 Setup Inicial

### 1. Requisitos Previos

- Python 3.11+
- MySQL 8.0+ o PostgreSQL 14+
- Redis 7.x
- Virtualenv

### 2. Instalación

```bash
# Clonar el repositorio
cd backend

# Crear entorno virtual
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate   # Windows

# Instalar dependencias
pip install -r requirements/development.txt

# Configurar variables de entorno
cp .env.example .env
# Editar .env con tus credenciales

# Crear base de datos
mysql -u root -p
CREATE DATABASE giras CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
EXIT;

# Aplicar migraciones
python manage.py makemigrations
python manage.py migrate

# Crear superusuario
python manage.py createsuperuser

# Ejecutar servidor de desarrollo
python manage.py runserver
```

### 3. Configurar Redis y Celery

```bash
# Terminal 1: Redis
redis-server

# Terminal 2: Celery Worker
celery -A tasks worker --loglevel=info

# Terminal 3: Celery Beat (tareas programadas)
celery -A tasks beat --loglevel=info
```

---

## ⚙️ Comandos Esenciales

### Desarrollo

```bash
# Ejecutar servidor
python manage.py runserver

# Shell interactivo mejorado
python manage.py shell_plus

# Crear nueva migración
python manage.py makemigrations
python manage.py makemigrations nombre_app

# Aplicar migraciones
python manage.py migrate

# Crear superusuario
python manage.py createsuperuser
```

### Testing

```bash
# Ejecutar todos los tests
pytest

# Tests con coverage
pytest --cov=apps --cov-report=html

# Tests específicos
pytest apps/tours/tests/ -v

# Tests en paralelo
pytest -n auto
```

### Code Quality

```bash
# Linting
flake8 apps/

# Formatear código
black apps/

# Ordenar imports
isort apps/
```

---

## 📁 Estructura del Proyecto

```
backend/
├── config/                 # Configuración Django
│   ├── settings/          # Settings por entorno
│   ├── urls.py            # URLs principales
│   ├── wsgi.py            # WSGI config
│   └── asgi.py            # ASGI config
│
├── apps/                   # Aplicaciones Django
│   ├── core/              # Utilidades compartidas
│   ├── authentication/    # Sistema de auth
│   ├── tours/             # Tours
│   ├── events/            # Eventos
│   ├── contacts/          # Contactos
│   ├── wallet_passes/     # Wallet passes
│   ├── notifications/     # Notificaciones
│   ├── reports/           # Reportes
│   ├── messaging/         # Mensajería
│   ├── analytics/         # Analytics
│   └── settings/          # Settings
│
├── tasks/                  # Celery tasks
├── integrations/           # APIs externas
├── webhooks/              # Webhook endpoints
├── api/                   # API configuration
├── utils/                 # Utilidades globales
├── tests/                 # Tests compartidos
├── requirements/          # Dependencias
└── manage.py              # Script de administración
```

---

## 🧪 Testing

### Ejecutar Tests

```bash
# Todos los tests
pytest

# Con coverage HTML
pytest --cov=apps --cov-report=html
open htmlcov/index.html

# Solo tests rápidos
pytest -m "not slow"

# Solo tests de integración
pytest -m integration
```

### Escribir Tests

```python
import pytest
from apps.tours.models import Tour

@pytest.mark.django_db
class TestTourModel:
    """Tests para el modelo Tour"""

    def test_create_tour(self, user_factory):
        """Test: Crear tour exitosamente"""
        user = user_factory()
        tour = Tour.objects.create(
            owner=user,
            name="World Tour 2024"
        )

        assert tour.uuid is not None
        assert tour.name == "World Tour 2024"
        assert tour.owner == user
```

---

## 📚 Documentación

### Documentación del Código

- **Docstrings en español** en TODAS las funciones y clases
- **Type hints** cuando sea posible
- **Comentarios** para lógica compleja

### API Documentation

- **OpenAPI/Swagger**: `/api/docs/`
- **Browsable API**: `/api/` (solo en development)

### Guías Adicionales

- [BACKEND_AGENT_GUIDE.md](../claude/backend-agent/BACKEND_AGENT_GUIDE.md) - Guía completa del backend
- [DATABASE_DESIGN.md](../claude/backend-agent/DATABASE_DESIGN.md) - Diseño de base de datos
- [NEW_FEATURES_SPECS.md](../claude/backend-agent/NEW_FEATURES_SPECS.md) - Specs de features nuevos

---

## 🔒 Seguridad

### Restricciones CRÍTICAS

❌ **NUNCA exponer IDs secuenciales** - Usar UUID en URLs públicas
❌ **NUNCA hardcodear secrets** - Usar variables de entorno
❌ **NUNCA usar `SELECT *`** - Queries optimizadas siempre
❌ **NUNCA `print()` en producción** - Usar `logging`

### Buenas Prácticas

✅ Validar TODOS los inputs del usuario
✅ Permisos granulares en cada endpoint
✅ Rate limiting activado
✅ HTTPS en producción
✅ CORS configurado correctamente

---

## 🤝 Contribuir

### Antes de hacer commit

```bash
# Ejecutar tests
pytest

# Linting
flake8 apps/
black apps/ --check
isort apps/ --check

# Verificar coverage
pytest --cov=apps --cov-fail-under=80
```

### Convenciones

- **Commits en español**: `git commit -m "Añadir endpoint de tours"`
- **Branches**: `feature/nombre-feature`, `fix/nombre-bug`
- **PRs**: Descripción clara, screenshots si aplica

---

## 📞 Soporte

- **Documentación**: Ver carpeta `/claude/backend-agent/`
- **Issues**: GitHub Issues
- **Email**: dev@giras.app

---

## 📝 Licencia

Privado - Todos los derechos reservados © 2024 Giras

---

## 🎯 Roadmap

### FASE 1: Foundation ✅
- [x] Setup proyecto Django
- [x] Configuración por entornos
- [x] Modelo User personalizado
- [x] BaseModel y core utilities

### FASE 2: Core Features 🚧
- [ ] Autenticación completa (Magic Link + OAuth)
- [ ] Tours CRUD completo
- [ ] Contactos básico
- [ ] APIs REST funcionando

### FASE 3: Integraciones 📋
- [ ] Google Calendar sync
- [ ] Spotify integration
- [ ] WhatsApp notifications
- [ ] Flight tracking

### FASE 4: Advanced Features 🔮
- [ ] Wallet passes
- [ ] Reportes automatizados
- [ ] Analytics dashboard
- [ ] Billing y subscriptions

---

**Desarrollado con ❤️ para Tour Managers**
