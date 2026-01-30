"""
Validadores personalizados para el proyecto Giras.

Define validadores reutilizables para campos comunes.
"""

import re
import magic
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.utils.translation import gettext_lazy as _


# ==================== Validadores de Teléfono ====================

def validate_phone_number(value):
    """
    Valida que un número de teléfono tenga formato internacional válido.

    Args:
        value: Número de teléfono a validar

    Raises:
        ValidationError: Si el formato no es válido

    Ejemplo:
        +34612345678
        +1234567890
    """
    phone_regex = r'^\+?1?\d{9,15}$'

    if not re.match(phone_regex, value):
        raise ValidationError(
            _('El número de teléfono debe estar en formato internacional (+34612345678)'),
            code='invalid_phone'
        )


phone_validator = RegexValidator(
    regex=r'^\+?1?\d{9,15}$',
    message='El número de teléfono debe estar en formato internacional (+34612345678)'
)


# ==================== Validadores de Archivos ====================

def validate_file_size(file, max_size_mb=10):
    """
    Valida que un archivo no exceda el tamaño máximo.

    Args:
        file: Archivo a validar
        max_size_mb: Tamaño máximo en MB

    Raises:
        ValidationError: Si el archivo es demasiado grande

    Ejemplo:
        validate_file_size(uploaded_file, max_size_mb=5)
    """
    max_size_bytes = max_size_mb * 1024 * 1024  # Convertir MB a bytes

    if file.size > max_size_bytes:
        raise ValidationError(
            f'El archivo no puede ser mayor a {max_size_mb}MB. '
            f'Tamaño actual: {file.size / (1024*1024):.2f}MB',
            code='file_too_large'
        )


def validate_image_file(file):
    """
    Valida que un archivo sea una imagen válida.

    Args:
        file: Archivo a validar

    Raises:
        ValidationError: Si el archivo no es una imagen válida

    Formatos aceptados: JPEG, PNG, GIF, WebP
    """
    # Validar tamaño (máximo 5MB para imágenes)
    validate_file_size(file, max_size_mb=5)

    # Validar tipo MIME
    try:
        mime = magic.from_buffer(file.read(2048), mime=True)
        file.seek(0)  # Volver al inicio del archivo

        valid_mime_types = [
            'image/jpeg',
            'image/png',
            'image/gif',
            'image/webp'
        ]

        if mime not in valid_mime_types:
            raise ValidationError(
                f'Formato de imagen no válido. Formatos aceptados: JPEG, PNG, GIF, WebP',
                code='invalid_image_format'
            )
    except Exception as e:
        raise ValidationError(
            'No se pudo validar el archivo de imagen',
            code='image_validation_error'
        )


def validate_excel_file(file):
    """
    Valida que un archivo sea un Excel válido (.xlsx, .xls).

    Args:
        file: Archivo a validar

    Raises:
        ValidationError: Si el archivo no es un Excel válido
    """
    # Validar tamaño (máximo 20MB para Excel)
    validate_file_size(file, max_size_mb=20)

    # Validar extensión
    valid_extensions = ['.xlsx', '.xls']
    file_extension = file.name[file.name.rfind('.'):].lower()

    if file_extension not in valid_extensions:
        raise ValidationError(
            f'Formato de archivo no válido. Usa archivos Excel (.xlsx, .xls)',
            code='invalid_excel_format'
        )


def validate_csv_file(file):
    """
    Valida que un archivo sea un CSV válido.

    Args:
        file: Archivo a validar

    Raises:
        ValidationError: Si el archivo no es un CSV válido
    """
    # Validar tamaño (máximo 10MB para CSV)
    validate_file_size(file, max_size_mb=10)

    # Validar extensión
    if not file.name.lower().endswith('.csv'):
        raise ValidationError(
            'El archivo debe ser un CSV (.csv)',
            code='invalid_csv_format'
        )


def validate_pdf_file(file):
    """
    Valida que un archivo sea un PDF válido.

    Args:
        file: Archivo a validar

    Raises:
        ValidationError: Si el archivo no es un PDF válido
    """
    # Validar tamaño (máximo 15MB para PDF)
    validate_file_size(file, max_size_mb=15)

    # Validar extensión
    if not file.name.lower().endswith('.pdf'):
        raise ValidationError(
            'El archivo debe ser un PDF (.pdf)',
            code='invalid_pdf_format'
        )

    # Validar magic bytes del PDF
    try:
        mime = magic.from_buffer(file.read(2048), mime=True)
        file.seek(0)

        if mime != 'application/pdf':
            raise ValidationError(
                'El archivo no es un PDF válido',
                code='invalid_pdf_content'
            )
    except Exception as e:
        raise ValidationError(
            'No se pudo validar el archivo PDF',
            code='pdf_validation_error'
        )


# ==================== Validadores de URLs ====================

def validate_spotify_url(value):
    """
    Valida que una URL sea de Spotify válida.

    Args:
        value: URL a validar

    Raises:
        ValidationError: Si no es una URL de Spotify válida

    Ejemplo:
        https://open.spotify.com/artist/abc123
    """
    spotify_pattern = r'^https?://open\.spotify\.com/(artist|track|album|playlist)/'

    if not re.match(spotify_pattern, value):
        raise ValidationError(
            'URL de Spotify no válida. Debe ser del formato: '
            'https://open.spotify.com/artist/...',
            code='invalid_spotify_url'
        )


