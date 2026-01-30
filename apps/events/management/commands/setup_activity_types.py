"""
Management command para crear los tipos de actividad por defecto.

Uso:
    python manage.py setup_activity_types              # Para todos los usuarios
    python manage.py setup_activity_types --user=email # Para un usuario específico
    python manage.py setup_activity_types --reset      # Resetear tipos del sistema
"""

from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model

from apps.events.signals import (
    DEFAULT_ACTIVITY_TYPES,
    create_default_activity_types_for_user
)
from apps.events.models import ActivityType

User = get_user_model()


class Command(BaseCommand):
    """Comando para configurar los tipos de actividad por defecto."""

    help = 'Crea los tipos de actividad por defecto para usuarios'

    def add_arguments(self, parser):
        parser.add_argument(
            '--user',
            type=str,
            help='Email del usuario específico para crear tipos'
        )
        parser.add_argument(
            '--reset',
            action='store_true',
            help='Resetea los tipos del sistema a sus valores por defecto'
        )
        parser.add_argument(
            '--list',
            action='store_true',
            help='Lista los tipos de actividad disponibles'
        )

    def handle(self, *args, **options):
        """Ejecuta el comando."""

        if options['list']:
            self._list_activity_types()
            return

        if options['reset']:
            self._reset_system_types()
            return

        if options['user']:
            self._setup_for_user(options['user'])
        else:
            self._setup_for_all_users()

    def _list_activity_types(self):
        """Lista todos los tipos de actividad por defecto."""
        self.stdout.write('\nTipos de actividad por defecto:\n')
        self.stdout.write('=' * 60 + '\n')

        current_category = None
        for type_data in DEFAULT_ACTIVITY_TYPES:
            if type_data['category'] != current_category:
                current_category = type_data['category']
                category_name = dict(ActivityType.CATEGORY_CHOICES).get(
                    current_category, current_category
                )
                self.stdout.write(f'\n{category_name.upper()}\n')
                self.stdout.write('-' * 40 + '\n')

            self.stdout.write(
                f"  {type_data['code']:20} - {type_data['name']}\n"
            )

        self.stdout.write(f'\nTotal: {len(DEFAULT_ACTIVITY_TYPES)} tipos\n')

    def _setup_for_user(self, email):
        """Configura tipos para un usuario específico."""
        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            self.stderr.write(
                self.style.ERROR(f'Usuario no encontrado: {email}')
            )
            return

        self.stdout.write(f'Configurando tipos de actividad para {email}...\n')

        created_types = create_default_activity_types_for_user(user)

        if created_types:
            self.stdout.write(
                self.style.SUCCESS(
                    f'  Creados {len(created_types)} tipos de actividad'
                )
            )
            for at in created_types:
                self.stdout.write(f'    - {at.name} ({at.code})')
        else:
            self.stdout.write(
                self.style.WARNING('  El usuario ya tiene todos los tipos')
            )

    def _setup_for_all_users(self):
        """Configura tipos para todos los usuarios."""
        self.stdout.write('Configurando tipos de actividad para todos los usuarios...\n')

        users = User.objects.filter(is_active=True)
        total_users = users.count()
        users_updated = 0
        types_created = 0

        for user in users:
            created = create_default_activity_types_for_user(user)
            if created:
                users_updated += 1
                types_created += len(created)
                self.stdout.write(f'  {user.email}: {len(created)} tipos creados')

        self.stdout.write('')
        self.stdout.write(
            self.style.SUCCESS(
                f'Completado: {users_updated}/{total_users} usuarios actualizados, '
                f'{types_created} tipos creados en total.'
            )
        )

    def _reset_system_types(self):
        """Resetea los tipos del sistema a sus valores por defecto."""
        self.stdout.write('Reseteando tipos del sistema...\n')

        updated_count = 0
        created_count = 0

        # Obtener todos los usuarios
        users = User.objects.filter(is_active=True)

        for user in users:
            for type_data in DEFAULT_ACTIVITY_TYPES:
                activity_type, created = ActivityType.objects.update_or_create(
                    user=user,
                    code=type_data['code'],
                    defaults={
                        'name': type_data['name'],
                        'category': type_data['category'],
                        'description': type_data.get('description', ''),
                        'icon': type_data.get('icon', 'calendar'),
                        'color': type_data.get('color', '#3B82F6'),
                        'display_order': type_data.get('display_order', 0),
                        'is_system': True,
                        'has_destination': type_data.get('has_destination', False),
                        'has_duration': type_data.get('has_duration', True),
                        'default_duration_minutes': type_data.get('default_duration_minutes', 60),
                        'default_reminder_minutes': type_data.get('default_reminder_minutes', []),
                        'metadata_schema': type_data.get('metadata_schema', {}),
                    }
                )

                if created:
                    created_count += 1
                else:
                    updated_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f'Completado: {created_count} tipos creados, {updated_count} actualizados.'
            )
        )

        # Mostrar resumen por categoría
        self.stdout.write('\nResumen de tipos por categoría:')
        for category_code, category_name in ActivityType.CATEGORY_CHOICES:
            count = ActivityType.objects.filter(
                category=category_code,
                is_system=True
            ).values('code').distinct().count()
            self.stdout.write(f'  {category_name}: {count} tipos')
