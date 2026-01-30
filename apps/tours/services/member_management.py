"""
Servicio para gestión de miembros del tour.

Centraliza la lógica de negocio relacionada con miembros.
"""

from django.db import transaction
from django.contrib.auth import get_user_model
from apps.tours.models import TourMember
import logging

logger = logging.getLogger(__name__)

User = get_user_model()


class MemberManagementService:
    """
    Servicio para gestión de miembros del tour.

    Maneja:
    - Invitación de miembros
    - Cambio de roles
    - Activación/desactivación
    - Transferencia de ownership
    - Notificaciones

    Ejemplo de uso:
        ```python
        service = MemberManagementService()
        member = service.add_member(
            tour=tour,
            user_email='user@example.com',
            role='admin'
        )
        ```
    """

    @transaction.atomic
    def add_member(self, tour, user_email, role='member', position='', notes=''):
        """
        Añade un miembro al tour.

        Args:
            tour: Tour al que añadir el miembro
            user_email: Email del usuario a añadir
            role: Rol del miembro (default: 'member')
            position: Posición/cargo (opcional)
            notes: Notas sobre el miembro (opcional)

        Returns:
            TourMember: Miembro creado

        Raises:
            ValueError: Si el usuario no existe o ya es miembro activo
        """
        # Verificar que el usuario existe
        try:
            user = User.objects.get(email=user_email)
        except User.DoesNotExist:
            raise ValueError(f"Usuario con email {user_email} no encontrado")

        # Verificar que no sea ya miembro activo
        existing_member = TourMember.objects.filter(
            tour=tour,
            user=user,
            is_active=True
        ).first()

        if existing_member:
            raise ValueError(f"El usuario {user_email} ya es miembro activo del tour")

        # Crear el miembro
        member = TourMember.objects.create(
            tour=tour,
            user=user,
            role=role,
            position=position,
            notes=notes,
            is_active=True
        )

        logger.info(
            f"Member {user_email} added to tour {tour.uuid}",
            extra={
                'tour_uuid': str(tour.uuid),
                'member_uuid': str(member.uuid),
                'role': role
            }
        )

        # TODO: Enviar notificación de invitación
        # self._send_invitation_notification(member)

        return member

    @transaction.atomic
    def bulk_add_members(self, tour, members_data):
        """
        Añade múltiples miembros al tour.

        Args:
            tour: Tour al que añadir miembros
            members_data: Lista de dicts con {email, role, position, notes}

        Returns:
            dict: {
                'created': [lista de miembros creados],
                'errors': [lista de errores]
            }
        """
        created_members = []
        errors = []

        for member_data in members_data:
            try:
                email = member_data.get('email')
                role = member_data.get('role', 'member')
                position = member_data.get('position', '')
                notes = member_data.get('notes', '')

                member = self.add_member(
                    tour=tour,
                    user_email=email,
                    role=role,
                    position=position,
                    notes=notes
                )

                created_members.append(member)

            except Exception as e:
                errors.append({
                    'email': member_data.get('email'),
                    'error': str(e)
                })
                logger.warning(
                    f"Failed to add member {member_data.get('email')} to tour {tour.uuid}: {str(e)}",
                    extra={'tour_uuid': str(tour.uuid)}
                )

        return {
            'created': created_members,
            'errors': errors
        }

    def remove_member(self, member):
        """
        Elimina (desactiva) un miembro del tour.

        Args:
            member: TourMember a eliminar

        Raises:
            ValueError: Si se intenta eliminar al tour_manager
        """
        if member.role == 'tour_manager':
            raise ValueError("No se puede eliminar al Tour Manager")

        member.deactivate()

        logger.info(
            f"Member {member.user.email} removed from tour {member.tour.uuid}",
            extra={
                'tour_uuid': str(member.tour.uuid),
                'member_uuid': str(member.uuid)
            }
        )

        # TODO: Enviar notificación de eliminación
        # self._send_removal_notification(member)

    def change_member_role(self, member, new_role, changed_by):
        """
        Cambia el rol de un miembro.

        Args:
            member: TourMember a modificar
            new_role: Nuevo rol
            changed_by: Usuario que realiza el cambio

        Raises:
            ValueError: Si el rol no es válido o no se permite el cambio
        """
        old_role = member.role

        # Validar que no se intente cambiar el rol del tour_manager
        if old_role == 'tour_manager':
            raise ValueError(
                "No se puede cambiar el rol del Tour Manager. "
                "Usa transfer_ownership para transferir la propiedad."
            )

        # Validar que el nuevo rol no sea tour_manager
        if new_role == 'tour_manager':
            raise ValueError(
                "No se puede asignar el rol de Tour Manager. "
                "Usa transfer_ownership para transferir la propiedad."
            )

        # Cambiar rol
        member.change_role(new_role)

        logger.info(
            f"Member {member.user.email} role changed from {old_role} to {new_role}",
            extra={
                'tour_uuid': str(member.tour.uuid),
                'member_uuid': str(member.uuid),
                'changed_by': changed_by.email
            }
        )

        # TODO: Enviar notificación de cambio de rol
        # self._send_role_change_notification(member, old_role, new_role)

    @transaction.atomic
    def transfer_ownership(self, tour, new_owner, current_owner):
        """
        Transfiere la propiedad del tour a otro miembro.

        Args:
            tour: Tour a transferir
            new_owner: Usuario que será el nuevo owner
            current_owner: Usuario actual owner (para validación)

        Raises:
            ValueError: Si el nuevo owner no es miembro del tour
        """
        # Verificar que el current_owner sea realmente el owner
        if tour.owner != current_owner:
            raise ValueError("Solo el owner actual puede transferir la propiedad")

        # Verificar que el new_owner sea miembro del tour
        new_owner_member = TourMember.objects.filter(
            tour=tour,
            user=new_owner,
            is_active=True
        ).first()

        if not new_owner_member:
            raise ValueError("El nuevo owner debe ser miembro activo del tour")

        # Cambiar role del actual tour_manager a admin
        current_manager = TourMember.objects.get(
            tour=tour,
            user=current_owner,
            role='tour_manager'
        )
        current_manager.role = 'admin'
        current_manager.save(update_fields=['role'])

        # Cambiar role del nuevo owner a tour_manager
        new_owner_member.role = 'tour_manager'
        new_owner_member.position = 'Tour Manager'
        new_owner_member.save(update_fields=['role', 'position'])

        # Actualizar owner en el tour
        tour.owner = new_owner
        tour.save(update_fields=['owner'])

        logger.info(
            f"Tour {tour.uuid} ownership transferred from {current_owner.email} to {new_owner.email}",
            extra={
                'tour_uuid': str(tour.uuid),
                'old_owner': current_owner.email,
                'new_owner': new_owner.email
            }
        )

        # TODO: Enviar notificaciones
        # self._send_ownership_transfer_notification(tour, current_owner, new_owner)

    def get_member_permissions(self, member):
        """
        Obtiene los permisos de un miembro.

        Args:
            member: TourMember

        Returns:
            dict: Diccionario con permisos
        """
        permissions = {
            'can_view': True,  # Todos los miembros pueden ver
            'can_edit_tour': member.is_admin,
            'can_edit_events': member.can_edit,
            'can_manage_members': member.is_admin,
            'can_delete_tour': member.is_tour_manager,
            'can_manage_billing': member.is_tour_manager,
        }

        return permissions

    def get_active_members_by_role(self, tour):
        """
        Obtiene miembros activos agrupados por rol.

        Args:
            tour: Tour

        Returns:
            dict: {
                'tour_manager': [miembros],
                'admin': [miembros],
                'member': [miembros],
                'viewer': [miembros]
            }
        """
        members = TourMember.objects.filter(
            tour=tour,
            is_active=True
        ).select_related('user')

        grouped = {
            'tour_manager': [],
            'admin': [],
            'member': [],
            'viewer': []
        }

        for member in members:
            grouped[member.role].append(member)

        return grouped

    def _send_invitation_notification(self, member):
        """
        Envía notificación de invitación al nuevo miembro.

        Args:
            member: TourMember invitado

        TODO: Implementar envío de notificación
        """
        # TODO: Implementar con sistema de notificaciones
        logger.info(
            f"Invitation notification should be sent to {member.user.email}",
            extra={'member_uuid': str(member.uuid)}
        )

    def _send_removal_notification(self, member):
        """
        Envía notificación de eliminación al miembro removido.

        Args:
            member: TourMember removido

        TODO: Implementar envío de notificación
        """
        # TODO: Implementar con sistema de notificaciones
        logger.info(
            f"Removal notification should be sent to {member.user.email}",
            extra={'member_uuid': str(member.uuid)}
        )

    def _send_role_change_notification(self, member, old_role, new_role):
        """
        Envía notificación de cambio de rol.

        Args:
            member: TourMember
            old_role: Rol anterior
            new_role: Rol nuevo

        TODO: Implementar envío de notificación
        """
        # TODO: Implementar con sistema de notificaciones
        logger.info(
            f"Role change notification should be sent to {member.user.email}",
            extra={
                'member_uuid': str(member.uuid),
                'old_role': old_role,
                'new_role': new_role
            }
        )

    def _send_ownership_transfer_notification(self, tour, old_owner, new_owner):
        """
        Envía notificaciones de transferencia de propiedad.

        Args:
            tour: Tour
            old_owner: Antiguo propietario
            new_owner: Nuevo propietario

        TODO: Implementar envío de notificaciones
        """
        # TODO: Implementar con sistema de notificaciones
        logger.info(
            f"Ownership transfer notifications should be sent for tour {tour.uuid}",
            extra={
                'tour_uuid': str(tour.uuid),
                'old_owner': old_owner.email,
                'new_owner': new_owner.email
            }
        )
