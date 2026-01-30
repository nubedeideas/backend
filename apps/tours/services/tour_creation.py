"""
Servicio para creación y gestión de tours.

Centraliza la lógica de negocio relacionada con la creación de tours.
"""

from django.db import transaction
from django.contrib.auth import get_user_model
from apps.tours.models import Tour, TourMember
from .spotify_integration import SpotifyIntegrationService
import logging

logger = logging.getLogger(__name__)

User = get_user_model()


class TourCreationService:
    """
    Servicio para creación de tours.

    Maneja la lógica completa de creación de tours incluyendo:
    - Creación del tour
    - Asignación del owner como tour_manager
    - Integración con Spotify (opcional)
    - Creación de Google Sheet (opcional)
    - Notificaciones iniciales

    Ejemplo de uso:
        ```python
        service = TourCreationService()
        tour = service.create_tour(
            owner=user,
            tour_data={
                'name': 'World Tour 2024',
                'artist_name': 'Artist Name',
                'start_date': '2024-01-01',
                'end_date': '2024-12-31',
            },
            fetch_spotify_data=True,
            create_google_sheet=True
        )
        ```
    """

    def __init__(self):
        """
        Inicializa el servicio.
        """
        self.spotify_service = SpotifyIntegrationService()

    @transaction.atomic
    def create_tour(
        self,
        owner,
        tour_data,
        fetch_spotify_data=False,
        create_google_sheet=False,
        invite_members=None
    ):
        """
        Crea un nuevo tour con toda la configuración inicial.

        Args:
            owner: Usuario propietario del tour
            tour_data: Diccionario con datos del tour
            fetch_spotify_data: Si True, obtiene datos de Spotify
            create_google_sheet: Si True, crea Google Sheet asociada
            invite_members: Lista de emails para invitar como miembros

        Returns:
            Tour: Tour creado

        Raises:
            ValidationError: Si la validación falla
        """
        # 1. Crear el tour
        tour = Tour.objects.create(owner=owner, **tour_data)

        logger.info(
            f"Tour created: {tour.uuid}",
            extra={'tour_uuid': str(tour.uuid), 'owner_id': owner.id}
        )

        # 2. Crear TourMember para el owner
        self._create_owner_membership(tour, owner)

        # 3. Integración con Spotify (opcional)
        if fetch_spotify_data and tour.spotify_artist_url:
            try:
                self.spotify_service.sync_artist_data(tour)
            except Exception as e:
                logger.error(
                    f"Failed to sync Spotify data for tour {tour.uuid}: {str(e)}",
                    extra={'tour_uuid': str(tour.uuid)}
                )

        # 4. Crear Google Sheet (opcional)
        if create_google_sheet:
            try:
                self._create_google_sheet(tour)
            except Exception as e:
                logger.error(
                    f"Failed to create Google Sheet for tour {tour.uuid}: {str(e)}",
                    extra={'tour_uuid': str(tour.uuid)}
                )

        # 5. Invitar miembros iniciales (opcional)
        if invite_members:
            self._invite_initial_members(tour, invite_members)

        return tour

    def _create_owner_membership(self, tour, owner):
        """
        Crea el TourMember para el propietario del tour.

        Args:
            tour: Tour creado
            owner: Usuario propietario

        Returns:
            TourMember: Membresía creada
        """
        member = TourMember.objects.create(
            tour=tour,
            user=owner,
            role='tour_manager',
            position='Tour Manager',
            is_active=True
        )

        logger.info(
            f"Owner membership created for tour {tour.uuid}",
            extra={'tour_uuid': str(tour.uuid), 'member_uuid': str(member.uuid)}
        )

        return member

    def _create_google_sheet(self, tour):
        """
        Crea una Google Sheet asociada al tour.

        Args:
            tour: Tour para crear la sheet

        TODO: Implementar integración con Google Sheets API
        """
        # TODO: Implementar integración con Google Sheets
        logger.info(
            f"Google Sheet creation requested for tour {tour.uuid}",
            extra={'tour_uuid': str(tour.uuid)}
        )

        # Placeholder para implementación futura
        # from integrations.google.sheets import create_tour_sheet
        # sheet_id = create_tour_sheet(tour)
        # tour.google_sheet_id = sheet_id
        # tour.save(update_fields=['google_sheet_id'])

    def _invite_initial_members(self, tour, member_emails):
        """
        Invita miembros iniciales al tour.

        Args:
            tour: Tour creado
            member_emails: Lista de emails de usuarios a invitar

        Returns:
            list: Lista de TourMembers creados
        """
        created_members = []

        for email_data in member_emails:
            # email_data puede ser string o dict con {email, role, position}
            if isinstance(email_data, str):
                email = email_data
                role = 'member'
                position = ''
            else:
                email = email_data.get('email')
                role = email_data.get('role', 'member')
                position = email_data.get('position', '')

            try:
                user = User.objects.get(email=email)

                member = TourMember.objects.create(
                    tour=tour,
                    user=user,
                    role=role,
                    position=position,
                    is_active=True
                )

                created_members.append(member)

                logger.info(
                    f"Member {email} invited to tour {tour.uuid}",
                    extra={'tour_uuid': str(tour.uuid), 'member_email': email}
                )

            except User.DoesNotExist:
                logger.warning(
                    f"User {email} not found for tour invitation {tour.uuid}",
                    extra={'tour_uuid': str(tour.uuid), 'email': email}
                )

        return created_members

    @transaction.atomic
    def duplicate_tour(self, tour, new_name=None, new_dates=None):
        """
        Duplica un tour existente.

        Args:
            tour: Tour a duplicar
            new_name: Nuevo nombre (opcional, usa "{nombre} (copia)" si no se proporciona)
            new_dates: Dict con start_date y end_date (opcional)

        Returns:
            Tour: Tour duplicado
        """
        # Preparar datos para el nuevo tour
        tour_data = {
            'name': new_name or f"{tour.name} (copia)",
            'description': tour.description,
            'artist_name': tour.artist_name,
            'genre': tour.genre,
            'start_date': new_dates.get('start_date') if new_dates else tour.start_date,
            'end_date': new_dates.get('end_date') if new_dates else tour.end_date,
            'budget': tour.budget,
            'currency': tour.currency,
            'team_size': tour.team_size,
            'notes': tour.notes,
            'tags': tour.tags,
            'settings': tour.settings,
            'enable_notifications': tour.enable_notifications,
            'notification_channels': tour.notification_channels,
        }

        # Crear nuevo tour
        new_tour = self.create_tour(
            owner=tour.owner,
            tour_data=tour_data,
            fetch_spotify_data=False  # Reutilizar datos de Spotify
        )

        # Copiar datos de Spotify si existen
        if tour.has_spotify_integration:
            new_tour.spotify_artist_id = tour.spotify_artist_id
            new_tour.spotify_artist_url = tour.spotify_artist_url
            new_tour.spotify_image_url = tour.spotify_image_url
            new_tour.spotify_followers = tour.spotify_followers
            new_tour.spotify_synced_at = tour.spotify_synced_at
            new_tour.save(update_fields=[
                'spotify_artist_id', 'spotify_artist_url',
                'spotify_image_url', 'spotify_followers', 'spotify_synced_at'
            ])

        logger.info(
            f"Tour {tour.uuid} duplicated to {new_tour.uuid}",
            extra={
                'original_tour_uuid': str(tour.uuid),
                'new_tour_uuid': str(new_tour.uuid)
            }
        )

        return new_tour

    def archive_tour(self, tour):
        """
        Archiva un tour (soft delete).

        Args:
            tour: Tour a archivar
        """
        tour.delete()  # Soft delete gracias a BaseModel

        logger.info(
            f"Tour {tour.uuid} archived",
            extra={'tour_uuid': str(tour.uuid)}
        )

    def restore_tour(self, tour):
        """
        Restaura un tour archivado.

        Args:
            tour: Tour a restaurar
        """
        tour.restore()

        logger.info(
            f"Tour {tour.uuid} restored",
            extra={'tour_uuid': str(tour.uuid)}
        )
