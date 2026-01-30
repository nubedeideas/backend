"""
Utilidades y funciones auxiliares para el proyecto Giras.

Funciones helper reutilizables en todo el proyecto.
"""

import uuid
import hashlib
import secrets
from datetime import datetime, timedelta
from typing import Optional, Any, Dict
from django.utils import timezone
from django.core.mail import send_mail
from django.conf import settings
import logging

logger = logging.getLogger(__name__)


# ==================== UUID y IDs ====================

def generate_uuid() -> uuid.UUID:
    """
    Genera un UUID v4 único.

    Returns:
        UUID: UUID único
    """
    return uuid.uuid4()


def generate_short_uuid(length: int = 8) -> str:
    """
    Genera un UUID corto para códigos de invitación, etc.

    Args:
        length: Longitud del código (default: 8)

    Returns:
        str: Código único corto

    Ejemplo:
        >>> generate_short_uuid()
        'a3f9c8d2'
    """
    return secrets.token_urlsafe(length)[:length]


def generate_secure_token(length: int = 32) -> str:
    """
    Genera un token seguro para magic links, API keys, etc.

    Args:
        length: Longitud del token

    Returns:
        str: Token seguro

    Ejemplo:
        >>> generate_secure_token()
        'xK9mP4vR2nQ7wT5jL8hF3bD6sG1cN0yZ'
    """
    return secrets.token_urlsafe(length)


# ==================== Hashing ====================

def hash_string(value: str) -> str:
    """
    Genera un hash SHA256 de un string.

    Args:
        value: String a hashear

    Returns:
        str: Hash hexadecimal

    Ejemplo:
        >>> hash_string('hello@example.com')
        'a665a45920422f9d417e4867efdc4fb8a04a1f3fff1fa07e998e86f7f7a27ae3'
    """
    return hashlib.sha256(value.encode()).hexdigest()


# ==================== Fechas y Tiempo ====================

def get_current_timestamp() -> datetime:
    """
    Retorna el timestamp actual con timezone.

    Returns:
        datetime: Timestamp actual
    """
    return timezone.now()


def is_date_in_past(date: datetime) -> bool:
    """
    Verifica si una fecha es pasada.

    Args:
        date: Fecha a verificar

    Returns:
        bool: True si es fecha pasada
    """
    return date < timezone.now()


def is_date_in_future(date: datetime) -> bool:
    """
    Verifica si una fecha es futura.

    Args:
        date: Fecha a verificar

    Returns:
        bool: True si es fecha futura
    """
    return date > timezone.now()


def add_days(date: datetime, days: int) -> datetime:
    """
    Añade días a una fecha.

    Args:
        date: Fecha base
        days: Número de días a añadir

    Returns:
        datetime: Fecha resultante
    """
    return date + timedelta(days=days)


def format_datetime(dt: datetime, format_str: str = '%Y-%m-%d %H:%M:%S') -> str:
    """
    Formatea un datetime a string.

    Args:
        dt: Datetime a formatear
        format_str: Formato del string

    Returns:
        str: Datetime formateado
    """
    return dt.strftime(format_str)


# ==================== Email ====================

def send_email_notification(
    subject: str,
    message: str,
    recipient_list: list,
    from_email: Optional[str] = None,
    html_message: Optional[str] = None
) -> bool:
    """
    Envía un email de notificación.

    Args:
        subject: Asunto del email
        message: Mensaje de texto plano
        recipient_list: Lista de destinatarios
        from_email: Email remitente (opcional)
        html_message: Mensaje HTML (opcional)

    Returns:
        bool: True si se envió exitosamente

    Ejemplo:
        >>> send_email_notification(
        ...     'Bienvenido a Giras',
        ...     'Gracias por registrarte',
        ...     ['user@example.com']
        ... )
    """
    try:
        from_email = from_email or settings.DEFAULT_FROM_EMAIL

        send_mail(
            subject=subject,
            message=message,
            from_email=from_email,
            recipient_list=recipient_list,
            html_message=html_message,
            fail_silently=False,
        )

        logger.info(f"Email enviado a {recipient_list}: {subject}")
        return True

    except Exception as e:
        logger.error(f"Error enviando email: {str(e)}")
        return False


# ==================== Diccionarios y Listas ====================

def safe_get(dictionary: Dict, *keys, default: Any = None) -> Any:
    """
    Obtiene un valor de un diccionario anidado de forma segura.

    Args:
        dictionary: Diccionario a consultar
        keys: Claves a buscar en orden
        default: Valor por defecto si no existe

    Returns:
        Any: Valor encontrado o default

    Ejemplo:
        >>> data = {'user': {'profile': {'name': 'John'}}}
        >>> safe_get(data, 'user', 'profile', 'name')
        'John'
        >>> safe_get(data, 'user', 'settings', 'theme', default='light')
        'light'
    """
    result = dictionary
    for key in keys:
        try:
            result = result[key]
        except (KeyError, TypeError, AttributeError):
            return default
    return result


