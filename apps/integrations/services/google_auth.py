"""
Servicio de autenticación OAuth2 con Google APIs.

Gestiona credenciales, refresh de tokens y construcción de clientes API.
"""

import logging
from typing import Optional

from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from google.auth.exceptions import RefreshError
from googleapiclient.discovery import build, Resource
from django.conf import settings

logger = logging.getLogger(__name__)


class GoogleAuthError(Exception):
    """Error de autenticación con Google."""
    pass


class GoogleAuthService:
    """
    Gestiona autenticación OAuth2 con Google APIs.

    Responsabilidades:
    - Obtener credenciales válidas del usuario
    - Refrescar tokens expirados automáticamente
    - Construir clientes para Calendar y People APIs

    Uso:
        auth = GoogleAuthService(user)
        calendar_service = auth.get_calendar_service()
        people_service = auth.get_people_service()
    """

    SCOPES = [
        'https://www.googleapis.com/auth/calendar.readonly',
        'https://www.googleapis.com/auth/calendar.events',
        'https://www.googleapis.com/auth/contacts.readonly',
    ]

    def __init__(self, user):
        """
        Inicializa el servicio de autenticación.

        Args:
            user: Usuario de Django con tokens de Google
        """
        self.user = user
        self._credentials: Optional[Credentials] = None

    def get_credentials(self) -> Credentials:
        """
        Obtiene credenciales válidas, refrescando si es necesario.

        Returns:
            Credentials: Credenciales OAuth2 válidas

        Raises:
            GoogleAuthError: Si no hay tokens o no se pueden refrescar
        """
        if not self.user.google_access_token:
            raise GoogleAuthError(
                f"Usuario {self.user.id} no tiene tokens de Google. "
                "Debe completar el flujo OAuth primero."
            )

        # Reutilizar credenciales si ya están cargadas y válidas
        if self._credentials and not self._credentials.expired:
            return self._credentials

        self._credentials = Credentials(
            token=self.user.google_access_token,
            refresh_token=self.user.google_refresh_token,
            token_uri='https://oauth2.googleapis.com/token',
            client_id=settings.GOOGLE_CLIENT_ID,
            client_secret=settings.GOOGLE_CLIENT_SECRET,
            scopes=self.SCOPES
        )

        # Refrescar si está expirado
        if self._credentials.expired and self._credentials.refresh_token:
            try:
                logger.info(f"Refrescando token de Google para usuario {self.user.id}")
                self._credentials.refresh(Request())

                # Guardar nuevos tokens en la base de datos
                self.user.google_access_token = self._credentials.token
                if self._credentials.refresh_token:
                    self.user.google_refresh_token = self._credentials.refresh_token
                self.user.save(update_fields=[
                    'google_access_token',
                    'google_refresh_token'
                ])

                logger.info(f"Token refrescado exitosamente para usuario {self.user.id}")

            except RefreshError as e:
                logger.error(
                    f"Error refrescando token para usuario {self.user.id}: {e}"
                )
                # Limpiar tokens inválidos
                self.user.google_access_token = ''
                self.user.google_refresh_token = ''
                self.user.save(update_fields=[
                    'google_access_token',
                    'google_refresh_token'
                ])
                raise GoogleAuthError(
                    "Token de Google expirado y no se pudo refrescar. "
                    "El usuario debe volver a conectar su cuenta de Google."
                ) from e

        return self._credentials

    def get_calendar_service(self) -> Resource:
        """
        Retorna cliente de Google Calendar API v3.

        Returns:
            Resource: Cliente de Calendar API

        Raises:
            GoogleAuthError: Si falla la autenticación
        """
        creds = self.get_credentials()
        return build('calendar', 'v3', credentials=creds, cache_discovery=False)

    def get_people_service(self) -> Resource:
        """
        Retorna cliente de Google People API v1.

        Returns:
            Resource: Cliente de People API

        Raises:
            GoogleAuthError: Si falla la autenticación
        """
        creds = self.get_credentials()
        return build('people', 'v1', credentials=creds, cache_discovery=False)

    def is_authenticated(self) -> bool:
        """
        Verifica si el usuario tiene autenticación válida con Google.

        Returns:
            bool: True si tiene tokens válidos
        """
        try:
            self.get_credentials()
            return True
        except GoogleAuthError:
            return False

    def revoke_access(self) -> bool:
        """
        Revoca el acceso de Google para este usuario.

        Limpia los tokens almacenados. El usuario deberá
        volver a autorizar la aplicación.

        Returns:
            bool: True si se revocó exitosamente
        """
        try:
            self.user.google_access_token = ''
            self.user.google_refresh_token = ''
            self.user.google_id = ''
            self.user.save(update_fields=[
                'google_access_token',
                'google_refresh_token',
                'google_id'
            ])
            logger.info(f"Acceso de Google revocado para usuario {self.user.id}")
            return True
        except Exception as e:
            logger.error(f"Error revocando acceso de Google: {e}")
            return False