def validate_google_calendar_id(value):
    """
    Valida que un ID de Google Calendar sea válido.

    Args:
        value: Calendar ID a validar

    Raises:
        ValidationError: Si el formato no es válido
    """
    # Los Calendar IDs suelen ser emails o IDs alfanuméricos
    email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    id_pattern = r'^[a-z0-9]+$'

    if not (re.match(email_pattern, value) or re.match(id_pattern, value)):
        raise ValidationError(
            'ID de Google Calendar no válido',
            code='invalid_calendar_id'
        )


# ==================== Validadores de Fechas ====================

def validate_future_date(value):
    """
    Valida que una fecha sea futura.

    Args:
        value: Fecha a validar

    Raises:
        ValidationError: Si la fecha no es futura
    """
    from django.utils import timezone

    if value < timezone.now().date():
        raise ValidationError(
            'La fecha debe ser futura',
            code='date_not_future'
        )


def validate_past_date(value):
    """
    Valida que una fecha sea pasada.

    Args:
        value: Fecha a validar

    Raises:
        ValidationError: Si la fecha no es pasada
    """
    from django.utils import timezone

    if value > timezone.now().date():
        raise ValidationError(
            'La fecha debe ser pasada',
            code='date_not_past'
        )


# ==================== Validadores de Redes Sociales ====================

def validate_instagram_handle(value):
    """
    Valida que un handle de Instagram sea válido.

    Args:
        value: Instagram handle a validar

    Raises:
        ValidationError: Si el formato no es válido

    Ejemplo:
        @username o username
    """
    # Remover @ si existe
    handle = value.lstrip('@')

    # Validar formato (letras, números, guiones bajos, puntos)
    pattern = r'^[a-zA-Z0-9._]{1,30}$'

    if not re.match(pattern, handle):
        raise ValidationError(
            'Handle de Instagram no válido. '
            'Debe contener solo letras, números, puntos y guiones bajos (máximo 30 caracteres)',
            code='invalid_instagram_handle'
        )


def validate_twitter_handle(value):
    """
    Valida que un handle de Twitter/X sea válido.

    Args:
        value: Twitter handle a validar

    Raises:
        ValidationError: Si el formato no es válido
    """
    # Remover @ si existe
    handle = value.lstrip('@')

    # Validar formato (letras, números, guiones bajos)
    pattern = r'^[a-zA-Z0-9_]{1,15}$'

    if not re.match(pattern, handle):
        raise ValidationError(
            'Handle de Twitter/X no válido. '
            'Debe contener solo letras, números y guiones bajos (máximo 15 caracteres)',
            code='invalid_twitter_handle'
        )


# ==================== Validadores de Código ====================

def validate_flight_number(value):
    """
    Valida que un número de vuelo sea válido.

    Args:
        value: Número de vuelo a validar

    Raises:
        ValidationError: Si el formato no es válido

    Ejemplo:
        AA123, BA4567
    """
    pattern = r'^[A-Z]{2}\d{1,4}[A-Z]?$'

    if not re.match(pattern, value.upper()):
        raise ValidationError(
            'Número de vuelo no válido. Formato: AA123 o BA4567',
            code='invalid_flight_number'
        )


def validate_airport_code(value):
    """
    Valida que un código de aeropuerto IATA sea válido.

    Args:
        value: Código IATA a validar

    Raises:
        ValidationError: Si el formato no es válido

    Ejemplo:
        MAD, JFK, LHR
    """
    pattern = r'^[A-Z]{3}$'

    if not re.match(pattern, value.upper()):
        raise ValidationError(
            'Código de aeropuerto no válido. Debe ser de 3 letras (ej: MAD, JFK)',
            code='invalid_airport_code'
        )


# ==================== Validadores de Texto ====================

def validate_no_profanity(value):
    """
    Valida que un texto no contenga palabras inapropiadas.

    Args:
        value: Texto a validar

    Raises:
        ValidationError: Si contiene palabras inapropiadas

    Nota: Lista básica, considerar usar librería better-profanity
    """
    # Lista básica de palabras prohibidas
    # TODO: Implementar con better-profanity o similar
    forbidden_words = ['spam', 'scam']

    value_lower = value.lower()

    for word in forbidden_words:
        if word in value_lower:
            raise ValidationError(
                'El texto contiene palabras no permitidas',
                code='profanity_detected'
            )


def validate_max_words(max_words=500):
    """
    Factory para crear validador de máximo de palabras.

    Args:
        max_words: Número máximo de palabras permitidas

    Returns:
        Función validadora

    Ejemplo:
        description = models.TextField(validators=[validate_max_words(200)])
    """
    def validator(value):
        word_count = len(value.split())
        if word_count > max_words:
            raise ValidationError(
                f'El texto no puede tener más de {max_words} palabras. '
                f'Palabras actuales: {word_count}',
                code='too_many_words'
            )
    return validator