def chunk_list(lst: list, chunk_size: int) -> list:
    """
    Divide una lista en chunks de tamaño específico.

    Args:
        lst: Lista a dividir
        chunk_size: Tamaño de cada chunk

    Returns:
        list: Lista de chunks

    Ejemplo:
        >>> chunk_list([1, 2, 3, 4, 5], 2)
        [[1, 2], [3, 4], [5]]
    """
    return [lst[i:i + chunk_size] for i in range(0, len(lst), chunk_size)]


# ==================== Strings ====================

def truncate_string(text: str, max_length: int = 100, suffix: str = '...') -> str:
    """
    Trunca un string si excede la longitud máxima.

    Args:
        text: Texto a truncar
        max_length: Longitud máxima
        suffix: Sufijo a añadir si se trunca

    Returns:
        str: Texto truncado

    Ejemplo:
        >>> truncate_string('Este es un texto muy largo', 10)
        'Este es...'
    """
    if len(text) <= max_length:
        return text

    return text[:max_length - len(suffix)] + suffix


def slugify_custom(text: str) -> str:
    """
    Convierte un texto en slug.

    Args:
        text: Texto a convertir

    Returns:
        str: Slug generado

    Ejemplo:
        >>> slugify_custom('Hello World!')
        'hello-world'
    """
    from django.utils.text import slugify
    return slugify(text)


# ==================== Validación ====================

def is_valid_uuid(value: str) -> bool:
    """
    Verifica si un string es un UUID válido.

    Args:
        value: String a verificar

    Returns:
        bool: True si es UUID válido

    Ejemplo:
        >>> is_valid_uuid('550e8400-e29b-41d4-a716-446655440000')
        True
    """
    try:
        uuid.UUID(str(value))
        return True
    except ValueError:
        return False


# ==================== Logging ====================

def log_api_call(
    endpoint: str,
    method: str,
    user: Optional[str] = None,
    status_code: Optional[int] = None,
    extra_data: Optional[Dict] = None
):
    """
    Registra una llamada a la API en los logs.

    Args:
        endpoint: Endpoint llamado
        method: Método HTTP
        user: Usuario que hizo la llamada
        status_code: Código de respuesta
        extra_data: Datos adicionales
    """
    log_data = {
        'endpoint': endpoint,
        'method': method,
        'user': user,
        'status_code': status_code,
    }

    if extra_data:
        log_data.update(extra_data)

    logger.info(f"API Call: {method} {endpoint}", extra=log_data)


# ==================== Cache ====================

def get_cache_key(*args) -> str:
    """
    Genera una cache key consistente.

    Args:
        args: Argumentos para generar la key

    Returns:
        str: Cache key

    Ejemplo:
        >>> get_cache_key('tour', '123', 'events')
        'giras:tour:123:events'
    """
    return ':'.join(['giras'] + [str(arg) for arg in args])


# ==================== Helpers de QuerySet ====================

def get_object_or_none(model, **kwargs):
    """
    Obtiene un objeto o retorna None si no existe.

    Args:
        model: Modelo a consultar
        kwargs: Filtros

    Returns:
        Instancia del modelo o None

    Ejemplo:
        >>> tour = get_object_or_none(Tour, uuid=tour_uuid)
    """
    try:
        return model.objects.get(**kwargs)
    except model.DoesNotExist:
        return None
    except model.MultipleObjectsReturned:
        logger.warning(f"Multiple objects returned for {model.__name__} with {kwargs}")
        return model.objects.filter(**kwargs).first()


# ==================== Formateo de Datos ====================

def format_phone_number(phone: str) -> str:
    """
    Formatea un número de teléfono a formato internacional.

    Args:
        phone: Número de teléfono

    Returns:
        str: Número formateado

    Ejemplo:
        >>> format_phone_number('612345678')
        '+34612345678'
    """
    # Remover espacios y caracteres no numéricos
    clean_phone = ''.join(filter(str.isdigit, phone))

    # Si no tiene prefijo internacional, añadir +34 (España)
    if not clean_phone.startswith('34') and len(clean_phone) == 9:
        clean_phone = '34' + clean_phone

    # Añadir + si no lo tiene
    if not clean_phone.startswith('+'):
        clean_phone = '+' + clean_phone

    return clean_phone


def format_file_size(size_bytes: int) -> str:
    """
    Formatea el tamaño de un archivo a formato legible.

    Args:
        size_bytes: Tamaño en bytes

    Returns:
        str: Tamaño formateado

    Ejemplo:
        >>> format_file_size(1024)
        '1.00 KB'
        >>> format_file_size(1048576)
        '1.00 MB'
    """
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size_bytes < 1024.0:
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024.0

    return f"{size_bytes:.2f} PB"
