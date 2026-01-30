"""
Excepciones personalizadas y exception handler para el proyecto Giras.

Define excepciones customizadas y manejo global de errores para la API.
"""

from rest_framework.views import exception_handler
from rest_framework.exceptions import APIException
from rest_framework import status
from django.core.exceptions import ValidationError as DjangoValidationError
from django.http import Http404
import logging

logger = logging.getLogger(__name__)


def custom_exception_handler(exc, context):
    """
    Exception handler personalizado para DRF.

    Maneja excepciones de Django y las convierte a respuestas API consistentes.

    Args:
        exc: Excepción lanzada
        context: Contexto de la request

    Returns:
        Response: Respuesta formateada o None
    """
    # Llamar al handler por defecto de DRF
    response = exception_handler(exc, context)

    # Si DRF no manejó la excepción, manejar casos especiales
    if response is None:
        # Manejo de Django ValidationError
        if isinstance(exc, DjangoValidationError):
            response_data = {
                'error': 'Validation Error',
                'detail': exc.messages if hasattr(exc, 'messages') else str(exc),
                'status_code': 400,
            }
            from rest_framework.response import Response
            response = Response(response_data, status=status.HTTP_400_BAD_REQUEST)

        # Manejo de Http404
        elif isinstance(exc, Http404):
            response_data = {
                'error': 'Not Found',
                'detail': 'El recurso solicitado no existe.',
                'status_code': 404,
            }
            from rest_framework.response import Response
            response = Response(response_data, status=status.HTTP_404_NOT_FOUND)

    # Si hay respuesta, formatearla de manera consistente
    if response is not None:
        # Log de la excepción
        logger.error(
            f"API Exception: {exc.__class__.__name__}",
            extra={
                'exception': str(exc),
                'status_code': response.status_code,
                'request_path': context.get('request').path if context.get('request') else None,
                'user': context.get('request').user if context.get('request') else None,
            }
        )

        # Formatear respuesta
        if isinstance(response.data, dict):
            message = response.data.get('detail', 'Error en la solicitud')
            details = response.data if 'detail' not in response.data else None
        elif isinstance(response.data, list):
            message = response.data[0] if response.data else 'Error en la solicitud'
            details = response.data if len(response.data) > 1 else None
        else:
            message = str(response.data)
            details = None

        custom_response = {
            'success': False,
            'error': {
                'message': message,
                'status_code': response.status_code,
            }
        }

        if details:
            custom_response['error']['details'] = details

        response.data = custom_response

    return response


# ==================== Excepciones Personalizadas ====================


class GirasAPIException(APIException):
    """
    Excepción base para todas las excepciones del proyecto Giras.

    Todas las excepciones custom deben heredar de esta clase.
    """
    status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
    default_detail = 'Ha ocurrido un error en el servidor.'
    default_code = 'error'


class TourNotFoundException(GirasAPIException):
    """
    Excepción lanzada cuando no se encuentra un tour.
    """
    status_code = status.HTTP_404_NOT_FOUND
    default_detail = 'El tour solicitado no existe.'
    default_code = 'tour_not_found'


class EventNotFoundException(GirasAPIException):
    """
    Excepción lanzada cuando no se encuentra un evento.
    """
    status_code = status.HTTP_404_NOT_FOUND
    default_detail = 'El evento solicitado no existe.'
    default_code = 'event_not_found'


class ContactNotFoundException(GirasAPIException):
    """
    Excepción lanzada cuando no se encuentra un contacto.
    """
    status_code = status.HTTP_404_NOT_FOUND
    default_detail = 'El contacto solicitado no existe.'
    default_code = 'contact_not_found'


class UnauthorizedTourAccessException(GirasAPIException):
    """
    Excepción lanzada cuando un usuario intenta acceder a un tour sin permisos.
    """
    status_code = status.HTTP_403_FORBIDDEN
    default_detail = 'No tienes permisos para acceder a este tour.'
    default_code = 'unauthorized_tour_access'


class InvalidMagicLinkException(GirasAPIException):
    """
    Excepción lanzada cuando un magic link es inválido o ha expirado.
    """
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = 'El link de acceso es inválido o ha expirado.'
    default_code = 'invalid_magic_link'


class DuplicateTourMemberException(GirasAPIException):
    """
    Excepción lanzada cuando se intenta agregar un miembro duplicado a un tour.
    """
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = 'El usuario ya es miembro de este tour.'
    default_code = 'duplicate_tour_member'


class ExternalAPIException(GirasAPIException):
    """
    Excepción lanzada cuando una API externa falla.
    """
    status_code = status.HTTP_502_BAD_GATEWAY
    default_detail = 'Error al comunicarse con servicio externo.'
    default_code = 'external_api_error'


class GoogleAPIException(ExternalAPIException):
    """
    Excepción lanzada cuando Google API falla.
    """
    default_detail = 'Error al comunicarse con Google API.'
    default_code = 'google_api_error'


class SpotifyAPIException(ExternalAPIException):
    """
    Excepción lanzada cuando Spotify API falla.
    """
    default_detail = 'Error al comunicarse con Spotify API.'
    default_code = 'spotify_api_error'


class TwilioAPIException(ExternalAPIException):
    """
    Excepción lanzada cuando Twilio API falla.
    """
    default_detail = 'Error al enviar notificación por WhatsApp.'
    default_code = 'twilio_api_error'


class CiriumAPIException(ExternalAPIException):
    """
    Excepción lanzada cuando Cirium API falla.
    """
    default_detail = 'Error al obtener información de vuelos.'
    default_code = 'cirium_api_error'


class FileImportException(GirasAPIException):
    """
    Excepción lanzada cuando falla la importación de un archivo.
    """
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = 'Error al importar el archivo.'
    default_code = 'file_import_error'


class InvalidFileFormatException(FileImportException):
    """
    Excepción lanzada cuando el formato del archivo no es válido.
    """
    default_detail = 'El formato del archivo no es válido.'
    default_code = 'invalid_file_format'


class RateLimitExceededException(GirasAPIException):
    """
    Excepción lanzada cuando se excede el rate limit.
    """
    status_code = status.HTTP_429_TOO_MANY_REQUESTS
    default_detail = 'Has excedido el límite de solicitudes. Intenta más tarde.'
    default_code = 'rate_limit_exceeded'


class NotificationSendException(GirasAPIException):
    """
    Excepción lanzada cuando falla el envío de una notificación.
    """
    status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
    default_detail = 'Error al enviar la notificación.'
    default_code = 'notification_send_error'


class WalletPassGenerationException(GirasAPIException):
    """
    Excepción lanzada cuando falla la generación de un wallet pass.
    """
    status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
    default_detail = 'Error al generar el pase digital.'
    default_code = 'wallet_pass_generation_error'


class BillingException(GirasAPIException):
    """
    Excepción lanzada cuando hay un error con el billing/subscription.
    """
    status_code = status.HTTP_402_PAYMENT_REQUIRED
    default_detail = 'Error con la suscripción o método de pago.'
    default_code = 'billing_error'


class SubscriptionInactiveException(BillingException):
    """
    Excepción lanzada cuando el usuario intenta acceder con suscripción inactiva.
    """
    default_detail = 'Tu suscripción está inactiva. Por favor, renueva tu plan.'
    default_code = 'subscription_inactive'
