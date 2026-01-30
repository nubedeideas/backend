"""
Servicio de autenticación con Google OAuth 2.0.
"""

import logging
import requests
from typing import Optional, Dict, Any, Tuple
from django.conf import settings
from django.contrib.auth import get_user_model
from django.utils import timezone

logger = logging.getLogger(__name__)

User = get_user_model()


class GoogleAuthError(Exception):
    """Error en autenticación con Google."""
    pass


class GoogleAuthService:
    """
    Servicio para autenticación OAuth 2.0 con Google.

    Maneja:
        - Intercambio de authorization code por tokens
        - Obtención de información del usuario
        - Creación/actualización de usuarios
        - Refresh de tokens

    Configuración requerida en settings:
        - GOOGLE_CLIENT_ID: Client ID de Google Cloud Console
        - GOOGLE_CLIENT_SECRET: Client Secret de Google Cloud Console
        - GOOGLE_REDIRECT_URI: URI de redirección configurada en Google

    Uso:
        service = GoogleAuthService()
        user = service.authenticate(code='...', redirect_uri='...')
    """

    # URLs de la API de Google
    TOKEN_URL = 'https://oauth2.googleapis.com/token'
    USERINFO_URL = 'https://www.googleapis.com/oauth2/v3/userinfo'
    REVOKE_URL = 'https://oauth2.googleapis.com/revoke'

    # Scopes requeridos para autenticación básica
    DEFAULT_SCOPES = [
        'openid',
        'email',
        'profile',
    ]

    def __init__(self):
        self.client_id = getattr(settings, 'GOOGLE_CLIENT_ID', '')
        self.client_secret = getattr(settings, 'GOOGLE_CLIENT_SECRET', '')
        self.redirect_uri = getattr(settings, 'GOOGLE_REDIRECT_URI', '')

        if not self.client_id or not self.client_secret:
            logger.warning(
                "Google OAuth no configurado. "
                "Configura GOOGLE_CLIENT_ID y GOOGLE_CLIENT_SECRET en .env"
            )

    def _is_configured(self) -> bool:
        """Verifica si Google OAuth está configurado."""
        return bool(self.client_id and self.client_secret)

    def authenticate(
        self,
        code: str,
        redirect_uri: Optional[str] = None
    ) -> User:
        """
        Autentica un usuario con Google OAuth.

        Flujo:
        1. Intercambia el authorization code por tokens
        2. Obtiene información del usuario de Google
        3. Crea o actualiza el usuario en la base de datos
        4. Guarda los tokens de Google para uso futuro

        Args:
            code: Authorization code de Google (del frontend)
            redirect_uri: URI de redirección (debe coincidir con la usada en el frontend)

        Returns:
            User: Usuario autenticado

        Raises:
            GoogleAuthError: Si falla la autenticación
        """
        if not self._is_configured():
            raise GoogleAuthError(
                'Google OAuth no está configurado. '
                'Contacta al administrador.'
            )

        # Usar redirect_uri del parámetro o el configurado en settings
        redirect_uri = redirect_uri or self.redirect_uri

        if not redirect_uri:
            raise GoogleAuthError(
                'redirect_uri es requerido para el intercambio de tokens'
            )

        # 1. Intercambiar code por tokens
        tokens = self._exchange_code_for_tokens(code, redirect_uri)

        # 2. Obtener información del usuario
        user_info = self._get_user_info(tokens['access_token'])

        # 3. Crear o actualizar usuario
        user = self._get_or_create_user(user_info, tokens)

        logger.info(
            f"Usuario {user.email} autenticado via Google OAuth",
            extra={'user_id': str(user.uuid), 'google_id': user.google_id}
        )

        return user

    def _exchange_code_for_tokens(
        self,
        code: str,
        redirect_uri: str
    ) -> Dict[str, Any]:
        """
        Intercambia el authorization code por access y refresh tokens.

        Args:
            code: Authorization code de Google
            redirect_uri: URI de redirección

        Returns:
            Dict con access_token, refresh_token, expires_in, etc.

        Raises:
            GoogleAuthError: Si falla el intercambio
        """
        try:
            response = requests.post(
                self.TOKEN_URL,
                data={
                    'code': code,
                    'client_id': self.client_id,
                    'client_secret': self.client_secret,
                    'redirect_uri': redirect_uri,
                    'grant_type': 'authorization_code',
                },
                headers={
                    'Content-Type': 'application/x-www-form-urlencoded',
                },
                timeout=10
            )

            if response.status_code != 200:
                error_data = response.json()
                error_msg = error_data.get('error_description', error_data.get('error', 'Unknown error'))
                logger.error(f"Google token exchange failed: {error_msg}")
                raise GoogleAuthError(f'Error al obtener tokens de Google: {error_msg}')

            tokens = response.json()

            # Validar que tenemos los tokens necesarios
            if 'access_token' not in tokens:
                raise GoogleAuthError('No se recibió access_token de Google')

            logger.debug("Token exchange successful")
            return tokens

        except requests.RequestException as e:
            logger.error(f"Error de conexión con Google: {str(e)}")
            raise GoogleAuthError(
                'Error de conexión con Google. Intenta nuevamente.'
            ) from e

    def _get_user_info(self, access_token: str) -> Dict[str, Any]:
        """
        Obtiene información del usuario desde Google.

        Args:
            access_token: Token de acceso válido

        Returns:
            Dict con información del usuario (sub, email, name, picture, etc.)

        Raises:
            GoogleAuthError: Si falla la obtención de información
        """
        try:
            response = requests.get(
                self.USERINFO_URL,
                headers={
                    'Authorization': f'Bearer {access_token}',
                },
                timeout=10
            )

            if response.status_code != 200:
                logger.error(f"Failed to get user info: {response.text}")
                raise GoogleAuthError('Error al obtener información del usuario de Google')

            user_info = response.json()

            # Validar campos requeridos
            if 'sub' not in user_info:
                raise GoogleAuthError('Respuesta de Google incompleta: falta sub')

            if 'email' not in user_info:
                raise GoogleAuthError('Respuesta de Google incompleta: falta email')

            logger.debug(f"User info retrieved for: {user_info.get('email')}")
            return user_info

        except requests.RequestException as e:
            logger.error(f"Error obteniendo user info de Google: {str(e)}")
            raise GoogleAuthError(
                'Error de conexión con Google. Intenta nuevamente.'
            ) from e

    def _get_or_create_user(
        self,
        user_info: Dict[str, Any],
        tokens: Dict[str, Any]
    ) -> User:
        """
        Obtiene o crea un usuario basado en la información de Google.

        Lógica:
        1. Buscar por google_id (usuario ya vinculado)
        2. Buscar por email (usuario existente, vincular Google)
        3. Crear nuevo usuario

        Args:
            user_info: Información del usuario de Google
            tokens: Tokens de Google (access_token, refresh_token)

        Returns:
            User: Usuario existente o nuevo
        """
        google_id = user_info['sub']
        email = user_info['email'].lower()
        first_name = user_info.get('given_name', '')
        last_name = user_info.get('family_name', '')
        picture = user_info.get('picture', '')
        email_verified = user_info.get('email_verified', False)

        # 1. Buscar usuario por google_id
        try:
            user = User.objects.get(google_id=google_id)
            logger.debug(f"Found existing user by google_id: {user.email}")

            # Actualizar tokens
            self._update_user_tokens(user, tokens)

            # Actualizar información si cambió
            self._update_user_info(user, user_info)

            return user

        except User.DoesNotExist:
            pass

        # 2. Buscar usuario por email
        try:
            user = User.objects.get(email=email)
            logger.info(f"Linking Google account to existing user: {user.email}")

            # Vincular cuenta de Google
            user.google_id = google_id
            self._update_user_tokens(user, tokens)

            # Verificar email si Google lo confirma
            if email_verified and not user.is_verified:
                user.is_verified = True
                user.email_verified_at = timezone.now()

            user.save()
            return user

        except User.DoesNotExist:
            pass

        # 3. Crear nuevo usuario
        logger.info(f"Creating new user from Google: {email}")

        user = User.objects.create_user(
            email=email,
            first_name=first_name,
            last_name=last_name,
            google_id=google_id,
            is_verified=email_verified,
            email_verified_at=timezone.now() if email_verified else None,
        )

        # Guardar tokens
        self._update_user_tokens(user, tokens)

        return user

    def _update_user_tokens(self, user: User, tokens: Dict[str, Any]) -> None:
        """
        Actualiza los tokens de Google en el usuario.

        Args:
            user: Usuario a actualizar
            tokens: Dict con access_token y refresh_token
        """
        user.google_access_token = tokens.get('access_token', '')

        # refresh_token solo se envía en el primer intercambio
        # o cuando se usa access_type=offline con prompt=consent
        if 'refresh_token' in tokens:
            user.google_refresh_token = tokens['refresh_token']

        user.save(update_fields=['google_access_token', 'google_refresh_token', 'updated_at'])

    def _update_user_info(self, user: User, user_info: Dict[str, Any]) -> None:
        """
        Actualiza información del usuario si está vacía.

        Solo actualiza campos que estén vacíos para no sobreescribir
        datos que el usuario haya modificado manualmente.

        Args:
            user: Usuario a actualizar
            user_info: Información de Google
        """
        updated_fields = []

        if not user.first_name and user_info.get('given_name'):
            user.first_name = user_info['given_name']
            updated_fields.append('first_name')

        if not user.last_name and user_info.get('family_name'):
            user.last_name = user_info['family_name']
            updated_fields.append('last_name')

        # Verificar email si Google lo confirma y no está verificado
        if user_info.get('email_verified') and not user.is_verified:
            user.is_verified = True
            user.email_verified_at = timezone.now()
            updated_fields.extend(['is_verified', 'email_verified_at'])

        if updated_fields:
            updated_fields.append('updated_at')
            user.save(update_fields=updated_fields)

    def refresh_access_token(self, user: User) -> Optional[str]:
        """
        Refresca el access token de Google usando el refresh token.

        Args:
            user: Usuario con refresh_token guardado

        Returns:
            str: Nuevo access_token o None si falla

        Raises:
            GoogleAuthError: Si no hay refresh_token o falla el refresh
        """
        if not user.google_refresh_token:
            raise GoogleAuthError('El usuario no tiene refresh token de Google')

        try:
            response = requests.post(
                self.TOKEN_URL,
                data={
                    'client_id': self.client_id,
                    'client_secret': self.client_secret,
                    'refresh_token': user.google_refresh_token,
                    'grant_type': 'refresh_token',
                },
                timeout=10
            )

            if response.status_code != 200:
                error_data = response.json()
                error_msg = error_data.get('error_description', error_data.get('error', 'Unknown error'))
                logger.error(f"Google token refresh failed for {user.email}: {error_msg}")

                # Si el refresh token es inválido, limpiar tokens del usuario
                if error_data.get('error') == 'invalid_grant':
                    user.google_access_token = ''
                    user.google_refresh_token = ''
                    user.save(update_fields=['google_access_token', 'google_refresh_token'])
                    raise GoogleAuthError(
                        'La sesión de Google ha expirado. Vuelve a vincular tu cuenta.'
                    )

                raise GoogleAuthError(f'Error al refrescar token: {error_msg}')

            tokens = response.json()
            new_access_token = tokens.get('access_token')

            if new_access_token:
                user.google_access_token = new_access_token
                user.save(update_fields=['google_access_token', 'updated_at'])
                logger.debug(f"Token refreshed for user {user.email}")

            return new_access_token

        except requests.RequestException as e:
            logger.error(f"Error refreshing Google token: {str(e)}")
            raise GoogleAuthError('Error de conexión con Google') from e

    def revoke_tokens(self, user: User) -> bool:
        """
        Revoca los tokens de Google del usuario.

        Útil cuando el usuario quiere desvincular su cuenta de Google.

        Args:
            user: Usuario con tokens a revocar

        Returns:
            bool: True si se revocó correctamente
        """
        token = user.google_access_token or user.google_refresh_token

        if not token:
            logger.warning(f"No tokens to revoke for user {user.email}")
            return True

        try:
            response = requests.post(
                self.REVOKE_URL,
                params={'token': token},
                timeout=10
            )

            # Google retorna 200 si se revocó, 400 si ya estaba revocado
            if response.status_code in [200, 400]:
                # Limpiar tokens del usuario
                user.google_id = None
                user.google_access_token = ''
                user.google_refresh_token = ''
                user.save(update_fields=[
                    'google_id',
                    'google_access_token',
                    'google_refresh_token',
                    'updated_at'
                ])
                logger.info(f"Google tokens revoked for user {user.email}")
                return True

            logger.error(f"Failed to revoke Google tokens: {response.text}")
            return False

        except requests.RequestException as e:
            logger.error(f"Error revoking Google tokens: {str(e)}")
            return False

    def get_authorization_url(
        self,
        redirect_uri: Optional[str] = None,
        scopes: Optional[list] = None,
        state: Optional[str] = None,
        prompt: str = 'select_account'
    ) -> str:
        """
        Genera la URL de autorización de Google.

        Útil si el backend necesita generar la URL (no el frontend).

        Args:
            redirect_uri: URI de redirección
            scopes: Lista de scopes a solicitar
            state: Estado para CSRF protection
            prompt: Tipo de prompt ('none', 'consent', 'select_account')

        Returns:
            str: URL de autorización de Google
        """
        from urllib.parse import urlencode

        redirect_uri = redirect_uri or self.redirect_uri
        scopes = scopes or self.DEFAULT_SCOPES

        params = {
            'client_id': self.client_id,
            'redirect_uri': redirect_uri,
            'response_type': 'code',
            'scope': ' '.join(scopes),
            'access_type': 'offline',  # Para obtener refresh_token
            'prompt': prompt,
        }

        if state:
            params['state'] = state

        return f"https://accounts.google.com/o/oauth2/v2/auth?{urlencode(params)}"


# Instancia singleton para uso global
google_auth_service = GoogleAuthService()
