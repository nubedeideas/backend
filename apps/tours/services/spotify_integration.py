"""
Servicio de integración con Spotify API.

Maneja la sincronización de datos de artistas desde Spotify.
"""

from django.utils import timezone
from django.conf import settings
import logging
import re

logger = logging.getLogger(__name__)


class SpotifyIntegrationService:
    """
    Servicio para integración con Spotify API.

    Maneja:
    - Extracción de ID de artista desde URL
    - Obtención de datos del artista
    - Sincronización de información
    - Cache de datos

    Ejemplo de uso:
        ```python
        service = SpotifyIntegrationService()
        service.sync_artist_data(tour)
        ```
    """

    def __init__(self):
        """
        Inicializa el servicio.
        """
        self.client_id = settings.SPOTIFY_CLIENT_ID
        self.client_secret = settings.SPOTIFY_CLIENT_SECRET
        self._access_token = None

    def sync_artist_data(self, tour):
        """
        Sincroniza datos del artista desde Spotify.

        Args:
            tour: Tour con spotify_artist_url configurada

        Returns:
            bool: True si la sincronización fue exitosa

        Raises:
            ValueError: Si no hay URL de Spotify configurada
        """
        if not tour.spotify_artist_url:
            raise ValueError("Tour no tiene spotify_artist_url configurada")

        # Extraer ID del artista de la URL
        artist_id = self.extract_artist_id(tour.spotify_artist_url)

        if not artist_id:
            logger.error(
                f"Could not extract artist ID from URL: {tour.spotify_artist_url}",
                extra={'tour_uuid': str(tour.uuid)}
            )
            return False

        # Obtener datos del artista
        artist_data = self.get_artist_data(artist_id)

        if not artist_data:
            logger.error(
                f"Could not fetch artist data for ID: {artist_id}",
                extra={'tour_uuid': str(tour.uuid)}
            )
            return False

        # Actualizar tour con datos de Spotify
        self._update_tour_with_spotify_data(tour, artist_data)

        logger.info(
            f"Spotify data synced for tour {tour.uuid}",
            extra={'tour_uuid': str(tour.uuid), 'artist_id': artist_id}
        )

        return True

    def extract_artist_id(self, spotify_url):
        """
        Extrae el ID del artista desde una URL de Spotify.

        Args:
            spotify_url: URL del artista en Spotify

        Returns:
            str: ID del artista o None

        Ejemplo:
            >>> extract_artist_id('https://open.spotify.com/artist/6eUKZXaKkcviH0Ku9w2n3V')
            '6eUKZXaKkcviH0Ku9w2n3V'
        """
        # Patrón: https://open.spotify.com/artist/{artist_id}
        pattern = r'spotify\.com/artist/([a-zA-Z0-9]+)'
        match = re.search(pattern, spotify_url)

        if match:
            return match.group(1)

        return None

    def get_artist_data(self, artist_id):
        """
        Obtiene datos del artista desde Spotify API.

        Args:
            artist_id: ID del artista en Spotify

        Returns:
            dict: Datos del artista o None si falla

        TODO: Implementar integración real con Spotify API
        """
        # TODO: Implementar llamada real a Spotify API
        # Por ahora retornamos datos mock

        logger.info(
            f"Fetching Spotify data for artist: {artist_id}",
            extra={'artist_id': artist_id}
        )

        # Mock data (reemplazar con llamada real a API)
        mock_data = {
            'id': artist_id,
            'name': 'Artist Name',
            'genres': ['rock', 'alternative'],
            'followers': {
                'total': 1000000
            },
            'images': [
                {
                    'url': 'https://i.scdn.co/image/ab6761610000e5eb...',
                    'height': 640,
                    'width': 640
                }
            ],
            'external_urls': {
                'spotify': f'https://open.spotify.com/artist/{artist_id}'
            }
        }

        return mock_data

        # Implementación real (comentada):
        """
        try:
            # Obtener access token si no lo tenemos
            if not self._access_token:
                self._authenticate()

            # Llamar a Spotify API
            import requests
            headers = {
                'Authorization': f'Bearer {self._access_token}'
            }
            response = requests.get(
                f'https://api.spotify.com/v1/artists/{artist_id}',
                headers=headers,
                timeout=10
            )

            if response.status_code == 200:
                return response.json()
            else:
                logger.error(
                    f"Spotify API error: {response.status_code}",
                    extra={'artist_id': artist_id, 'status': response.status_code}
                )
                return None

        except Exception as e:
            logger.error(
                f"Error fetching Spotify data: {str(e)}",
                extra={'artist_id': artist_id}
            )
            return None
        """

    def _authenticate(self):
        """
        Autentica con Spotify API y obtiene access token.

        TODO: Implementar autenticación real
        """
        # TODO: Implementar OAuth 2.0 Client Credentials Flow
        logger.info("Authenticating with Spotify API")

        # Mock token (reemplazar con autenticación real)
        self._access_token = "mock_access_token"

        # Implementación real (comentada):
        """
        import requests
        import base64

        auth_string = f"{self.client_id}:{self.client_secret}"
        auth_bytes = auth_string.encode('utf-8')
        auth_base64 = base64.b64encode(auth_bytes).decode('utf-8')

        headers = {
            'Authorization': f'Basic {auth_base64}',
            'Content-Type': 'application/x-www-form-urlencoded'
        }
        data = {'grant_type': 'client_credentials'}

        response = requests.post(
            'https://accounts.spotify.com/api/token',
            headers=headers,
            data=data,
            timeout=10
        )

        if response.status_code == 200:
            self._access_token = response.json()['access_token']
        else:
            raise Exception(f"Spotify auth failed: {response.status_code}")
        """

    def _update_tour_with_spotify_data(self, tour, artist_data):
        """
        Actualiza el tour con datos de Spotify.

        Args:
            tour: Tour a actualizar
            artist_data: Datos del artista desde Spotify
        """
        tour.spotify_artist_id = artist_data.get('id')
        tour.spotify_artist_url = artist_data.get('external_urls', {}).get('spotify')

        # Obtener imagen más grande
        images = artist_data.get('images', [])
        if images:
            tour.spotify_image_url = images[0].get('url')

        # Obtener número de seguidores
        followers = artist_data.get('followers', {})
        tour.spotify_followers = followers.get('total', 0)

        # Si no tiene género configurado, usar el de Spotify
        if not tour.genre and artist_data.get('genres'):
            tour.genre = artist_data.get('genres')[0]

        # Actualizar timestamp de sincronización
        tour.spotify_synced_at = timezone.now()

        tour.save(update_fields=[
            'spotify_artist_id',
            'spotify_artist_url',
            'spotify_image_url',
            'spotify_followers',
            'genre',
            'spotify_synced_at'
        ])

    def should_sync(self, tour):
        """
        Determina si se debe sincronizar con Spotify.

        Sincroniza si:
        - Nunca se ha sincronizado
        - Última sincronización fue hace más de 7 días

        Args:
            tour: Tour a verificar

        Returns:
            bool: True si se debe sincronizar
        """
        if not tour.spotify_synced_at:
            return True

        # Sincronizar si han pasado más de 7 días
        days_since_sync = (timezone.now() - tour.spotify_synced_at).days
        return days_since_sync > 7
