# CLAUDE.md - Giras Backend

This file provides guidance for Claude Code when working on this repository.

## Project Overview

Giras is a tour management platform backend built with Django 4.2.11 and Django REST Framework. It manages tours, events, contacts, notifications, accommodations, transportation, and integrations with external services (Spotify, Google).

## Commands

### Development Server
```bash
python manage.py runserver
```

### Database
```bash
python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser
```

### Testing
```bash
pytest                          # Run all tests
pytest apps/tours/              # Run tests for specific app
pytest -v                       # Verbose output
pytest --cov=apps               # With coverage
```

### Code Quality
```bash
flake8 .                        # Linting
black .                         # Code formatting
isort .                         # Import sorting
```

### Celery (Background Tasks)
```bash
celery -A config worker -l info
celery -A config beat -l info   # Scheduled tasks
```

## Architecture

### Tech Stack
- **Framework**: Django 4.2.11 + Django REST Framework
- **Database**: MySQL with utf8mb4 encoding
- **Cache/Queue**: Redis + Celery
- **Auth**: JWT (SimpleJWT)

### Project Structure
```
backend/
├── config/           # Django settings, URLs, WSGI/ASGI, Celery
├── apps/             # Application modules
│   ├── core/         # Base models, serializers, utilities
│   ├── authentication/  # User auth, Google OAuth
│   ├── tours/        # Tour management
│   ├── events/       # Event scheduling
│   ├── contacts/     # Contact management
│   ├── notifications/   # Email/SMS notifications
│   ├── accommodations/  # Lodging management
│   ├── transportation/  # Transport logistics
│   ├── activities/   # Tour activities
│   ├── finances/     # Budget tracking
│   └── integrations/ # External service integrations
└── docs/             # API documentation
```

### BaseModel Pattern
All models inherit from `apps.core.models.BaseModel` which provides:
- `id` (AutoField) - Internal primary key, never exposed in API
- `uuid` (UUIDField) - Public identifier used in all API URLs
- `created_at`, `updated_at` (DateTimeField) - Timestamps
- `is_deleted`, `deleted_at` - Soft delete support

### API Conventions
- **URL Pattern**: `/api/{app}/{resource}/` with UUID identifiers
- **Serializers**: Use `BaseModelSerializer` from `apps.core.serializers`
- **ViewSets**: Use `BaseModelViewSet` with `lookup_field = 'uuid'`
- **Responses**: Standard DRF pagination and error formats

### Key Patterns

**Router Registration Order** (Important):
When using DRF DefaultRouter, register specific routes before empty prefix:
```python
router.register(r'roles', RoleViewSet)      # Specific first
router.register(r'groups', GroupViewSet)    # Specific second
router.register(r'', MainViewSet)           # Empty prefix last
```

**Service Layer**:
Complex business logic goes in `apps/{module}/services/` directory.

**Foreign Keys**:
- Always include `related_name` for reverse lookups
- Use `on_delete=models.CASCADE` for dependent objects
- Use `on_delete=models.SET_NULL, null=True` for optional references

## Code Style

- **Language**: Code in English, documentation/comments in Spanish
- **Docstrings**: Google style docstrings for all public methods
- **Type Hints**: Use typing module for Python 3.9 compatibility (`Optional[X]` not `X | None`)
- **Imports**: Grouped by standard library, third-party, local apps

## Testing

- Use `@pytest.mark.django_db` for database access
- Fixtures in `conftest.py` files
- Factory Boy for model factories
- Test files: `tests/test_*.py` pattern

## Environment Variables

Key settings configured via environment:
- `DEBUG`, `SECRET_KEY`, `ALLOWED_HOSTS`
- `DATABASE_URL` or individual DB settings
- `REDIS_URL` for cache and Celery broker
- `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` for OAuth
- `SPOTIFY_CLIENT_ID`, `SPOTIFY_CLIENT_SECRET` for Spotify integration

## Common Tasks

### Adding a New Model
1. Create model in `apps/{module}/models.py` inheriting from `BaseModel`
2. Add to `apps/{module}/models/__init__.py` exports
3. Create serializers in `apps/{module}/serializers.py`
4. Create viewset in `apps/{module}/views.py`
5. Register routes in `apps/{module}/urls.py`
6. Run `makemigrations` and `migrate`

### Adding an API Endpoint
1. Define serializer for request/response
2. Add action to viewset or create new viewset
3. Register in router or URL patterns
4. Add tests

## Important Files

- `config/settings/base.py` - Base Django settings
- `apps/core/models.py` - BaseModel definition
- `apps/core/serializers.py` - BaseModelSerializer
- `apps/core/permissions.py` - Custom permission classes
- `SCHEMA_MAP.md` - Complete model reference documentation
