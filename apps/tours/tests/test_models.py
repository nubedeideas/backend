"""
Tests para los modelos Tour y TourMember.
"""

import pytest
from datetime import date, timedelta
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from apps.tours.models import Tour, TourMember
from .factories import (
    UserFactory,
    TourFactory,
    TourMemberFactory,
    ActiveTourFactory,
    TourWithSpotifyFactory
)


@pytest.mark.django_db
class TestTourModel:
    """
    Tests para el modelo Tour.
    """

    def test_create_tour_success(self):
        """Test: Crear tour exitosamente"""
        user = UserFactory()
        tour = TourFactory(owner=user)

        assert tour.uuid is not None
        assert tour.owner == user
        assert tour.status == 'draft'
        assert tour.is_deleted is False

    def test_tour_str_representation(self):
        """Test: Representación en string del tour"""
        tour = TourFactory(name='World Tour 2024', artist_name='Test Artist')

        assert str(tour) == 'World Tour 2024 - Test Artist'

    def test_tour_duration_days(self):
        """Test: Cálculo de duración en días"""
        start = date.today()
        end = start + timedelta(days=30)

        tour = TourFactory(start_date=start, end_date=end)

        assert tour.duration_days == 30

    def test_tour_is_active_property(self):
        """Test: Propiedad is_active"""
        active_tour = ActiveTourFactory()
        draft_tour = TourFactory()

        assert active_tour.is_active is True
        assert draft_tour.is_active is False

    def test_tour_has_spotify_integration(self):
        """Test: Verificación de integración Spotify"""
        tour_with_spotify = TourWithSpotifyFactory()
        tour_without_spotify = TourFactory()

        assert tour_with_spotify.has_spotify_integration is True
        assert tour_without_spotify.has_spotify_integration is False

    def test_tour_activate(self):
        """Test: Activar tour"""
        tour = TourFactory()

        assert tour.status == 'draft'

        tour.activate()

        assert tour.status == 'active'

    def test_tour_complete(self):
        """Test: Completar tour"""
        tour = ActiveTourFactory()

        tour.complete()

        assert tour.status == 'completed'

    def test_tour_cancel(self):
        """Test: Cancelar tour"""
        tour = ActiveTourFactory()

        tour.cancel()

        assert tour.status == 'cancelled'

    def test_tour_validation_end_date_before_start_date(self):
        """Test: Validación de fechas (end_date < start_date)"""
        with pytest.raises(ValidationError) as exc_info:
            tour = Tour(
                owner=UserFactory(),
                name='Invalid Tour',
                artist_name='Artist',
                start_date=date.today(),
                end_date=date.today() - timedelta(days=1)  # Fecha inválida
            )
            tour.full_clean()

        assert 'end_date' in exc_info.value.message_dict

    def test_tour_soft_delete(self):
        """Test: Soft delete del tour"""
        tour = TourFactory()

        assert tour.is_deleted is False

        tour.delete()

        assert tour.is_deleted is True
        assert tour.deleted_at is not None

    def test_tour_restore(self):
        """Test: Restaurar tour eliminado"""
        tour = TourFactory()
        tour.delete()

        assert tour.is_deleted is True

        tour.restore()

        assert tour.is_deleted is False
        assert tour.deleted_at is None


@pytest.mark.django_db
class TestTourMemberModel:
    """
    Tests para el modelo TourMember.
    """

    def test_create_tour_member_success(self):
        """Test: Crear miembro de tour exitosamente"""
        tour = TourFactory()
        user = UserFactory()

        member = TourMemberFactory(tour=tour, user=user, role='member')

        assert member.uuid is not None
        assert member.tour == tour
        assert member.user == user
        assert member.role == 'member'
        assert member.is_active is True

    def test_tour_member_str_representation(self):
        """Test: Representación en string del miembro"""
        member = TourMemberFactory(
            user__email='test@example.com',
            role='admin',
            tour__name='Test Tour'
        )

        str_repr = str(member)

        assert 'test@example.com' in str_repr
        assert 'Administrador' in str_repr
        assert 'Test Tour' in str_repr

    def test_tour_member_unique_together(self):
        """Test: No permitir duplicados (tour + user)"""
        tour = TourFactory()
        user = UserFactory()

        # Crear primer miembro
        TourMemberFactory(tour=tour, user=user)

        # Intentar crear duplicado debe fallar en validación
        with pytest.raises(ValidationError):
            duplicate = TourMember(tour=tour, user=user, role='admin')
            duplicate.full_clean()

    def test_tour_member_is_tour_manager(self):
        """Test: Propiedad is_tour_manager"""
        manager = TourMemberFactory(role='tour_manager')
        member = TourMemberFactory(role='member')

        assert manager.is_tour_manager is True
        assert member.is_tour_manager is False

    def test_tour_member_is_admin(self):
        """Test: Propiedad is_admin"""
        manager = TourMemberFactory(role='tour_manager')
        admin = TourMemberFactory(role='admin')
        member = TourMemberFactory(role='member')
        viewer = TourMemberFactory(role='viewer')

        assert manager.is_admin is True
        assert admin.is_admin is True
        assert member.is_admin is False
        assert viewer.is_admin is False

    def test_tour_member_can_edit(self):
        """Test: Propiedad can_edit"""
        manager = TourMemberFactory(role='tour_manager')
        admin = TourMemberFactory(role='admin')
        member = TourMemberFactory(role='member')
        viewer = TourMemberFactory(role='viewer')

        assert manager.can_edit is True
        assert admin.can_edit is True
        assert member.can_edit is True
        assert viewer.can_edit is False

    def test_tour_member_can_view_only(self):
        """Test: Propiedad can_view_only"""
        viewer = TourMemberFactory(role='viewer')
        member = TourMemberFactory(role='member')

        assert viewer.can_view_only is True
        assert member.can_view_only is False

    def test_tour_member_deactivate(self):
        """Test: Desactivar miembro"""
        member = TourMemberFactory(is_active=True)

        member.deactivate()

        assert member.is_active is False
        assert member.left_at is not None

    def test_tour_member_reactivate(self):
        """Test: Reactivar miembro"""
        member = TourMemberFactory(is_active=False)
        member.left_at = date.today()
        member.save()

        member.reactivate()

        assert member.is_active is True
        assert member.left_at is None

    def test_tour_member_change_role(self):
        """Test: Cambiar rol de miembro"""
        member = TourMemberFactory(role='member')

        member.change_role('admin')

        assert member.role == 'admin'

    def test_tour_member_change_role_invalid(self):
        """Test: Cambiar rol con valor inválido"""
        member = TourMemberFactory(role='member')

        with pytest.raises(ValueError):
            member.change_role('invalid_role')
