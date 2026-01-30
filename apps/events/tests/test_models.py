"""
Tests para los modelos del módulo de Eventos.
"""

from django.test import TestCase
from django.utils import timezone
from django.contrib.auth import get_user_model
from datetime import timedelta, date
from decimal import Decimal

from apps.events.models import (
    Event,
    EventCategory,
    Venue,
    Setlist,
    SetlistSong,
    Activity,
    ActivityType
)
from apps.tours.models import Tour

User = get_user_model()


def create_test_tour(owner, name="Test Tour", status="active"):
    """Helper para crear un tour de prueba con todos los campos requeridos."""
    return Tour.objects.create(
        name=name,
        owner=owner,
        artist_name="Test Artist",
        start_date=date.today(),
        end_date=date.today() + timedelta(days=90),
        status=status
    )


class EventCategoryModelTest(TestCase):
    """Tests para el modelo EventCategory."""

    def setUp(self):
        """Configuración inicial de tests."""
        self.category = EventCategory.objects.create(
            name="Concierto",
            slug="concierto",
            icon="music",
            color="#3B82F6"
        )

    def test_create_category(self):
        """Debe crear una categoría correctamente."""
        self.assertEqual(self.category.name, "Concierto")
        self.assertEqual(self.category.slug, "concierto")
        self.assertTrue(self.category.is_active)

    def test_str_representation(self):
        """Debe retornar el nombre en __str__."""
        self.assertEqual(str(self.category), "Concierto")


class VenueModelTest(TestCase):
    """Tests para el modelo Venue."""

    def setUp(self):
        """Configuración inicial de tests."""
        self.venue = Venue.objects.create(
            name="Madison Square Garden",
            venue_type="arena",
            capacity=20000,
            address="4 Pennsylvania Plaza",
            city="New York",
            state="NY",
            country="USA",
            postal_code="10001",
            latitude=Decimal("40.7505"),
            longitude=Decimal("-73.9934")
        )

    def test_create_venue(self):
        """Debe crear un venue correctamente."""
        self.assertEqual(self.venue.name, "Madison Square Garden")
        self.assertEqual(self.venue.city, "New York")
        self.assertEqual(self.venue.capacity, 20000)

    def test_str_representation(self):
        """Debe retornar nombre y ubicación en __str__."""
        expected = "Madison Square Garden - New York, USA"
        self.assertEqual(str(self.venue), expected)

    def test_get_full_address(self):
        """Debe retornar la dirección completa."""
        address = self.venue.get_full_address()
        self.assertIn("4 Pennsylvania Plaza", address)
        self.assertIn("New York", address)
        self.assertIn("USA", address)

    def test_get_coordinates(self):
        """Debe retornar coordenadas como tupla."""
        coords = self.venue.get_coordinates()
        self.assertIsNotNone(coords)
        self.assertEqual(len(coords), 2)
        self.assertAlmostEqual(coords[0], 40.7505, places=4)


class EventModelTest(TestCase):
    """Tests para el modelo Event."""

    def setUp(self):
        """Configuración inicial de tests."""
        # Crear usuario
        self.user = User.objects.create_user(
            email="test@example.com",
            password="testpass123"
        )

        # Crear tour
        self.tour = create_test_tour(self.user, name="Summer Tour 2024")

        # Crear categoría
        self.category = EventCategory.objects.create(
            name="Concierto",
            slug="concierto"
        )

        # Crear venue
        self.venue = Venue.objects.create(
            name="Test Arena",
            city="Los Angeles",
            country="USA",
            capacity=15000
        )

        # Crear evento
        self.future_date = timezone.now() + timedelta(days=30)
        self.event = Event.objects.create(
            tour=self.tour,
            category=self.category,
            venue=self.venue,
            title="LA Concert",
            date=self.future_date,
            status="scheduled",
            ticket_price_min=Decimal("50.00"),
            ticket_price_max=Decimal("150.00"),
            currency="USD",
            expected_attendance=12000
        )

    def test_create_event(self):
        """Debe crear un evento correctamente."""
        self.assertEqual(self.event.title, "LA Concert")
        self.assertEqual(self.event.venue.name, "Test Arena")
        self.assertEqual(self.event.status, "scheduled")

    def test_str_representation(self):
        """Debe retornar título, ciudad y fecha en __str__."""
        event_str = str(self.event)
        self.assertIn("LA Concert", event_str)
        self.assertIn("Los Angeles", event_str)

    def test_is_upcoming(self):
        """Debe identificar eventos futuros."""
        self.assertTrue(self.event.is_upcoming())
        self.assertFalse(self.event.is_past())

    def test_is_today(self):
        """Debe identificar eventos de hoy."""
        today_event = Event.objects.create(
            tour=self.tour,
            category=self.category,
            venue=self.venue,
            title="Today Event",
            date=timezone.now()
        )
        self.assertTrue(today_event.is_today())

    def test_days_until(self):
        """Debe calcular días hasta el evento."""
        days = self.event.days_until()
        self.assertGreater(days, 0)
        self.assertAlmostEqual(days, 30, delta=1)

    def test_can_be_cancelled(self):
        """Debe permitir cancelar eventos apropiados."""
        self.assertTrue(self.event.can_be_cancelled())

        # Evento completado no puede cancelarse
        self.event.status = "completed"
        self.assertFalse(self.event.can_be_cancelled())

    def test_get_ticket_price_range(self):
        """Debe retornar rango de precios formateado."""
        price_range = self.event.get_ticket_price_range()
        self.assertIn("USD", price_range)
        self.assertIn("50", price_range)
        self.assertIn("150", price_range)


