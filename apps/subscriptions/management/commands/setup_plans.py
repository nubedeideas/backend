"""
Management command para crear los planes iniciales de suscripción.

Uso:
    python manage.py setup_plans
"""

from django.core.management.base import BaseCommand
from apps.subscriptions.models import Plan


class Command(BaseCommand):
    """Comando para configurar los planes de suscripción iniciales."""

    help = 'Crea los planes de suscripción iniciales'

    INITIAL_PLANS = [
        {
            'code': 'free',
            'name': 'Free',
            'description': 'Plan gratuito con funcionalidades básicas. Ideal para probar la plataforma.',
            'monthly_notification_limit': 100,
            'price_monthly': 0,
            'price_yearly': 0,
            'is_default': True,
            'display_order': 1,
            'features': {
                'max_tours': 1,
                'max_team_members': 5,
                'support': 'community',
                'analytics': False,
                'api_access': False,
            }
        },
        {
            'code': 'starter',
            'name': 'Starter',
            'description': 'Para equipos pequeños en crecimiento. Incluye más notificaciones y soporte por email.',
            'monthly_notification_limit': 1000,
            'price_monthly': 29.99,
            'price_yearly': 299.99,
            'is_default': False,
            'display_order': 2,
            'features': {
                'max_tours': 5,
                'max_team_members': 15,
                'support': 'email',
                'analytics': False,
                'api_access': False,
            }
        },
        {
            'code': 'pro',
            'name': 'Pro',
            'description': 'Para equipos profesionales. Incluye analytics avanzados y soporte prioritario.',
            'monthly_notification_limit': 10000,
            'price_monthly': 79.99,
            'price_yearly': 799.99,
            'is_default': False,
            'display_order': 3,
            'features': {
                'max_tours': 20,
                'max_team_members': 50,
                'support': 'priority',
                'analytics': True,
                'api_access': False,
            }
        },
        {
            'code': 'enterprise',
            'name': 'Enterprise',
            'description': 'Para grandes organizaciones. Notificaciones ilimitadas, acceso API y soporte dedicado.',
            'monthly_notification_limit': 0,  # Ilimitado
            'price_monthly': 199.99,
            'price_yearly': 1999.99,
            'is_default': False,
            'display_order': 4,
            'features': {
                'max_tours': -1,  # Ilimitado
                'max_team_members': -1,  # Ilimitado
                'support': 'dedicated',
                'analytics': True,
                'api_access': True,
                'sla': '99.9%',
                'custom_integrations': True,
            }
        },
    ]

    def handle(self, *args, **options):
        """Ejecuta el comando."""
        self.stdout.write('Configurando planes de suscripción...\n')

        created_count = 0
        updated_count = 0

        for plan_data in self.INITIAL_PLANS:
            plan, created = Plan.objects.update_or_create(
                code=plan_data['code'],
                defaults={
                    'name': plan_data['name'],
                    'description': plan_data['description'],
                    'monthly_notification_limit': plan_data['monthly_notification_limit'],
                    'price_monthly': plan_data['price_monthly'],
                    'price_yearly': plan_data['price_yearly'],
                    'is_default': plan_data['is_default'],
                    'display_order': plan_data['display_order'],
                    'features': plan_data['features'],
                    'is_active': True,
                }
            )

            if created:
                created_count += 1
                self.stdout.write(
                    self.style.SUCCESS(f'  ✓ Creado: {plan.name} ({plan.code})')
                )
            else:
                updated_count += 1
                self.stdout.write(
                    self.style.WARNING(f'  ↻ Actualizado: {plan.name} ({plan.code})')
                )

        self.stdout.write('')
        self.stdout.write(
            self.style.SUCCESS(
                f'Completado: {created_count} planes creados, {updated_count} actualizados.'
            )
        )

        # Mostrar resumen de planes
        self.stdout.write('\nResumen de planes:')
        self.stdout.write('-' * 60)
        for plan in Plan.objects.filter(is_active=True).order_by('display_order'):
            limit = 'Ilimitado' if plan.has_unlimited_notifications() else f'{plan.monthly_notification_limit:,}/mes'
            default = ' (DEFAULT)' if plan.is_default else ''
            self.stdout.write(
                f'  {plan.name}{default}: ${plan.price_monthly}/mes - {limit}'
            )
