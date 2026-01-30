"""
Signals para el módulo de Eventos.

Incluye signal para crear tipos de actividad por defecto
cuando se registra un nuevo usuario.
"""

from django.db.models.signals import post_save
from django.dispatch import receiver
import logging

logger = logging.getLogger(__name__)


# Definición de ActivityTypes por defecto
DEFAULT_ACTIVITY_TYPES = [
    # ==================== LOGÍSTICA ====================
    {
        'code': 'flight',
        'name': 'Vuelo',
        'category': 'logistics',
        'description': 'Vuelo de avión',
        'icon': 'plane',
        'color': '#3B82F6',
        'display_order': 1,
        'has_destination': True,
        'has_duration': True,
        'default_duration_minutes': 180,
        'default_reminder_minutes': [1440, 180, 60],  # 24h, 3h, 1h antes
        'metadata_schema': {
            'required': ['flight_number'],
            'fields': {
                'flight_number': {'type': 'string', 'label': 'Número de vuelo'},
                'airline': {'type': 'string', 'label': 'Aerolínea'},
                'airline_code': {'type': 'string', 'label': 'Código aerolínea'},
                'booking_reference': {'type': 'string', 'label': 'Referencia de reserva'},
                'seat_numbers': {'type': 'array', 'label': 'Asientos'},
                'departure_airport': {
                    'type': 'object',
                    'label': 'Aeropuerto salida',
                    'fields': {
                        'code': {'type': 'string'},
                        'name': {'type': 'string'},
                        'city': {'type': 'string'},
                        'terminal': {'type': 'string'},
                        'gate': {'type': 'string'}
                    }
                },
                'arrival_airport': {
                    'type': 'object',
                    'label': 'Aeropuerto llegada',
                    'fields': {
                        'code': {'type': 'string'},
                        'name': {'type': 'string'},
                        'city': {'type': 'string'},
                        'terminal': {'type': 'string'},
                        'gate': {'type': 'string'}
                    }
                },
                'baggage_allowance': {'type': 'string', 'label': 'Equipaje permitido'},
                'flight_status': {'type': 'string', 'label': 'Estado del vuelo'},
                'delay_minutes': {'type': 'number', 'label': 'Retraso (min)', 'default': 0},
                'cirium_flight_id': {'type': 'string', 'label': 'ID Cirium'}
            }
        }
    },
    {
        'code': 'transport',
        'name': 'Transporte',
        'category': 'logistics',
        'description': 'Transporte terrestre (van, bus, etc.)',
        'icon': 'truck',
        'color': '#10B981',
        'display_order': 2,
        'has_destination': True,
        'has_duration': True,
        'default_duration_minutes': 60,
        'default_reminder_minutes': [60, 30],
        'metadata_schema': {
            'fields': {
                'transport_type': {
                    'type': 'string',
                    'label': 'Tipo',
                    'options': ['van', 'bus', 'car', 'train', 'other']
                },
                'vehicle_info': {'type': 'string', 'label': 'Vehículo'},
                'driver_name': {'type': 'string', 'label': 'Conductor'},
                'driver_phone': {'type': 'string', 'label': 'Teléfono conductor'},
                'company': {'type': 'string', 'label': 'Empresa'},
                'passengers_count': {'type': 'number', 'label': 'Pasajeros'},
                'equipment_included': {'type': 'boolean', 'label': 'Incluye equipos', 'default': False}
            }
        }
    },
    {
        'code': 'hotel_checkin',
        'name': 'Check-in Hotel',
        'category': 'logistics',
        'description': 'Entrada al hotel',
        'icon': 'door-open',
        'color': '#8B5CF6',
        'display_order': 3,
        'has_destination': False,
        'has_duration': False,
        'default_duration_minutes': 30,
        'default_reminder_minutes': [120, 60],
        'metadata_schema': {
            'required': ['hotel_name'],
            'fields': {
                'hotel_name': {'type': 'string', 'label': 'Hotel'},
                'hotel_chain': {'type': 'string', 'label': 'Cadena'},
                'star_rating': {'type': 'number', 'label': 'Estrellas'},
                'confirmation_number': {'type': 'string', 'label': 'Confirmación'},
                'room_type': {'type': 'string', 'label': 'Tipo habitación'},
                'room_numbers': {'type': 'array', 'label': 'Habitaciones'},
                'guests_count': {'type': 'number', 'label': 'Huéspedes'},
                'check_in_time': {'type': 'string', 'label': 'Hora check-in'},
                'check_out_time': {'type': 'string', 'label': 'Hora check-out'},
                'breakfast_included': {'type': 'boolean', 'label': 'Desayuno incluido', 'default': False},
                'wifi_included': {'type': 'boolean', 'label': 'WiFi incluido', 'default': True},
                'phone': {'type': 'string', 'label': 'Teléfono'},
                'email': {'type': 'string', 'label': 'Email'},
                'special_requests': {'type': 'string', 'label': 'Solicitudes especiales'}
            }
        }
    },
    {
        'code': 'hotel_checkout',
        'name': 'Check-out Hotel',
        'category': 'logistics',
        'description': 'Salida del hotel',
        'icon': 'door-closed',
        'color': '#EC4899',
        'display_order': 4,
        'has_destination': False,
        'has_duration': False,
        'default_duration_minutes': 30,
        'default_reminder_minutes': [720, 120],  # 12h (noche anterior), 2h antes
        'metadata_schema': {
            'fields': {
                'hotel_name': {'type': 'string', 'label': 'Hotel'},
                'confirmation_number': {'type': 'string', 'label': 'Confirmación'},
                'room_numbers': {'type': 'array', 'label': 'Habitaciones'},
                'late_checkout': {'type': 'boolean', 'label': 'Late checkout', 'default': False},
                'baggage_storage_needed': {'type': 'boolean', 'label': 'Guardar equipaje', 'default': False},
                'transport_arranged': {'type': 'boolean', 'label': 'Transporte arreglado', 'default': False},
                'checkin_activity_id': {'type': 'string', 'label': 'ID del check-in relacionado'}
            }
        }
    },

    # ==================== PRODUCCIÓN ====================
    {
        'code': 'soundcheck',
        'name': 'Prueba de Sonido',
        'category': 'production',
        'description': 'Prueba de sonido antes del show',
        'icon': 'volume-2',
        'color': '#F59E0B',
        'display_order': 10,
        'has_destination': False,
        'has_duration': True,
        'default_duration_minutes': 90,
        'default_reminder_minutes': [60, 30],
        'metadata_schema': {
            'fields': {
                'sound_engineer': {'type': 'string', 'label': 'Ingeniero de sonido'},
                'backline_ready': {'type': 'boolean', 'label': 'Backline listo', 'default': False},
                'setlist_id': {'type': 'string', 'label': 'ID del setlist'}
            }
        }
    },
    {
        'code': 'rehearsal',
        'name': 'Ensayo',
        'category': 'production',
        'description': 'Ensayo o práctica',
        'icon': 'music',
        'color': '#F97316',
        'display_order': 11,
        'has_destination': False,
        'has_duration': True,
        'default_duration_minutes': 120,
        'default_reminder_minutes': [60],
        'metadata_schema': {
            'fields': {
                'focus_areas': {'type': 'array', 'label': 'Áreas a trabajar'},
                'equipment_needed': {'type': 'array', 'label': 'Equipos necesarios'}
            }
        }
    },
    {
        'code': 'load_in',
        'name': 'Montaje',
        'category': 'production',
        'description': 'Montaje de escenario y equipos',
        'icon': 'package',
        'color': '#84CC16',
        'display_order': 12,
        'has_destination': False,
        'has_duration': True,
        'default_duration_minutes': 240,
        'default_reminder_minutes': [60],
        'metadata_schema': {
            'fields': {
                'crew_lead': {'type': 'string', 'label': 'Jefe de crew'},
                'local_crew_count': {'type': 'number', 'label': 'Crew local'},
                'equipment_list': {'type': 'array', 'label': 'Lista de equipos'}
            }
        }
    },
    {
        'code': 'load_out',
        'name': 'Desmontaje',
        'category': 'production',
        'description': 'Desmontaje de escenario y equipos',
        'icon': 'package-x',
        'color': '#64748B',
        'display_order': 13,
        'has_destination': False,
        'has_duration': True,
        'default_duration_minutes': 180,
        'default_reminder_minutes': [],
        'metadata_schema': {
            'fields': {
                'crew_lead': {'type': 'string', 'label': 'Jefe de crew'},
                'next_destination': {'type': 'string', 'label': 'Próximo destino'}
            }
        }
    },

    # ==================== PRENSA Y MEDIOS ====================
    {
        'code': 'radio_interview',
        'name': 'Entrevista de Radio',
        'category': 'media',
        'description': 'Entrevista en emisora de radio',
        'icon': 'radio',
        'color': '#06B6D4',
        'display_order': 20,
        'has_destination': False,
        'has_duration': True,
        'default_duration_minutes': 30,
        'default_reminder_minutes': [1440, 60],  # 24h, 1h antes
        'metadata_schema': {
            'required': ['outlet_name'],
            'fields': {
                'outlet_name': {'type': 'string', 'label': 'Emisora'},
                'program_name': {'type': 'string', 'label': 'Programa'},
                'interviewer': {'type': 'string', 'label': 'Entrevistador'},
                'format': {
                    'type': 'string',
                    'label': 'Formato',
                    'options': ['live', 'pre-recorded', 'phone']
                },
                'topics': {'type': 'array', 'label': 'Temas'},
                'contact_phone': {'type': 'string', 'label': 'Teléfono contacto'},
                'studio_address': {'type': 'string', 'label': 'Dirección estudio'},
                'broadcast_date': {'type': 'string', 'label': 'Fecha emisión'},
                'broadcast_time': {'type': 'string', 'label': 'Hora emisión'}
            }
        }
    },
    {
        'code': 'tv_interview',
        'name': 'Entrevista de TV',
        'category': 'media',
        'description': 'Entrevista en televisión',
        'icon': 'tv',
        'color': '#8B5CF6',
        'display_order': 21,
        'has_destination': False,
        'has_duration': True,
        'default_duration_minutes': 45,
        'default_reminder_minutes': [1440, 120],
        'metadata_schema': {
            'required': ['outlet_name'],
            'fields': {
                'outlet_name': {'type': 'string', 'label': 'Canal'},
                'program_name': {'type': 'string', 'label': 'Programa'},
                'interviewer': {'type': 'string', 'label': 'Entrevistador'},
                'format': {'type': 'string', 'label': 'Formato'},
                'topics': {'type': 'array', 'label': 'Temas'},
                'studio_address': {'type': 'string', 'label': 'Dirección estudio'},
                'dress_code': {'type': 'string', 'label': 'Código de vestimenta'},
                'makeup_provided': {'type': 'boolean', 'label': 'Maquillaje incluido', 'default': True}
            }
        }
    },
    {
        'code': 'press_conference',
        'name': 'Conferencia de Prensa',
        'category': 'media',
        'description': 'Rueda de prensa',
        'icon': 'mic',
        'color': '#6366F1',
        'display_order': 22,
        'has_destination': False,
        'has_duration': True,
        'default_duration_minutes': 60,
        'default_reminder_minutes': [1440, 120],
        'metadata_schema': {
            'fields': {
                'media_outlets': {'type': 'array', 'label': 'Medios invitados'},
                'moderator': {'type': 'string', 'label': 'Moderador'},
                'topics': {'type': 'array', 'label': 'Temas'},
                'pr_contact': {'type': 'string', 'label': 'Contacto PR'}
            }
        }
    },
    {
        'code': 'photo_session',
        'name': 'Sesión de Fotos',
        'category': 'media',
        'description': 'Sesión fotográfica',
        'icon': 'camera',
        'color': '#EC4899',
        'display_order': 23,
        'has_destination': False,
        'has_duration': True,
        'default_duration_minutes': 90,
        'default_reminder_minutes': [60],
        'metadata_schema': {
            'fields': {
                'photographer': {'type': 'string', 'label': 'Fotógrafo'},
                'purpose': {'type': 'string', 'label': 'Propósito'},
                'style': {'type': 'string', 'label': 'Estilo'},
                'outfits_needed': {'type': 'number', 'label': 'Cambios de ropa'}
            }
        }
    },

    # ==================== REUNIONES ====================
    {
        'code': 'security_meeting',
        'name': 'Reunión de Seguridad',
        'category': 'meetings',
        'description': 'Reunión con equipo de seguridad',
        'icon': 'shield',
        'color': '#EF4444',
        'display_order': 30,
        'has_destination': False,
        'has_duration': True,
        'default_duration_minutes': 45,
        'default_reminder_minutes': [30],
        'metadata_schema': {
            'fields': {
                'agenda': {'type': 'array', 'label': 'Agenda'},
                'security_lead': {'type': 'string', 'label': 'Jefe de seguridad'},
                'venue_contact': {'type': 'string', 'label': 'Contacto del venue'},
                'emergency_protocols': {'type': 'boolean', 'label': 'Revisar protocolos', 'default': True}
            }
        }
    },
    {
        'code': 'production_meeting',
        'name': 'Reunión de Producción',
        'category': 'meetings',
        'description': 'Reunión del equipo de producción',
        'icon': 'clipboard',
        'color': '#F59E0B',
        'display_order': 31,
        'has_destination': False,
        'has_duration': True,
        'default_duration_minutes': 60,
        'default_reminder_minutes': [30],
        'metadata_schema': {
            'fields': {
                'agenda': {'type': 'array', 'label': 'Agenda'},
                'production_manager': {'type': 'string', 'label': 'Jefe de producción'},
                'documents': {'type': 'array', 'label': 'Documentos'}
            }
        }
    },
    {
        'code': 'team_meeting',
        'name': 'Reunión de Equipo',
        'category': 'meetings',
        'description': 'Reunión general del equipo',
        'icon': 'users',
        'color': '#3B82F6',
        'display_order': 32,
        'has_destination': False,
        'has_duration': True,
        'default_duration_minutes': 30,
        'default_reminder_minutes': [15],
        'metadata_schema': {
            'fields': {
                'agenda': {'type': 'array', 'label': 'Agenda'},
                'organizer': {'type': 'string', 'label': 'Organizador'},
                'video_conference_link': {'type': 'string', 'label': 'Link videoconferencia'}
            }
        }
    },
    {
        'code': 'urgent_meeting',
        'name': 'Reunión Urgente',
        'category': 'meetings',
        'description': 'Reunión urgente o de emergencia',
        'icon': 'alert-triangle',
        'color': '#DC2626',
        'display_order': 33,
        'has_destination': False,
        'has_duration': True,
        'default_duration_minutes': 30,
        'default_reminder_minutes': [5],
        'metadata_schema': {
            'fields': {
                'reason': {'type': 'string', 'label': 'Motivo'},
                'organizer': {'type': 'string', 'label': 'Convocante'},
                'required_attendees': {'type': 'array', 'label': 'Asistentes requeridos'}
            }
        }
    },

    # ==================== FAN ENGAGEMENT ====================
    {
        'code': 'meet_greet',
        'name': 'Meet & Greet',
        'category': 'fan',
        'description': 'Encuentro con fans VIP',
        'icon': 'heart',
        'color': '#EC4899',
        'display_order': 40,
        'has_destination': False,
        'has_duration': True,
        'default_duration_minutes': 60,
        'default_reminder_minutes': [30],
        'metadata_schema': {
            'fields': {
                'fan_count': {'type': 'number', 'label': 'Número de fans'},
                'vip_packages': {'type': 'array', 'label': 'Paquetes VIP'},
                'photo_opportunity': {'type': 'boolean', 'label': 'Fotos', 'default': True},
                'autograph_session': {'type': 'boolean', 'label': 'Autógrafos', 'default': True},
                'coordinator': {'type': 'string', 'label': 'Coordinador'},
                'location_details': {'type': 'string', 'label': 'Ubicación específica'}
            }
        }
    },
    {
        'code': 'fan_activity',
        'name': 'Actividad con Fans',
        'category': 'fan',
        'description': 'Actividad especial con fanbase',
        'icon': 'star',
        'color': '#F472B6',
        'display_order': 41,
        'has_destination': False,
        'has_duration': True,
        'default_duration_minutes': 90,
        'default_reminder_minutes': [60],
        'metadata_schema': {
            'fields': {
                'activity_description': {'type': 'string', 'label': 'Descripción'},
                'expected_attendance': {'type': 'number', 'label': 'Asistencia esperada'},
                'social_media_coverage': {'type': 'boolean', 'label': 'Cobertura redes', 'default': True}
            }
        }
    },
    {
        'code': 'signing',
        'name': 'Firma de Autógrafos',
        'category': 'fan',
        'description': 'Sesión de firma de autógrafos',
        'icon': 'edit',
        'color': '#A855F7',
        'display_order': 42,
        'has_destination': False,
        'has_duration': True,
        'default_duration_minutes': 120,
        'default_reminder_minutes': [60],
        'metadata_schema': {
            'fields': {
                'venue_partner': {'type': 'string', 'label': 'Venue/Tienda'},
                'expected_fans': {'type': 'number', 'label': 'Fans esperados'},
                'items_to_sign': {'type': 'array', 'label': 'Items a firmar'}
            }
        }
    },

    # ==================== PERSONAL ====================
    {
        'code': 'day_off',
        'name': 'Día Libre',
        'category': 'personal',
        'description': 'Día de descanso',
        'icon': 'sun',
        'color': '#22C55E',
        'display_order': 50,
        'has_destination': False,
        'has_duration': False,
        'default_duration_minutes': 1440,  # 24 horas
        'default_reminder_minutes': [],
        'metadata_schema': {}
    },
    {
        'code': 'personal',
        'name': 'Personal',
        'category': 'personal',
        'description': 'Tiempo personal o cita privada',
        'icon': 'user',
        'color': '#6B7280',
        'display_order': 51,
        'has_destination': False,
        'has_duration': True,
        'default_duration_minutes': 60,
        'default_reminder_minutes': [30],
        'metadata_schema': {}
    },

    # ==================== OTROS ====================
    {
        'code': 'other',
        'name': 'Otro',
        'category': 'other',
        'description': 'Otro tipo de actividad',
        'icon': 'more-horizontal',
        'color': '#9CA3AF',
        'display_order': 99,
        'has_destination': False,
        'has_duration': True,
        'default_duration_minutes': 60,
        'default_reminder_minutes': [30],
        'metadata_schema': {}
    },
]