class ActivityTypeModelTest(TestCase):
    """Tests para el modelo ActivityType."""

    def setUp(self):
        """Configuración inicial de tests."""
        self.user = User.objects.create_user(
            email="test@example.com",
            password="testpass123"
        )

        # El signal crea tipos por defecto, obtenemos el tipo flight creado
        self.activity_type = ActivityType.objects.get(
            user=self.user,
            code="flight"
        )

    def test_default_types_created(self):
        """Debe crear tipos por defecto al crear usuario."""
        # Verificar que se crearon los tipos por defecto
        types_count = ActivityType.objects.filter(user=self.user).count()
        self.assertGreater(types_count, 10)  # Deben haber más de 10 tipos

    def test_activity_type_properties(self):
        """Debe tener las propiedades correctas."""
        self.assertEqual(self.activity_type.code, "flight")
        self.assertEqual(self.activity_type.category, "logistics")
        self.assertTrue(self.activity_type.has_destination)
        self.assertTrue(self.activity_type.is_system)

    def test_str_representation(self):
        """Debe retornar el nombre con email en __str__."""
        self.assertIn("Vuelo", str(self.activity_type))

    def test_create_custom_type(self):
        """Debe poder crear tipos personalizados."""
        custom_type = ActivityType.objects.create(
            user=self.user,
            code="custom_meeting",
            name="Reunión Personalizada",
            category="meetings",
            is_system=False
        )
        self.assertEqual(custom_type.code, "custom_meeting")
        self.assertFalse(custom_type.is_system)


class ActivityModelTest(TestCase):
    """Tests para el modelo Activity."""

    def setUp(self):
        """Configuración inicial de tests."""
        self.user = User.objects.create_user(
            email="test@example.com",
            password="testpass123"
        )

        self.tour = create_test_tour(self.user)

        # El signal crea tipos por defecto, obtenemos el tipo flight creado
        self.activity_type = ActivityType.objects.get(
            user=self.user,
            code="flight"
        )

        departure = timezone.now() + timedelta(days=5)
        arrival = departure + timedelta(hours=3)

        self.activity = Activity.objects.create(
            tour=self.tour,
            activity_type=self.activity_type,
            title="Vuelo LAX → JFK",
            scheduled_at=departure,
            end_at=arrival,
            timezone="America/Los_Angeles",
            destination_name="JFK",
            destination_timezone="America/New_York",
            status="scheduled",
            metadata={
                "flight_number": "AA1234",
                "airline": "American Airlines",
                "departure_airport": "LAX",
                "arrival_airport": "JFK"
            }
        )

    def test_create_activity(self):
        """Debe crear una actividad correctamente."""
        self.assertEqual(self.activity.title, "Vuelo LAX → JFK")
        self.assertEqual(self.activity.status, "scheduled")
        self.assertEqual(self.activity.metadata["flight_number"], "AA1234")

    def test_str_representation(self):
        """Debe retornar título y tipo en __str__."""
        activity_str = str(self.activity)
        self.assertIn("Vuelo LAX → JFK", activity_str)
        self.assertIn("Vuelo", activity_str)

    def test_get_timezone(self):
        """Debe retornar la zona horaria correcta."""
        tz = self.activity.get_timezone()
        self.assertEqual(tz, "America/Los_Angeles")

    def test_get_destination_timezone(self):
        """Debe retornar la zona horaria del destino."""
        tz = self.activity.get_destination_timezone()
        self.assertEqual(tz, "America/New_York")

    def test_has_destination(self):
        """Debe identificar si tiene destino."""
        self.assertTrue(self.activity.activity_type.has_destination)


class SetlistModelTest(TestCase):
    """Tests para los modelos Setlist y SetlistSong."""

    def setUp(self):
        """Configuración inicial de tests."""
        user = User.objects.create_user(
            email="test@example.com",
            password="testpass123"
        )

        tour = create_test_tour(user)

        category = EventCategory.objects.create(
            name="Concierto",
            slug="concierto"
        )

        venue = Venue.objects.create(
            name="Test Venue",
            city="Test City",
            country="Test Country"
        )

        self.event = Event.objects.create(
            tour=tour,
            category=category,
            venue=venue,
            title="Test Event",
            date=timezone.now() + timedelta(days=10)
        )

        self.setlist = Setlist.objects.create(
            event=self.event,
            type="main",
            is_confirmed=True
        )

        # Añadir canciones
        SetlistSong.objects.create(
            setlist=self.setlist,
            song_title="Song 1",
            order=1,
            duration_minutes=4
        )

        SetlistSong.objects.create(
            setlist=self.setlist,
            song_title="Song 2",
            order=2,
            duration_minutes=5
        )

    def test_create_setlist(self):
        """Debe crear un setlist correctamente."""
        self.assertEqual(self.setlist.type, "main")
        self.assertTrue(self.setlist.is_confirmed)

    def test_get_total_songs(self):
        """Debe contar el total de canciones."""
        total = self.setlist.get_total_songs()
        self.assertEqual(total, 2)

    def test_get_total_duration(self):
        """Debe calcular la duración total."""
        duration = self.setlist.get_total_duration()
        self.assertEqual(duration, 9)  # 4 + 5

    def test_setlist_song_str(self):
        """Debe retornar orden y título en __str__."""
        song = self.setlist.songs.first()
        song_str = str(song)
        self.assertIn("1.", song_str)
        self.assertIn("Song 1", song_str)
