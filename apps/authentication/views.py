"""
Views para autenticación en Giras.
"""

from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import get_user_model
from apps.core.views import BaseViewSet
from .serializers import (
    UserSerializer,
    UserCreateSerializer,
    MagicLinkRequestSerializer,
    MagicLinkVerifySerializer,
    GoogleOAuthSerializer,
    TelegramAuthSerializer
)
from .models import MagicLink
from .services import (
    TelegramAuthService,
    email_service,
    EmailServiceError,
    google_auth_service,
    GoogleAuthError,
)
import logging

logger = logging.getLogger(__name__)

User = get_user_model()


class AuthViewSet(viewsets.GenericViewSet):
    """
    ViewSet para autenticación.

    Endpoints:
        - POST /auth/magic-link/request/ - Solicitar magic link
        - POST /auth/magic-link/verify/ - Verificar magic link
        - POST /auth/google/ - Login con Google OAuth
        - POST /auth/telegram/ - Login con Telegram
        - POST /auth/logout/ - Cerrar sesión
        - GET /auth/me/ - Obtener usuario autenticado
    """

    permission_classes = [AllowAny]
    serializer_class = UserSerializer

    @action(detail=False, methods=['post'], url_path='magic-link/request')
    def request_magic_link(self, request):
        """
        Solicita un magic link para autenticación sin contraseña.

        Body:
            {
                "email": "user@example.com"
            }

        Returns:
            Response: Confirmación de envío
        """
        serializer = MagicLinkRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data['email']

        # Crear magic link
        magic_link = MagicLink.create_for_email(
            email=email,
            ip_address=request.META.get('REMOTE_ADDR'),
            user_agent=request.META.get('HTTP_USER_AGENT', '')
        )

        # Enviar email con el magic link
        try:
            email_service.send_magic_link(email=email, token=magic_link.token)
            logger.info(f"Magic link enviado a {email}")
        except EmailServiceError as e:
            logger.error(f"Error enviando magic link a {email}: {e}")
            # Continuar incluso si falla el email (para desarrollo)

        return Response({
            'message': 'Magic link enviado a tu email',
            'email': email
        }, status=status.HTTP_200_OK)

    @action(detail=False, methods=['post'], url_path='magic-link/verify')
    def verify_magic_link(self, request):
        """
        Verifica un magic link y autentica al usuario.

        Body:
            {
                "token": "abc123..."
            }

        Returns:
            Response: Tokens JWT y datos del usuario
        """
        serializer = MagicLinkVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        token = serializer.validated_data['token']

        try:
            magic_link = MagicLink.objects.get(token=token)
        except MagicLink.DoesNotExist:
            return Response({
                'error': 'Token inválido'
            }, status=status.HTTP_400_BAD_REQUEST)

        if not magic_link.is_valid():
            return Response({
                'error': 'Token expirado o ya usado'
            }, status=status.HTTP_400_BAD_REQUEST)

        # Obtener o crear usuario
        user, created = User.objects.get_or_create(
            email=magic_link.email,
            defaults={'is_verified': True}
        )

        if not user.is_verified:
            user.verify_email()

        # Marcar magic link como usado
        magic_link.mark_as_used()

        # Generar tokens JWT
        refresh = RefreshToken.for_user(user)

        logger.info(f"User {user.email} authenticated via magic link")

        return Response({
            'access_token': str(refresh.access_token),
            'refresh_token': str(refresh),
            'user': UserSerializer(user).data,
            'expires_in': 3600
        }, status=status.HTTP_200_OK)

    @action(detail=False, methods=['post'])
    def google(self, request):
        """
        Autenticación con Google OAuth 2.0.

        Intercambia el authorization code por tokens y autentica al usuario.
        Si el usuario no existe, lo crea automáticamente.
        Si ya existe (por email), vincula la cuenta de Google.

        Body:
            {
                "code": "google_auth_code",
                "redirect_uri": "http://localhost:5173/auth/callback" (opcional)
            }

        Returns:
            Response: Tokens JWT y datos del usuario

        Raises:
            400: Si el code es inválido o expiró
            500: Si hay un error en el servidor
        """
        serializer = GoogleOAuthSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        code = serializer.validated_data['code']
        redirect_uri = serializer.validated_data.get('redirect_uri')

        try:
            # Autenticar con Google
            user = google_auth_service.authenticate(
                code=code,
                redirect_uri=redirect_uri
            )

            # Generar tokens JWT
            refresh = RefreshToken.for_user(user)

            logger.info(
                f"User {user.email} authenticated via Google OAuth",
                extra={
                    'user_id': str(user.uuid),
                    'google_id': user.google_id
                }
            )

            return Response({
                'access_token': str(refresh.access_token),
                'refresh_token': str(refresh),
                'user': UserSerializer(user).data,
                'expires_in': 3600
            }, status=status.HTTP_200_OK)

        except GoogleAuthError as e:
            # Error de autenticación con Google
            logger.warning(
                f"Google auth failed: {str(e)}",
                extra={'code_prefix': code[:10] if code else None}
            )
            return Response({
                'error': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)

        except Exception as e:
            # Error inesperado
            logger.error(
                f"Google auth error: {str(e)}",
                exc_info=True
            )
            return Response({
                'error': 'Error al procesar la autenticación con Google'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=False, methods=['post'])
    def telegram(self, request):
        """
        Autenticación con Telegram.

        Autentica usuarios usando el Telegram Login Widget.
        Verifica la autenticidad de los datos y crea o vincula la cuenta.

        Body:
            {
                "id": 123456789,
                "first_name": "John",
                "last_name": "Doe",
                "username": "johndoe",
                "photo_url": "https://...",
                "auth_date": 1234567890,
                "hash": "abc123..."
            }

        Returns:
            Response: Tokens JWT y datos del usuario

        Raises:
            400: Si los datos de Telegram son inválidos o expirados
            500: Si hay un error en el servidor (ej. bot token no configurado)
        """
        serializer = TelegramAuthSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            # Autenticar con Telegram
            service = TelegramAuthService()
            user = service.authenticate(serializer.validated_data)

            # Generar tokens JWT
            refresh = RefreshToken.for_user(user)

            logger.info(
                f"User {user.email} authenticated via Telegram",
                extra={
                    'user_id': user.id,
                    'telegram_id': serializer.validated_data['id']
                }
            )

            return Response({
                'access_token': str(refresh.access_token),
                'refresh_token': str(refresh),
                'user': UserSerializer(user).data,
                'expires_in': 3600
            }, status=status.HTTP_200_OK)

        except ValueError as e:
            # Error de validación de Telegram
            logger.warning(
                f"Telegram auth failed: {str(e)}",
                extra={'telegram_id': request.data.get('id')}
            )
            return Response({
                'error': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)

        except Exception as e:
            # Error inesperado
            logger.error(
                f"Telegram auth error: {str(e)}",
                extra={'telegram_id': request.data.get('id')},
                exc_info=True
            )
            return Response({
                'error': 'Error al procesar la autenticación con Telegram'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=False, methods=['post'], permission_classes=[IsAuthenticated])
    def logout(self, request):
        """
        Cierra la sesión del usuario.

        Returns:
            Response: Confirmación de logout
        """
        # TODO: Invalidar token (blacklist)

        logger.info(f"User {request.user.email} logged out")

        return Response({
            'message': 'Sesión cerrada exitosamente'
        }, status=status.HTTP_200_OK)

    @action(detail=False, methods=['get'], permission_classes=[IsAuthenticated])
    def me(self, request):
        """
        Obtiene los datos del usuario autenticado.

        Returns:
            Response: Datos del usuario
        """
        serializer = UserSerializer(request.user)
        return Response(serializer.data, status=status.HTTP_200_OK)


class UserViewSet(BaseViewSet):
    """
    ViewSet para gestión de usuarios.

    Solo accesible por el propio usuario o admins.
    """

    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """Filtra usuarios según permisos."""
        queryset = super().get_queryset()

        # Los usuarios normales solo pueden ver su propio perfil
        if not self.request.user.is_staff:
            queryset = queryset.filter(id=self.request.user.id)

        return queryset
