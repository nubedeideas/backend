# Autenticación con Telegram

**Última actualización:** Enero 2026

---

## 📋 Tabla de Contenidos

- [Introducción](#introducción)
- [Cómo Funciona](#cómo-funciona)
- [Configuración](#configuración)
- [Integración Frontend](#integración-frontend)
- [API Reference](#api-reference)
- [Seguridad](#seguridad)
- [Ejemplos](#ejemplos)
- [Troubleshooting](#troubleshooting)

---

## 🎯 Introducción

Giras implementa autenticación con Telegram usando el **Telegram Login Widget**, permitiendo a los usuarios autenticarse sin contraseñas usando su cuenta de Telegram.

### Ventajas

- ✅ **Sin contraseñas**: Los usuarios no necesitan recordar contraseñas
- ✅ **Verificación instantánea**: Telegram ya verificó la identidad del usuario
- ✅ **UX fluida**: Login en un solo clic desde la app de Telegram
- ✅ **Seguridad**: Verificación criptográfica (HMAC-SHA256)
- ✅ **Universal**: Funciona en web, móvil y desktop

### Limitaciones

- ⚠️ Requiere que el usuario tenga Telegram instalado
- ⚠️ El usuario necesita un bot de Telegram configurado
- ⚠️ No proporciona email real del usuario (se genera email temporal)

---

## 🔐 Cómo Funciona

### Flujo de Autenticación

```mermaid
sequenceDiagram
    participant U as Usuario
    participant F as Frontend
    participant T as Telegram
    participant B as Backend Giras
    participant DB as Database

    U->>F: Click en "Login con Telegram"
    F->>T: Abre Telegram Login Widget
    T->>U: ¿Autorizar acceso?
    U->>T: Sí, autorizar
    T->>F: Retorna datos + hash
    F->>B: POST /api/auth/telegram/
    B->>B: Verificar hash (HMAC-SHA256)
    B->>DB: Buscar/Crear usuario
    B->>F: Retorna JWT tokens
    F->>F: Guarda tokens
    F->>U: Redirige a dashboard
```

### Verificación de Datos

Giras implementa el algoritmo oficial de Telegram para verificar la autenticidad de los datos:

1. **Recibir datos** del Telegram Login Widget:
   ```json
   {
     "id": 123456789,
     "first_name": "John",
     "last_name": "Doe",
     "username": "johndoe",
     "photo_url": "https://...",
     "auth_date": 1234567890,
     "hash": "abc123..."
   }
   ```

2. **Crear `data_check_string`**: Ordenar todos los campos alfabéticamente (excepto `hash`) y unir con `\n`:
   ```
   auth_date=1234567890
   first_name=John
   id=123456789
   last_name=Doe
   username=johndoe
   ```

3. **Calcular `secret_key`**: `SHA256(bot_token)`

4. **Calcular hash**: `HMAC-SHA256(data_check_string, secret_key)`

5. **Comparar** el hash calculado con el hash recibido

Si coinciden, los datos son auténticos y provienen de Telegram.

### Creación de Usuarios

Al autenticar con Telegram, pueden ocurrir 3 escenarios:

#### Escenario 1: Usuario Nuevo
```python
# No existe usuario con telegram_id
# Crear nuevo usuario con email temporal
email = "johndoe@telegram.giras.app"
user = User.objects.create(
    email=email,
    telegram_id=123456789,
    telegram_username="johndoe",
    first_name="John",
    last_name="Doe",
    is_verified=True
)
```

#### Escenario 2: Usuario Existente con Telegram
```python
# Ya existe usuario con telegram_id
user = User.objects.get(telegram_id=123456789)
# Actualizar datos si cambiaron
user.telegram_username = "new_username"
user.save()
```

#### Escenario 3: Usuario Existente sin Telegram
```python
# Existe usuario con el email generado, pero sin telegram_id
user = User.objects.get(email="johndoe@telegram.giras.app")
# Vincular Telegram al usuario existente
user.telegram_id = 123456789
user.telegram_username = "johndoe"
user.save()
```

### Generación de Email

Como Telegram no proporciona el email del usuario, Giras genera emails temporales:

**Con username:**
```
johndoe@telegram.giras.app
```

**Sin username:**
```
telegram_123456789@giras.app
```

**Si ya existe, añadir contador:**
```
johndoe1@telegram.giras.app
johndoe2@telegram.giras.app
...
```

---

## ⚙️ Configuración

### 1. Crear Bot de Telegram

1. Abre Telegram y busca [@BotFather](https://t.me/botfather)

2. Crea un nuevo bot:
   ```
   /newbot
   ```

3. Sigue las instrucciones y guarda el **bot token**:
   ```
   123456789:ABCdefGHIjklMNOpqrsTUVwxyz
   ```

4. Configura el dominio del bot:
   ```
   /setdomain
   # Selecciona tu bot
   # Ingresa: giras.app (o tu dominio)
   ```

### 2. Configurar Backend

Añade el bot token a tu configuración:

**`.env`:**
```bash
TELEGRAM_BOT_TOKEN=123456789:ABCdefGHIjklMNOpqrsTUVwxyz
```

**`config/settings/base.py`:**
```python
# Telegram
TELEGRAM_BOT_TOKEN = os.environ.get('TELEGRAM_BOT_TOKEN')
```

### 3. Verificar Configuración

```bash
# Debe retornar el token
python manage.py shell
>>> from django.conf import settings
>>> settings.TELEGRAM_BOT_TOKEN
'123456789:ABCdefGHIjklMNOpqrsTUVwxyz'
```

---

## 🌐 Integración Frontend

### Opción 1: Telegram Login Widget (Recomendado)

Añade el widget oficial de Telegram a tu página de login:

```html
<!DOCTYPE html>
<html>
<head>
    <title>Login - Giras</title>
</head>
<body>
    <h1>Iniciar Sesión</h1>

    <!-- Telegram Login Widget -->
    <script
        async
        src="https://telegram.org/js/telegram-widget.js?22"
        data-telegram-login="YOUR_BOT_USERNAME"
        data-size="large"
        data-radius="10"
        data-onauth="onTelegramAuth(user)"
        data-request-access="write">
    </script>

    <script>
        async function onTelegramAuth(user) {
            // user contiene: id, first_name, last_name, username, photo_url, auth_date, hash
            console.log('Telegram data:', user);

            try {
                // Enviar a backend
                const response = await fetch('https://api.giras.app/auth/telegram/', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify(user)
                });

                const data = await response.json();

                if (response.ok) {
                    // Guardar tokens
                    localStorage.setItem('access_token', data.access_token);
                    localStorage.setItem('refresh_token', data.refresh_token);

                    // Redirigir a dashboard
                    window.location.href = '/dashboard';
                } else {
                    console.error('Login failed:', data.error);
                    alert('Error al iniciar sesión: ' + data.error);
                }
            } catch (error) {
                console.error('Error:', error);
                alert('Error de conexión');
            }
        }
    </script>
</body>
</html>
```

**Personalización del Widget:**

```html
<script
    async
    src="https://telegram.org/js/telegram-widget.js?22"
    data-telegram-login="YOUR_BOT_USERNAME"
    data-size="large"           <!-- small, medium, large -->
    data-radius="10"            <!-- Radio de bordes (0-20) -->
    data-userpic="true"         <!-- Mostrar foto de perfil -->
    data-lang="es"              <!-- Idioma: es, en, ru, etc. -->
    data-onauth="onTelegramAuth(user)">
</script>
```

### Opción 2: React Integration

```tsx
// TelegramLoginButton.tsx
import React, { useEffect } from 'react';
import { useNavigate } from 'react-router-dom';

interface TelegramUser {
  id: number;
  first_name: string;
  last_name?: string;
  username?: string;
  photo_url?: string;
  auth_date: number;
  hash: string;
}

interface TelegramLoginButtonProps {
  botUsername: string;
  onAuth: (data: TelegramUser) => void;
}

const TelegramLoginButton: React.FC<TelegramLoginButtonProps> = ({
  botUsername,
  onAuth
}) => {
  useEffect(() => {
    // Definir callback global
    (window as any).onTelegramAuth = (user: TelegramUser) => {
      onAuth(user);
    };

    // Cargar script del widget
    const script = document.createElement('script');
    script.src = 'https://telegram.org/js/telegram-widget.js?22';
    script.setAttribute('data-telegram-login', botUsername);
    script.setAttribute('data-size', 'large');
    script.setAttribute('data-radius', '10');
    script.setAttribute('data-onauth', 'onTelegramAuth(user)');
    script.setAttribute('data-request-access', 'write');
    script.async = true;

    document.getElementById('telegram-login')?.appendChild(script);

    return () => {
      delete (window as any).onTelegramAuth;
    };
  }, [botUsername, onAuth]);

  return <div id="telegram-login"></div>;
};

// Uso en componente de Login
const LoginPage: React.FC = () => {
  const navigate = useNavigate();

  const handleTelegramAuth = async (user: TelegramUser) => {
    try {
      const response = await fetch('https://api.giras.app/auth/telegram/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(user),
      });

      const data = await response.json();

      if (response.ok) {
        localStorage.setItem('access_token', data.access_token);
        localStorage.setItem('refresh_token', data.refresh_token);
        navigate('/dashboard');
      } else {
        alert('Error: ' + data.error);
      }
    } catch (error) {
      console.error('Error:', error);
      alert('Error de conexión');
    }
  };

  return (
    <div>
      <h1>Iniciar Sesión</h1>
      <TelegramLoginButton
        botUsername="YOUR_BOT_USERNAME"
        onAuth={handleTelegramAuth}
      />
    </div>
  );
};

export default LoginPage;
```

### Opción 3: Vue.js Integration

```vue
<!-- TelegramLogin.vue -->
<template>
  <div>
    <h1>Iniciar Sesión</h1>
    <div ref="telegramContainer"></div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue';
import { useRouter } from 'vue-router';

const router = useRouter();
const telegramContainer = ref<HTMLDivElement>();

interface TelegramUser {
  id: number;
  first_name: string;
  last_name?: string;
  username?: string;
  photo_url?: string;
  auth_date: number;
  hash: string;
}

const onTelegramAuth = async (user: TelegramUser) => {
  try {
    const response = await fetch('https://api.giras.app/auth/telegram/', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(user),
    });

    const data = await response.json();

    if (response.ok) {
      localStorage.setItem('access_token', data.access_token);
      localStorage.setItem('refresh_token', data.refresh_token);
      router.push('/dashboard');
    } else {
      alert('Error: ' + data.error);
    }
  } catch (error) {
    console.error('Error:', error);
    alert('Error de conexión');
  }
};

onMounted(() => {
  // Definir callback global
  (window as any).onTelegramAuth = onTelegramAuth;

  // Cargar script del widget
  const script = document.createElement('script');
  script.src = 'https://telegram.org/js/telegram-widget.js?22';
  script.setAttribute('data-telegram-login', 'YOUR_BOT_USERNAME');
  script.setAttribute('data-size', 'large');
  script.setAttribute('data-radius', '10');
  script.setAttribute('data-onauth', 'onTelegramAuth(user)');
  script.async = true;

  telegramContainer.value?.appendChild(script);
});
</script>
```

---

## 📚 API Reference

### POST /api/auth/telegram/

Autentica un usuario con datos del Telegram Login Widget.

**Request:**

```http
POST /api/auth/telegram/
Content-Type: application/json

{
  "id": 123456789,
  "first_name": "John",
  "last_name": "Doe",
  "username": "johndoe",
  "photo_url": "https://t.me/i/userpic/320/johndoe.jpg",
  "auth_date": 1704067200,
  "hash": "abc123def456..."
}
```

**Campos:**

| Campo | Tipo | Requerido | Descripción |
|-------|------|-----------|-------------|
| `id` | `integer` | ✅ | Telegram user ID |
| `first_name` | `string` | ✅ | Nombre del usuario |
| `last_name` | `string` | ❌ | Apellido del usuario |
| `username` | `string` | ❌ | Username de Telegram |
| `photo_url` | `string` | ❌ | URL de foto de perfil |
| `auth_date` | `integer` | ✅ | Unix timestamp (max 24h antigüedad) |
| `hash` | `string` | ✅ | Hash de verificación (HMAC-SHA256) |

**Response Success (200 OK):**

```json
{
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "refresh_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "expires_in": 3600,
  "user": {
    "uuid": "123e4567-e89b-12d3-a456-426614174000",
    "email": "johndoe@telegram.giras.app",
    "first_name": "John",
    "last_name": "Doe",
    "telegram_id": 123456789,
    "telegram_username": "johndoe",
    "is_verified": true,
    "full_name": "John Doe"
  }
}
```

**Response Error (400 Bad Request):**

```json
{
  "error": "Datos de Telegram inválidos"
}
```

**Response Error (400 Bad Request - Expirado):**

```json
{
  "auth_date": [
    "Los datos de autenticación han expirado. Por favor, intenta nuevamente."
  ]
}
```

**Response Error (500 Internal Server Error):**

```json
{
  "error": "Error al procesar la autenticación con Telegram"
}
```

### Usar el Access Token

Una vez obtenido el `access_token`, úsalo en las peticiones autenticadas:

```http
GET /api/auth/me/
Authorization: Bearer eyJ0eXAiOiJKV1QiLCJhbGc...
```

---

## 🔒 Seguridad

### Verificación de Hash

Giras implementa el algoritmo oficial de Telegram para verificar que los datos no fueron manipulados:

```python
# apps/authentication/services/telegram_auth.py
def verify_telegram_data(self, auth_data):
    # 1. Crear data_check_string
    data_check_arr = []
    for key in sorted(auth_data.keys()):
        if key != 'hash':
            data_check_arr.append(f"{key}={auth_data[key]}")

    data_check_string = '\n'.join(data_check_arr)

    # 2. Calcular secret_key = SHA256(bot_token)
    secret_key = hashlib.sha256(self.bot_token.encode()).digest()

    # 3. Calcular hash = HMAC-SHA256(data_check_string, secret_key)
    calculated_hash = hmac.new(
        secret_key,
        data_check_string.encode(),
        hashlib.sha256
    ).hexdigest()

    # 4. Comparar hashes (timing-safe)
    return hmac.compare_digest(calculated_hash, received_hash)
```

### Validación de Timestamp

Los datos deben ser recientes (menos de 24 horas):

```python
# apps/authentication/serializers.py
def validate_auth_date(self, value):
    current_timestamp = int(time.time())
    max_age = 86400  # 24 horas

    if current_timestamp - value > max_age:
        raise serializers.ValidationError(
            'Los datos de autenticación han expirado.'
        )

    return value
```

### Protección del Bot Token

**✅ DO:**
- Guardar `TELEGRAM_BOT_TOKEN` en variables de entorno
- Nunca commitear el token en Git
- Usar diferentes bots para dev/staging/production
- Rotar el token si se compromete

**❌ DON'T:**
- Hardcodear el token en el código
- Exponer el token en el frontend
- Compartir el token públicamente
- Usar el mismo token en múltiples proyectos

### Rate Limiting

Para prevenir abuso, considera implementar rate limiting:

```python
# config/settings/base.py
REST_FRAMEWORK = {
    'DEFAULT_THROTTLE_CLASSES': [
        'rest_framework.throttling.AnonRateThrottle',
    ],
    'DEFAULT_THROTTLE_RATES': {
        'anon': '10/minute',  # Máximo 10 intentos de login por minuto
    }
}
```

---

## 💡 Ejemplos

### Ejemplo 1: Login Simple

```javascript
// Frontend: login.js
async function loginWithTelegram(telegramData) {
  const response = await fetch('https://api.giras.app/auth/telegram/', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(telegramData),
  });

  const data = await response.json();

  if (response.ok) {
    // Guardar tokens
    localStorage.setItem('access_token', data.access_token);
    localStorage.setItem('refresh_token', data.refresh_token);

    // Redirigir
    window.location.href = '/dashboard';
  } else {
    alert('Error: ' + data.error);
  }
}
```

### Ejemplo 2: Verificar Usuario Autenticado

```javascript
// Frontend: check-auth.js
async function getCurrentUser() {
  const token = localStorage.getItem('access_token');

  if (!token) {
    window.location.href = '/login';
    return;
  }

  const response = await fetch('https://api.giras.app/auth/me/', {
    headers: {
      'Authorization': `Bearer ${token}`,
    },
  });

  if (response.ok) {
    const user = await response.json();
    console.log('User:', user);
    return user;
  } else {
    // Token inválido o expirado
    localStorage.removeItem('access_token');
    window.location.href = '/login';
  }
}
```

### Ejemplo 3: Refresh Token

```javascript
// Frontend: refresh-token.js
async function refreshAccessToken() {
  const refreshToken = localStorage.getItem('refresh_token');

  if (!refreshToken) {
    window.location.href = '/login';
    return;
  }

  const response = await fetch('https://api.giras.app/auth/token/refresh/', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ refresh: refreshToken }),
  });

  if (response.ok) {
    const data = await response.json();
    localStorage.setItem('access_token', data.access);
    return data.access;
  } else {
    // Refresh token inválido
    localStorage.removeItem('access_token');
    localStorage.removeItem('refresh_token');
    window.location.href = '/login';
  }
}
```

### Ejemplo 4: Desvincular Telegram (Backend)

```python
# views.py
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework import status
from apps.authentication.services import TelegramAuthService

class UserViewSet(BaseViewSet):
    @action(detail=False, methods=['post'])
    def unlink_telegram(self, request):
        """Desvincula la cuenta de Telegram del usuario."""
        try:
            service = TelegramAuthService()
            service.unlink_telegram_account(request.user)

            return Response({
                'message': 'Telegram desvinculado exitosamente'
            }, status=status.HTTP_200_OK)

        except ValueError as e:
            return Response({
                'error': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)
```

---

## 🔧 Troubleshooting

### Error: "Datos de Telegram inválidos"

**Causa:** El hash de verificación no coincide.

**Soluciones:**
1. Verificar que `TELEGRAM_BOT_TOKEN` esté configurado correctamente
2. Asegurar que el bot username sea correcto en el widget
3. Verificar que el dominio esté configurado en BotFather
4. Comprobar que no se modifiquen los datos entre el widget y el backend

### Error: "Los datos de autenticación han expirado"

**Causa:** El `auth_date` tiene más de 24 horas de antigüedad.

**Soluciones:**
1. Verificar que la hora del servidor esté correcta
2. Pedir al usuario que vuelva a autenticarse
3. Sincronizar relojes (NTP)

### Error: "TELEGRAM_BOT_TOKEN no configurado"

**Causa:** La variable de entorno no está definida.

**Soluciones:**
1. Añadir `TELEGRAM_BOT_TOKEN` al archivo `.env`
2. Reiniciar el servidor Django
3. Verificar con `python manage.py shell`:
   ```python
   from django.conf import settings
   print(settings.TELEGRAM_BOT_TOKEN)
   ```

### Error: Widget no se muestra en el frontend

**Causa:** Script no se carga o configuración incorrecta.

**Soluciones:**
1. Verificar que el script se carga correctamente (inspeccionar consola)
2. Comprobar que el bot username sea correcto
3. Verificar que el dominio esté configurado en BotFather
4. Probar en modo incógnito (puede ser un problema de cache)

### Error: "Token inválido" al hacer peticiones autenticadas

**Causa:** El access token expiró o es inválido.

**Soluciones:**
1. Usar el refresh token para obtener un nuevo access token
2. Re-autenticar al usuario si el refresh token también expiró
3. Verificar que el token se esté enviando correctamente en el header

### Usuario tiene email temporal y quiere cambiarlo

**Solución:**

1. Crear endpoint para actualizar email:
```python
@action(detail=False, methods=['post'])
def update_email(self, request):
    """Actualiza el email del usuario."""
    new_email = request.data.get('email')

    # Validar email
    if not new_email:
        return Response({'error': 'Email requerido'},
                       status=status.HTTP_400_BAD_REQUEST)

    # Actualizar usuario
    request.user.email = new_email
    request.user.is_verified = False  # Requiere re-verificación
    request.user.save()

    # TODO: Enviar email de verificación

    return Response({'message': 'Email actualizado'})
```

### Duplicar usuarios con mismo telegram_id

**Causa:** Error en la lógica de búsqueda/creación.

**Prevención:**
- El campo `telegram_id` tiene `unique=True` en el modelo
- Django lanzará `IntegrityError` si se intenta crear un duplicado
- El servicio primero busca por `telegram_id` antes de crear

**Solución si ya ocurrió:**
```python
# Management command: merge_duplicate_telegram_users.py
from django.core.management.base import BaseCommand
from apps.authentication.models import User

class Command(BaseCommand):
    def handle(self, *args, **options):
        # Encontrar duplicados
        duplicates = User.objects.values('telegram_id') \
            .annotate(count=Count('id')) \
            .filter(count__gt=1)

        for dup in duplicates:
            users = User.objects.filter(telegram_id=dup['telegram_id'])
            # Mantener el más antiguo, eliminar el resto
            keep = users.first()
            users.exclude(id=keep.id).delete()
```

---

## 📖 Referencias

- [Telegram Login Widget Documentation](https://core.telegram.org/widgets/login)
- [Telegram Bot API](https://core.telegram.org/bots/api)
- [BotFather Commands](https://core.telegram.org/bots#botfather)
- [HMAC-SHA256 Algorithm](https://en.wikipedia.org/wiki/HMAC)
- [JWT Tokens](https://jwt.io/)

---

## 🚀 Próximos Pasos

Después de implementar Telegram Auth, considera:

1. **Email Verification**: Permitir a usuarios con email temporal añadir un email real
2. **Multiple Auth Methods**: Permitir vincular Google, email, etc. a la misma cuenta
3. **Session Management**: Implementar lista de sesiones activas
4. **2FA**: Añadir autenticación de dos factores opcional
5. **Telegram Bot Integration**: Enviar notificaciones via Telegram

---

**Proyecto:** Giras Backend
**Documentación:** `/docs/TELEGRAM_AUTH.md`
**Mantenido por:** Equipo de Desarrollo