def create_default_activity_types_for_user(user):
    """
    Crea los tipos de actividad por defecto para un usuario.

    Args:
        user: Usuario para el que se crean los tipos

    Returns:
        list: Lista de ActivityTypes creados
    """
    from apps.events.models import ActivityType

    created_types = []

    for type_data in DEFAULT_ACTIVITY_TYPES:
        activity_type, created = ActivityType.objects.get_or_create(
            user=user,
            code=type_data['code'],
            defaults={
                'name': type_data['name'],
                'category': type_data['category'],
                'description': type_data.get('description', ''),
                'icon': type_data.get('icon', 'calendar'),
                'color': type_data.get('color', '#3B82F6'),
                'display_order': type_data.get('display_order', 0),
                'is_system': True,  # Marcados como sistema para que no se puedan eliminar
                'has_destination': type_data.get('has_destination', False),
                'has_duration': type_data.get('has_duration', True),
                'default_duration_minutes': type_data.get('default_duration_minutes', 60),
                'default_reminder_minutes': type_data.get('default_reminder_minutes', []),
                'metadata_schema': type_data.get('metadata_schema', {}),
            }
        )

        if created:
            created_types.append(activity_type)

    return created_types


@receiver(post_save, sender='authentication.User')
def create_default_activity_types(sender, instance, created, **kwargs):
    """
    Signal que crea tipos de actividad por defecto cuando se registra un nuevo usuario.
    """
    if created:
        try:
            created_types = create_default_activity_types_for_user(instance)
            if created_types:
                logger.info(
                    f"Created {len(created_types)} default activity types for user {instance.email}",
                    extra={'user_id': instance.id}
                )
        except Exception as e:
            logger.error(
                f"Failed to create default activity types for user {instance.email}: {str(e)}",
                extra={'user_id': instance.id}
            )
