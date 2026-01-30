"""
Middleware personalizado para el proyecto Giras.

Define middleware customizado para procesamiento de requests/responses.
"""

import time
import logging
from django.utils import timezone
from django.http import JsonResponse

logger = logging.getLogger(__name__)


class RequestLoggingMiddleware:
    """
    Middleware que registra todas las requests en los logs.

    Registra:
        - Método HTTP
        - Path
        - Usuario (si está autenticado)
        - Tiempo de procesamiento
        - Status code de respuesta
    """

    def __init__(self, get_response):
        """
        Inicializa el middleware.

        Args:
            get_response: Callable para obtener la respuesta
        """
        self.get_response = get_response

    def __call__(self, request):
        """
        Procesa la request y la respuesta.

        Args:
            request: Request object

        Returns:
            Response object
        """
        # Tiempo de inicio
        start_time = time.time()

        # Procesar request
        response = self.get_response(request)

        # Calcular duración
        duration = time.time() - start_time

        # Logging
        user = request.user if hasattr(request, 'user') else None
        user_id = user.id if user and user.is_authenticated else None

        logger.info(
            f"{request.method} {request.path}",
            extra={
                'method': request.method,
                'path': request.path,
                'user_id': user_id,
                'status_code': response.status_code,
                'duration_ms': round(duration * 1000, 2),
                'ip': self.get_client_ip(request),
            }
        )

        return response

    @staticmethod
    def get_client_ip(request):
        """
        Obtiene la IP del cliente.

        Args:
            request: Request object

        Returns:
            str: IP del cliente
        """
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip


class TimezoneMiddleware:
    """
    Middleware que activa el timezone del usuario.

    Útil para mostrar fechas en el timezone del usuario.
    """

    def __init__(self, get_response):
        """
        Inicializa el middleware.

        Args:
            get_response: Callable para obtener la respuesta
        """
        self.get_response = get_response

    def __call__(self, request):
        """
        Activa el timezone del usuario.

        Args:
            request: Request object

        Returns:
            Response object
        """
        # Obtener timezone del header o del usuario
        tzname = request.headers.get('X-Timezone')

        if not tzname and hasattr(request, 'user') and request.user.is_authenticated:
            # Obtener timezone del perfil del usuario
            if hasattr(request.user, 'timezone'):
                tzname = request.user.timezone

        if tzname:
            try:
                import pytz
                timezone.activate(pytz.timezone(tzname))
            except Exception:
                pass

        response = self.get_response(request)

        # Desactivar timezone
        timezone.deactivate()

        return response


class MaintenanceModeMiddleware:
    """
    Middleware que habilita modo de mantenimiento.

    Cuando está activo, retorna 503 Service Unavailable para todas las requests.
    Excepto para superusuarios.
    """

    def __init__(self, get_response):
        """
        Inicializa el middleware.

        Args:
            get_response: Callable para obtener la respuesta
        """
        self.get_response = get_response

    def __call__(self, request):
        """
        Verifica si el sitio está en mantenimiento.

        Args:
            request: Request object

        Returns:
            Response object o JsonResponse con error 503
        """
        from django.conf import settings

        # Verificar si el modo mantenimiento está activo
        maintenance_mode = getattr(settings, 'MAINTENANCE_MODE', False)

        if maintenance_mode:
            # Permitir acceso a superusuarios
            if hasattr(request, 'user') and request.user.is_authenticated:
                if request.user.is_superuser:
                    return self.get_response(request)

            # Retornar 503 para todos los demás
            return JsonResponse(
                {
                    'error': 'El sitio está en mantenimiento',
                    'message': 'Volveremos pronto. Disculpa las molestias.',
                    'status_code': 503
                },
                status=503
            )

        return self.get_response(request)


class APIVersionMiddleware:
    """
    Middleware que maneja versionado de API.

    Lee la versión del header X-API-Version o del path.
    """

    def __init__(self, get_response):
        """
        Inicializa el middleware.

        Args:
            get_response: Callable para obtener la respuesta
        """
        self.get_response = get_response

    def __call__(self, request):
        """
        Procesa la versión de la API.

        Args:
            request: Request object

        Returns:
            Response object
        """
        # Obtener versión del header
        api_version = request.headers.get('X-API-Version', 'v1')

        # Agregar versión al request
        request.api_version = api_version

        response = self.get_response(request)

        # Agregar versión al response header
        response['X-API-Version'] = api_version

        return response


class CORSHeadersMiddleware:
    """
    Middleware personalizado para CORS (si no se usa django-cors-headers).

    ⚠️ NOTA: Preferir usar django-cors-headers en producción.
    Este es solo de ejemplo.
    """

    def __init__(self, get_response):
        """
        Inicializa el middleware.

        Args:
            get_response: Callable para obtener la respuesta
        """
        self.get_response = get_response

    def __call__(self, request):
        """
        Añade headers CORS a la respuesta.

        Args:
            request: Request object

        Returns:
            Response object con headers CORS
        """
        response = self.get_response(request)

        # Añadir headers CORS
        response['Access-Control-Allow-Origin'] = '*'
        response['Access-Control-Allow-Methods'] = 'GET, POST, PUT, PATCH, DELETE, OPTIONS'
        response['Access-Control-Allow-Headers'] = 'Content-Type, Authorization'

        return response


class PerformanceMonitoringMiddleware:
    """
    Middleware que monitorea el performance de las requests.

    Añade headers con información de performance.
    """

    def __init__(self, get_response):
        """
        Inicializa el middleware.

        Args:
            get_response: Callable para obtener la respuesta
        """
        self.get_response = get_response

    def __call__(self, request):
        """
        Monitorea el performance de la request.

        Args:
            request: Request object

        Returns:
            Response object con headers de performance
        """
        # Tiempo de inicio
        start_time = time.time()

        # Procesar request
        response = self.get_response(request)

        # Calcular duración
        duration = time.time() - start_time

        # Añadir headers de performance
        response['X-Response-Time'] = f"{round(duration * 1000, 2)}ms"
        response['X-Process-Time'] = str(round(duration, 4))

        # Log si la request fue lenta (> 1 segundo)
        if duration > 1:
            logger.warning(
                f"Slow request: {request.method} {request.path}",
                extra={
                    'duration': duration,
                    'path': request.path,
                    'method': request.method
                }
            )

        return response
