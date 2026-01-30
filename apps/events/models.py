"""
Modelos para el módulo de Eventos de Giras.

Gestiona eventos, conciertos, venues, vuelos y setlists para tours musicales.
"""

from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from apps.core.models import BaseModel, TimeStampedModel
from decimal import Decimal


class EventCategory(BaseModel):
    """
    Categoría de evento.

    Tipos de eventos como conciertos, festivales, meet & greet, etc.

    Ejemplos:
        - Concierto
        - Festival
        - Meet & Greet
        - Soundcheck
        - Press Conference
        - Radio Show
    """

    name = models.CharField(
        max_length=100,
        unique=True,
        verbose_name='Nombre',
        help_text='Nombre de la categoría'
    )

    slug = models.SlugField(
        max_length=100,
        unique=True,
        verbose_name='Slug',
        help_text='Slug para URLs'
    )

    description = models.TextField(
        blank=True,
        verbose_name='Descripción',
        help_text='Descripción de la categoría'
    )

    icon = models.CharField(
        max_length=50,
        blank=True,
        verbose_name='Icono',
        help_text='Nombre del icono (e.g., music, mic, users)'
    )

    color = models.CharField(
        max_length=7,
        default='#3B82F6',
        verbose_name='Color',
        help_text='Color hex para UI (e.g., #3B82F6)'
    )

    is_active = models.BooleanField(
        default=True,
        verbose_name='Activo',
        help_text='Si la categoría está activa'
    )

    class Meta:
        db_table = 'event_categories'
        verbose_name = 'Categoría de Evento'
        verbose_name_plural = 'Categorías de Eventos'
        ordering = ['name']

    def __str__(self):
        return self.name


class Venue(BaseModel):
    """
    Lugar donde se realiza un evento.

    Representa estadios, arenas, clubs, teatros, etc.

    Atributos:
        name: Nombre del venue
        venue_type: Tipo de venue (stadium, arena, theater, etc.)
        capacity: Capacidad del venue
        address: Dirección completa
        city: Ciudad
        state: Estado/provincia
        country: País
        postal_code: Código postal
        latitude: Latitud para mapas
        longitude: Longitud para mapas
        website: Sitio web del venue
        phone: Teléfono de contacto
        email: Email de contacto
        notes: Notas adicionales
    """

    VENUE_TYPES = [
        ('stadium', 'Estadio'),
        ('arena', 'Arena'),
        ('theater', 'Teatro'),
        ('club', 'Club'),
        ('festival_ground', 'Terreno de Festival'),
        ('outdoor', 'Al Aire Libre'),
        ('hall', 'Sala de Conciertos'),
        ('auditorium', 'Auditorio'),
        ('other', 'Otro'),
    ]

    name = models.CharField(
        max_length=255,
        verbose_name='Nombre',
        help_text='Nombre del venue'
    )

    venue_type = models.CharField(
        max_length=20,
        choices=VENUE_TYPES,
        default='arena',
        verbose_name='Tipo de Venue',
        help_text='Tipo de lugar'
    )

    capacity = models.PositiveIntegerField(
        null=True,
        blank=True,
        verbose_name='Capacidad',
        help_text='Capacidad máxima del venue'
    )

    # Dirección
    address = models.CharField(
        max_length=500,
        blank=True,
        verbose_name='Dirección',
        help_text='Dirección completa'
    )

    city = models.CharField(
        max_length=100,
        verbose_name='Ciudad',
        help_text='Ciudad del venue'
    )

    state = models.CharField(
        max_length=100,
        blank=True,
        verbose_name='Estado/Provincia',
        help_text='Estado o provincia'
    )

    country = models.CharField(
        max_length=100,
        verbose_name='País',
        help_text='País del venue'
    )

    postal_code = models.CharField(
        max_length=20,
        blank=True,
        verbose_name='Código Postal',
        help_text='Código postal'
    )

    # Geolocalización
    latitude = models.DecimalField(
        max_digits=10,
        decimal_places=7,
        null=True,
        blank=True,
        verbose_name='Latitud',
        help_text='Latitud para mapas'
    )

    longitude = models.DecimalField(
        max_digits=10,
        decimal_places=7,
        null=True,
        blank=True,
        verbose_name='Longitud',
        help_text='Longitud para mapas'
    )

    # Contacto
    website = models.URLField(
        blank=True,
        verbose_name='Sitio Web',
        help_text='URL del sitio web'
    )

    phone = models.CharField(
        max_length=50,
        blank=True,
        verbose_name='Teléfono',
        help_text='Teléfono de contacto'
    )

    email = models.EmailField(
        blank=True,
        verbose_name='Email',
        help_text='Email de contacto'
    )

    # Información adicional
    notes = models.TextField(
        blank=True,
        verbose_name='Notas',
        help_text='Notas adicionales sobre el venue'
    )

    # Zona horaria
    timezone = models.CharField(
        max_length=50,
        default='UTC',
        verbose_name='Zona horaria',
        help_text='Zona horaria del venue (ej: Europe/Madrid, America/New_York)'
    )

    # Metadata
    is_verified = models.BooleanField(
        default=False,
        verbose_name='Verificado',
        help_text='Si el venue ha sido verificado'
    )

    class Meta:
        db_table = 'venues'
        verbose_name = 'Venue'
        verbose_name_plural = 'Venues'
        ordering = ['name']
        indexes = [
            models.Index(fields=['city', 'country']),
            models.Index(fields=['venue_type']),
        ]

    def __str__(self):
        return f"{self.name} - {self.city}, {self.country}"

    def get_full_address(self):
        """Retorna la dirección completa formateada."""
        parts = [
            self.address,
            self.city,
            self.state,
            self.postal_code,
            self.country
        ]
        return ', '.join(filter(None, parts))

    def get_coordinates(self):
        """Retorna coordenadas como tupla (lat, lng)."""
        if self.latitude and self.longitude:
            return (float(self.latitude), float(self.longitude))
        return None

    def derive_timezone_from_coordinates(self):
        """
        Deriva la zona horaria a partir de las coordenadas.

        Requiere timezonefinder instalado.
        """
        if not self.latitude or not self.longitude:
            return None
        try:
            from timezonefinder import TimezoneFinder
            tf = TimezoneFinder()
            tz = tf.timezone_at(lat=float(self.latitude), lng=float(self.longitude))
            return tz
        except ImportError:
            return None
        except Exception:
            return None

    def save(self, *args, **kwargs):
        # Auto-derivar timezone de coordenadas si no está especificado
        if (not self.timezone or self.timezone == 'UTC') and self.latitude and self.longitude:
            derived_tz = self.derive_timezone_from_coordinates()
            if derived_tz:
                self.timezone = derived_tz
        super().save(*args, **kwargs)


class Event(BaseModel):
    """
    Evento de una gira musical.

    Representa un concierto, show, o cualquier evento de la gira.

    Atributos:
        tour: Tour al que pertenece el evento
        category: Categoría del evento
        venue: Lugar donde se realiza
        title: Título del evento
        description: Descripción detallada
        date: Fecha y hora del evento
        doors_open_time: Hora de apertura de puertas
        show_start_time: Hora de inicio del show
        expected_end_time: Hora estimada de finalización
        status: Estado del evento
        ticket_price_min: Precio mínimo de entrada
        ticket_price_max: Precio máximo de entrada
        currency: Moneda de precios
        ticket_url: URL para comprar tickets
        expected_attendance: Asistencia esperada
        actual_attendance: Asistencia real
        weather_forecast: Pronóstico del clima
        stage_plot: URL o referencia al plano del escenario
        technical_rider: Requerimientos técnicos
        hospitality_rider: Requerimientos de hospitalidad
    """

    STATUS_CHOICES = [
        ('draft', 'Borrador'),
        ('scheduled', 'Programado'),
        ('confirmed', 'Confirmado'),
        ('cancelled', 'Cancelado'),
        ('postponed', 'Pospuesto'),
        ('in_progress', 'En Progreso'),
        ('completed', 'Completado'),
    ]

    CURRENCY_CHOICES = [
        ('USD', 'USD - Dólar Estadounidense'),
        ('EUR', 'EUR - Euro'),
        ('GBP', 'GBP - Libra Esterlina'),
        ('MXN', 'MXN - Peso Mexicano'),
        ('ARS', 'ARS - Peso Argentino'),
        ('COP', 'COP - Peso Colombiano'),
        ('CLP', 'CLP - Peso Chileno'),
        ('BRL', 'BRL - Real Brasileño'),
    ]

    # Relaciones
    tour = models.ForeignKey(
        'tours.Tour',
        on_delete=models.CASCADE,
        related_name='events',
        verbose_name='Tour',
        help_text='Tour al que pertenece el evento'
    )

    category = models.ForeignKey(
        EventCategory,
        on_delete=models.PROTECT,
        related_name='events',
        verbose_name='Categoría',
        help_text='Categoría del evento'
    )

    venue = models.ForeignKey(
        Venue,
        on_delete=models.PROTECT,
        related_name='events',
        verbose_name='Venue',
        help_text='Lugar del evento'
    )

    # Información básica
    title = models.CharField(
        max_length=255,
        verbose_name='Título',
        help_text='Título del evento'
    )

    description = models.TextField(
        blank=True,
        verbose_name='Descripción',
        help_text='Descripción detallada del evento'
    )

    # Fechas y horarios
    date = models.DateTimeField(
        verbose_name='Fecha y Hora',
        help_text='Fecha y hora del evento',
        db_index=True
    )

    doors_open_time = models.TimeField(
        null=True,
        blank=True,
        verbose_name='Apertura de Puertas',
        help_text='Hora de apertura de puertas'
    )

    show_start_time = models.TimeField(
        null=True,
        blank=True,
        verbose_name='Inicio del Show',
        help_text='Hora de inicio del show'
    )

    expected_end_time = models.TimeField(
        null=True,
        blank=True,
        verbose_name='Fin Estimado',
        help_text='Hora estimada de finalización'
    )

    # Estado
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='draft',
        verbose_name='Estado',
        help_text='Estado del evento',
        db_index=True
    )

    # Tickets y precios
    ticket_price_min = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal('0.00'))],
        verbose_name='Precio Mínimo',
        help_text='Precio mínimo de entrada'
    )

    ticket_price_max = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal('0.00'))],
        verbose_name='Precio Máximo',
        help_text='Precio máximo de entrada'
    )

    currency = models.CharField(
        max_length=3,
        choices=CURRENCY_CHOICES,
        default='USD',
        verbose_name='Moneda',
        help_text='Moneda de precios'
    )

    ticket_url = models.URLField(
        blank=True,
        verbose_name='URL de Tickets',
        help_text='URL para comprar tickets'
    )

    # Asistencia
    expected_attendance = models.PositiveIntegerField(
        null=True,
        blank=True,
        verbose_name='Asistencia Esperada',
        help_text='Número esperado de asistentes'
    )

    actual_attendance = models.PositiveIntegerField(
        null=True,
        blank=True,
        verbose_name='Asistencia Real',
        help_text='Número real de asistentes'
    )

    # Información adicional
    weather_forecast = models.CharField(
        max_length=100,
        blank=True,
        verbose_name='Pronóstico del Clima',
        help_text='Pronóstico del clima para el evento'
    )

    stage_plot = models.URLField(
        blank=True,
        verbose_name='Plano del Escenario',
        help_text='URL del plano del escenario'
    )

    technical_rider = models.TextField(
        blank=True,
        verbose_name='Rider Técnico',
        help_text='Requerimientos técnicos del evento'
    )

    hospitality_rider = models.TextField(
        blank=True,
        verbose_name='Rider de Hospitalidad',
        help_text='Requerimientos de hospitalidad'
    )

    notes = models.TextField(
        blank=True,
        verbose_name='Notas',
        help_text='Notas adicionales'
    )

    # Metadata
    is_featured = models.BooleanField(
        default=False,
        verbose_name='Destacado',
        help_text='Si el evento está destacado'
    )

    is_sold_out = models.BooleanField(
        default=False,
        verbose_name='Agotado',
        help_text='Si el evento está agotado'
    )

    class Meta:
        db_table = 'events'
        verbose_name = 'Evento'
        verbose_name_plural = 'Eventos'
        ordering = ['date']
        indexes = [
            models.Index(fields=['tour', 'date']),
            models.Index(fields=['status', 'date']),
            models.Index(fields=['venue', 'date']),
        ]

    def __str__(self):
        return f"{self.title} - {self.venue.city}, {self.date.strftime('%Y-%m-%d')}"

    def is_past(self):
        """Verifica si el evento ya pasó."""
        return self.date < timezone.now()

    def is_today(self):
        """Verifica si el evento es hoy."""
        return self.date.date() == timezone.now().date()

    def is_upcoming(self):
        """Verifica si el evento es futuro."""
        return self.date > timezone.now()

    def days_until(self):
        """Retorna días hasta el evento (negativo si ya pasó)."""
        delta = self.date.date() - timezone.now().date()
        return delta.days

    def can_be_cancelled(self):
        """Verifica si el evento puede ser cancelado."""
        return self.status in ['draft', 'scheduled', 'confirmed']

    def can_be_completed(self):
        """Verifica si el evento puede ser marcado como completado."""
        return self.status == 'in_progress' or self.is_past()

    def get_ticket_price_range(self):
        """Retorna rango de precios formateado."""
        if self.ticket_price_min and self.ticket_price_max:
            return f"{self.currency} {self.ticket_price_min} - {self.ticket_price_max}"
        elif self.ticket_price_min:
            return f"{self.currency} {self.ticket_price_min}"
        return "N/A"

    def get_timezone(self):
        """
        Obtiene la zona horaria del evento.

        Prioridad:
        1. Timezone del venue
        2. UTC como fallback
        """
        if self.venue and self.venue.timezone:
            return self.venue.timezone
        return 'UTC'

    def get_local_datetime(self):
        """Retorna la fecha del evento en hora local."""
        import pytz
        tz = pytz.timezone(self.get_timezone())
        return self.date.astimezone(tz)


# =============================================================================
# DEPRECATED: Flight Model
# =============================================================================
# Este modelo está DEPRECADO y será eliminado en futuras versiones.
# Los vuelos ahora se gestionan a través del modelo Activity unificado
# con activity_type='flight'. La metadata del vuelo se almacena en el
# campo JSONField 'metadata' de Activity.
#
# Ejemplo de migración de Flight a Activity:
#   activity = Activity.objects.create(
#       tour=flight.tour,
#       event=flight.event,
#       activity_type=ActivityType.objects.get(code='flight'),
#       title=f"{flight.flight_number} - {flight.departure_airport} → {flight.arrival_airport}",
#       scheduled_at=flight.departure_time,
#       end_at=flight.arrival_time,
#       timezone=origin_timezone,
#       destination_name=flight.arrival_airport,
#       destination_timezone=destination_timezone,
#       metadata={
#           'flight_number': flight.flight_number,
#           'airline': flight.airline,
#           'departure_airport': flight.departure_airport,
#           'arrival_airport': flight.arrival_airport,
#           'booking_reference': flight.booking_reference,
#           'gate': flight.gate,
#           'terminal': flight.terminal,
#           'seat_numbers': flight.seat_numbers,
#           'baggage_info': flight.baggage_info,
#       },
#       status=flight.status,
#   )
#
# Para datos de vuelos en tiempo real, usar la integración con Cirium API.
# =============================================================================


# class Flight(BaseModel):
#     """
#     DEPRECATED: Vuelo asociado a un evento.
#     Usar Activity con activity_type='flight' en su lugar.
#     """
#
#     STATUS_CHOICES = [
#         ('scheduled', 'Programado'),
#         ('confirmed', 'Confirmado'),
#         ('checked_in', 'Check-in Realizado'),
#         ('boarding', 'Abordando'),
#         ('departed', 'Despegado'),
#         ('in_flight', 'En Vuelo'),
#         ('landed', 'Aterrizado'),
#         ('delayed', 'Retrasado'),
#         ('cancelled', 'Cancelado'),
#     ]
#
#     event = models.ForeignKey(
#         Event,
#         on_delete=models.CASCADE,
#         related_name='flights',
#         null=True,
#         blank=True,
#         verbose_name='Evento',
#         help_text='Evento asociado (opcional)'
#     )
#
#     tour = models.ForeignKey(
#         'tours.Tour',
#         on_delete=models.CASCADE,
#         related_name='flights',
#         verbose_name='Tour',
#         help_text='Tour asociado'
#     )
#
#     flight_number = models.CharField(
#         max_length=20,
#         verbose_name='Número de Vuelo',
#         help_text='Número de vuelo (e.g., AA1234)'
#     )
#
#     airline = models.CharField(
#         max_length=100,
#         verbose_name='Aerolínea',
#         help_text='Nombre de la aerolínea'
#     )
#
#     departure_airport = models.CharField(
#         max_length=100,
#         verbose_name='Aeropuerto de Salida',
#         help_text='Código o nombre del aeropuerto'
#     )
#
#     arrival_airport = models.CharField(
#         max_length=100,
#         verbose_name='Aeropuerto de Llegada',
#         help_text='Código o nombre del aeropuerto'
#     )
#
#     departure_time = models.DateTimeField(
#         verbose_name='Hora de Salida',
#         help_text='Hora programada de salida',
#         db_index=True
#     )
#
#     arrival_time = models.DateTimeField(
#         verbose_name='Hora de Llegada',
#         help_text='Hora programada de llegada'
#     )
#
#     booking_reference = models.CharField(
#         max_length=50,
#         blank=True,
#         verbose_name='Referencia de Reserva',
#         help_text='Código de reserva/PNR'
#     )
#
#     status = models.CharField(
#         max_length=20,
#         choices=STATUS_CHOICES,
#         default='scheduled',
#         verbose_name='Estado',
#         help_text='Estado del vuelo'
#     )
#
#     gate = models.CharField(
#         max_length=10,
#         blank=True,
#         verbose_name='Puerta',
#         help_text='Puerta de embarque'
#     )
#
#     terminal = models.CharField(
#         max_length=10,
#         blank=True,
#         verbose_name='Terminal',
#         help_text='Terminal del aeropuerto'
#     )
#
#     seat_numbers = models.CharField(
#         max_length=100,
#         blank=True,
#         verbose_name='Asientos',
#         help_text='Números de asiento (e.g., 12A, 12B)'
#     )
#
#     baggage_info = models.TextField(
#         blank=True,
#         verbose_name='Información de Equipaje',
#         help_text='Detalles sobre equipaje'
#     )
#
#     cost = models.DecimalField(
#         max_digits=10,
#         decimal_places=2,
#         null=True,
#         blank=True,
#         validators=[MinValueValidator(Decimal('0.00'))],
#         verbose_name='Costo',
#         help_text='Costo del vuelo'
#     )
#
#     currency = models.CharField(
#         max_length=3,
#         default='USD',
#         verbose_name='Moneda',
#         help_text='Moneda del costo'
#     )
#
#     notes = models.TextField(
#         blank=True,
#         verbose_name='Notas',
#         help_text='Notas adicionales sobre el vuelo'
#     )
#
#     class Meta:
#         db_table = 'flights'
#         verbose_name = 'Vuelo'
#         verbose_name_plural = 'Vuelos'
#         ordering = ['departure_time']
#         indexes = [
#             models.Index(fields=['tour', 'departure_time']),
#             models.Index(fields=['event', 'departure_time']),
#             models.Index(fields=['status']),
#         ]
#
#     def __str__(self):
#         return f"{self.flight_number} - {self.departure_airport} → {self.arrival_airport}"
#
#     def get_duration(self):
#         delta = self.arrival_time - self.departure_time
#         hours = delta.seconds // 3600
#         minutes = (delta.seconds % 3600) // 60
#         return f"{hours}h {minutes}m"
#
#     def is_departed(self):
#         return self.departure_time < timezone.now()
#
#     def is_arrived(self):
#         return self.arrival_time < timezone.now()


class Setlist(BaseModel):
    """
    Lista de canciones para un evento.

    Gestiona el setlist (lista de canciones) de un concierto.

    Atributos:
        event: Evento asociado
        name: Nombre del setlist
        type: Tipo de setlist (main, encore, soundcheck)
        notes: Notas adicionales
        is_confirmed: Si el setlist está confirmado
    """

    SETLIST_TYPES = [
        ('main', 'Set Principal'),
        ('encore', 'Encore'),
        ('soundcheck', 'Soundcheck'),
        ('meet_greet', 'Meet & Greet'),
    ]

    event = models.ForeignKey(
        Event,
        on_delete=models.CASCADE,
        related_name='setlists',
        verbose_name='Evento',
        help_text='Evento del setlist'
    )

    name = models.CharField(
        max_length=255,
        blank=True,
        verbose_name='Nombre',
        help_text='Nombre del setlist (opcional)'
    )

    type = models.CharField(
        max_length=20,
        choices=SETLIST_TYPES,
        default='main',
        verbose_name='Tipo',
        help_text='Tipo de setlist'
    )

    notes = models.TextField(
        blank=True,
        verbose_name='Notas',
        help_text='Notas sobre el setlist'
    )

    is_confirmed = models.BooleanField(
        default=False,
        verbose_name='Confirmado',
        help_text='Si el setlist está confirmado'
    )

    class Meta:
        db_table = 'setlists'
        verbose_name = 'Setlist'
        verbose_name_plural = 'Setlists'
        ordering = ['event', 'type']

    def __str__(self):
        type_name = dict(self.SETLIST_TYPES).get(self.type, self.type)
        return f"{self.event.title} - {type_name}"

    def get_total_songs(self):
        """Retorna el número total de canciones."""
        return self.songs.count()

    def get_total_duration(self):
        """Retorna la duración total estimada en minutos."""
        total = sum(song.duration_minutes for song in self.songs.all() if song.duration_minutes)
        return total


class SetlistSong(TimeStampedModel):
    """
    Canción individual en un setlist.

    Representa una canción específica en la lista.

    Atributos:
        setlist: Setlist al que pertenece
        song_title: Título de la canción
        artist: Artista (si es cover)
        order: Orden en el setlist
        duration_minutes: Duración en minutos
        notes: Notas sobre la canción
        is_cover: Si es una versión
    """

    setlist = models.ForeignKey(
        Setlist,
        on_delete=models.CASCADE,
        related_name='songs',
        verbose_name='Setlist',
        help_text='Setlist al que pertenece'
    )

    song_title = models.CharField(
        max_length=255,
        verbose_name='Título',
        help_text='Título de la canción'
    )

    artist = models.CharField(
        max_length=255,
        blank=True,
        verbose_name='Artista',
        help_text='Artista original (si es cover)'
    )

    order = models.PositiveIntegerField(
        default=0,
        verbose_name='Orden',
        help_text='Orden en el setlist'
    )

    duration_minutes = models.PositiveIntegerField(
        null=True,
        blank=True,
        verbose_name='Duración (min)',
        help_text='Duración en minutos'
    )

    notes = models.TextField(
        blank=True,
        verbose_name='Notas',
        help_text='Notas sobre la canción'
    )

    is_cover = models.BooleanField(
        default=False,
        verbose_name='Es Cover',
        help_text='Si es una versión de otro artista'
    )

    class Meta:
        db_table = 'setlist_songs'
        verbose_name = 'Canción de Setlist'
        verbose_name_plural = 'Canciones de Setlist'
        ordering = ['setlist', 'order']
        unique_together = [['setlist', 'order']]

    def __str__(self):
        if self.artist:
            return f"{self.order}. {self.song_title} ({self.artist})"
        return f"{self.order}. {self.song_title}"


# ============================================================================
# ACTIVITY TYPES Y ACTIVITIES
# ============================================================================


class ActivityType(BaseModel):
    """
    Tipo de actividad personalizable por usuario.

    Permite a cada usuario definir sus propios tipos de actividades
    además de los tipos predeterminados del sistema.

    Atributos:
        user: Usuario propietario (null para tipos del sistema)
        code: Código único del tipo (ej: flight, hotel_checkin)
        name: Nombre visible (ej: Vuelo, Check-in Hotel)
        category: Categoría del tipo (logistics, production, media, etc.)
        description: Descripción del tipo
        icon: Icono para UI
        color: Color hex para UI
        is_system: Si es un tipo del sistema (no editable/eliminable)
        metadata_schema: Schema JSON que define los campos de metadata
        display_order: Orden de visualización
    """

    CATEGORY_CHOICES = [
        ('logistics', 'Logística'),
        ('production', 'Producción'),
        ('media', 'Prensa y Medios'),
        ('meetings', 'Reuniones'),
        ('fan', 'Fan Engagement'),
        ('personal', 'Personal'),
        ('other', 'Otros'),
    ]

    # Usuario propietario (null = tipo del sistema)
    user = models.ForeignKey(
        'authentication.User',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='activity_types',
        verbose_name='Usuario',
        help_text='Propietario del tipo. Null para tipos del sistema.'
    )

    # Identificación
    code = models.CharField(
        max_length=50,
        verbose_name='Código',
        help_text='Código único del tipo (ej: flight, soundcheck)'
    )
    name = models.CharField(
        max_length=100,
        verbose_name='Nombre',
        help_text='Nombre visible del tipo'
    )
    category = models.CharField(
        max_length=20,
        choices=CATEGORY_CHOICES,
        default='other',
        db_index=True,
        verbose_name='Categoría'
    )
    description = models.TextField(
        blank=True,
        verbose_name='Descripción'
    )

    # Presentación
    icon = models.CharField(
        max_length=50,
        blank=True,
        default='calendar',
        verbose_name='Icono',
        help_text='Nombre del icono para UI'
    )
    color = models.CharField(
        max_length=7,
        default='#3B82F6',
        verbose_name='Color',
        help_text='Color hex para UI'
    )
    display_order = models.PositiveIntegerField(
        default=0,
        verbose_name='Orden'
    )

    # Control
    is_system = models.BooleanField(
        default=False,
        verbose_name='Tipo del sistema',
        help_text='Los tipos del sistema no pueden ser editados ni eliminados'
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name='Activo'
    )

    # Schema de metadata
    metadata_schema = models.JSONField(
        default=dict,
        blank=True,
        verbose_name='Schema de metadata',
        help_text='Define los campos esperados en metadata de la actividad'
    )

    # Configuración específica del tipo
    has_destination = models.BooleanField(
        default=False,
        verbose_name='Tiene destino',
        help_text='True para vuelos, transportes (tienen origen y destino)'
    )
    has_duration = models.BooleanField(
        default=True,
        verbose_name='Tiene duración',
        help_text='Si la actividad tiene hora de fin'
    )
    default_duration_minutes = models.PositiveIntegerField(
        default=60,
        verbose_name='Duración por defecto (min)'
    )

    # Configuración de notificaciones
    default_reminder_minutes = models.JSONField(
        default=list,
        blank=True,
        verbose_name='Recordatorios por defecto',
        help_text='Lista de minutos antes para enviar recordatorios. Ej: [60, 30, 15]'
    )

    class Meta:
        db_table = 'activity_types'
        verbose_name = 'Tipo de Actividad'
        verbose_name_plural = 'Tipos de Actividad'
        ordering = ['category', 'display_order', 'name']
        # Código único por usuario (o sistema)
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'code'],
                name='unique_activity_type_per_user'
            ),
        ]
        indexes = [
            models.Index(fields=['user', 'is_active']),
            models.Index(fields=['category', 'is_active']),
        ]

    def __str__(self):
        if self.user:
            return f"{self.name} ({self.user.email})"
        return f"{self.name} (Sistema)"

    def clean(self):
        """Validación del modelo."""
        from django.core.exceptions import ValidationError

        # Validar schema de metadata si existe
        if self.metadata_schema:
            if not isinstance(self.metadata_schema, dict):
                raise ValidationError({
                    'metadata_schema': 'Debe ser un objeto JSON válido'
                })

    def validate_metadata(self, metadata):
        """
        Valida metadata contra el schema definido.

        Args:
            metadata: dict con los datos a validar

        Returns:
            tuple: (is_valid: bool, errors: list)
        """
        if not self.metadata_schema:
            return True, []

        errors = []
        schema = self.metadata_schema

        # Validar campos requeridos
        required_fields = schema.get('required', [])
        for field in required_fields:
            if field not in metadata or metadata[field] is None:
                errors.append(f"Campo requerido faltante: {field}")

        # Validar tipos de campos
        field_types = schema.get('fields', {})
        for field_name, field_config in field_types.items():
            if field_name in metadata and metadata[field_name] is not None:
                expected_type = field_config.get('type', 'string')
                value = metadata[field_name]

                if expected_type == 'string' and not isinstance(value, str):
                    errors.append(f"{field_name} debe ser texto")
                elif expected_type == 'number' and not isinstance(value, (int, float)):
                    errors.append(f"{field_name} debe ser número")
                elif expected_type == 'boolean' and not isinstance(value, bool):
                    errors.append(f"{field_name} debe ser booleano")
                elif expected_type == 'array' and not isinstance(value, list):
                    errors.append(f"{field_name} debe ser una lista")
                elif expected_type == 'object' and not isinstance(value, dict):
                    errors.append(f"{field_name} debe ser un objeto")

        return len(errors) == 0, errors

    def get_metadata_template(self):
        """
        Retorna un template de metadata con valores por defecto.

        Returns:
            dict: Template de metadata
        """
        if not self.metadata_schema:
            return {}

        template = {}
        fields = self.metadata_schema.get('fields', {})

        for field_name, field_config in fields.items():
            default = field_config.get('default')
            if default is not None:
                template[field_name] = default

        return template


class Activity(BaseModel):
    """
    Modelo unificado para todas las actividades de un tour.

    Maneja: vuelos, alojamientos, reuniones, entrevistas, soundchecks,
    transportes, y cualquier otra actividad programada.

    Los datos específicos de cada tipo se almacenan en el campo metadata
    y se validan contra el schema del ActivityType.

    Atributos:
        tour: Tour asociado
        event: Evento asociado (opcional)
        venue: Venue donde se realiza (opcional)
        activity_type: Tipo de actividad (ForeignKey a ActivityType)
        title: Título de la actividad
        description: Descripción
        scheduled_at: Fecha/hora de inicio (UTC)
        end_at: Fecha/hora de fin (UTC)
        timezone: Zona horaria de la ubicación de inicio
        destination_name: Nombre del destino (para vuelos/transportes)
        destination_timezone: Zona horaria del destino
        status: Estado de la actividad
        priority: Prioridad
        metadata: Datos específicos del tipo (JSON)
        cost: Costo asociado
    """

    STATUS_CHOICES = [
        ('draft', 'Borrador'),
        ('scheduled', 'Programado'),
        ('confirmed', 'Confirmado'),
        ('in_progress', 'En Progreso'),
        ('completed', 'Completado'),
        ('cancelled', 'Cancelado'),
        ('delayed', 'Retrasado'),
    ]

    PRIORITY_CHOICES = [
        ('low', 'Baja'),
        ('normal', 'Normal'),
        ('high', 'Alta'),
        ('urgent', 'Urgente'),
    ]

    # ==================== RELACIONES ====================
    tour = models.ForeignKey(
        'tours.Tour',
        on_delete=models.CASCADE,
        related_name='activities',
        verbose_name='Tour'
    )
    event = models.ForeignKey(
        'Event',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='activities',
        verbose_name='Evento asociado'
    )
    venue = models.ForeignKey(
        'Venue',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='activities',
        verbose_name='Venue'
    )
    activity_type = models.ForeignKey(
        ActivityType,
        on_delete=models.PROTECT,
        related_name='activities',
        verbose_name='Tipo de actividad'
    )
    created_by = models.ForeignKey(
        'authentication.User',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_activities',
        verbose_name='Creado por'
    )

    # ==================== INFORMACIÓN BÁSICA ====================
    title = models.CharField(
        max_length=200,
        verbose_name='Título'
    )
    description = models.TextField(
        blank=True,
        verbose_name='Descripción'
    )

    # ==================== PROGRAMACIÓN ====================
    scheduled_at = models.DateTimeField(
        db_index=True,
        verbose_name='Fecha/hora inicio',
        help_text='Almacenado en UTC. Para vuelos: hora de salida.'
    )
    end_at = models.DateTimeField(
        null=True,
        blank=True,
        db_index=True,
        verbose_name='Fecha/hora fin',
        help_text='Para vuelos: hora de llegada.'
    )

    # ==================== UBICACIÓN Y TIMEZONE ====================
    location_name = models.CharField(
        max_length=200,
        blank=True,
        verbose_name='Nombre del lugar',
        help_text='Para vuelos: código del aeropuerto origen (ej: JFK)'
    )
    location_address = models.TextField(
        blank=True,
        verbose_name='Dirección'
    )
    timezone = models.CharField(
        max_length=50,
        default='UTC',
        verbose_name='Zona horaria',
        help_text='Timezone de la ubicación de inicio'
    )

    # Para actividades con destino (vuelos, transportes)
    destination_name = models.CharField(
        max_length=200,
        blank=True,
        verbose_name='Destino',
        help_text='Para vuelos: código del aeropuerto llegada (ej: MAD)'
    )
    destination_address = models.TextField(
        blank=True,
        verbose_name='Dirección destino'
    )
    destination_timezone = models.CharField(
        max_length=50,
        blank=True,
        verbose_name='Timezone destino',
        help_text='Zona horaria del destino (solo para vuelos/transportes)'
    )

    # ==================== ESTADO Y PRIORIDAD ====================
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='scheduled',
        db_index=True,
        verbose_name='Estado'
    )
    priority = models.CharField(
        max_length=10,
        choices=PRIORITY_CHOICES,
        default='normal',
        db_index=True,
        verbose_name='Prioridad'
    )

    # ==================== PARTICIPANTES ====================
    attendees = models.ManyToManyField(
        'tours.TourMember',
        blank=True,
        related_name='activities',
        verbose_name='Participantes'
    )

    # ==================== METADATA ESPECÍFICA POR TIPO ====================
    metadata = models.JSONField(
        default=dict,
        blank=True,
        verbose_name='Datos adicionales',
        help_text='Datos específicos según el tipo de actividad'
    )

    # ==================== COSTOS ====================
    cost = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name='Costo'
    )
    currency = models.CharField(
        max_length=3,
        default='USD',
        verbose_name='Moneda'
    )

    # ==================== SINCRONIZACIÓN EXTERNA ====================
    external_id = models.CharField(
        max_length=255,
        blank=True,
        db_index=True,
        verbose_name='ID externo',
        help_text='ID en sistema externo (Cirium para vuelos, etc.)'
    )
    external_source = models.CharField(
        max_length=50,
        blank=True,
        verbose_name='Fuente externa',
        help_text='Sistema de origen (cirium, google_calendar, etc.)'
    )
    last_synced_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Última sincronización'
    )

    # ==================== NOTAS Y CONTROL ====================
    notes = models.TextField(
        blank=True,
        verbose_name='Notas'
    )
    completed_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Completada en'
    )
    all_day = models.BooleanField(
        default=False,
        verbose_name='Todo el día',
        help_text='Si es un evento de todo el día (día libre, etc.)'
    )

    class Meta:
        db_table = 'activities'
        verbose_name = 'Actividad'
        verbose_name_plural = 'Actividades'
        ordering = ['scheduled_at']
        indexes = [
            models.Index(fields=['tour', 'scheduled_at']),
            models.Index(fields=['tour', 'activity_type']),
            models.Index(fields=['event', 'scheduled_at']),
            models.Index(fields=['status', 'scheduled_at']),
            models.Index(fields=['external_id', 'external_source']),
        ]

    def __str__(self):
        return f"{self.activity_type.name}: {self.title}"

    def clean(self):
        """Validación del modelo."""
        from django.core.exceptions import ValidationError

        # Validar metadata contra el schema del tipo
        if self.activity_type and self.metadata:
            is_valid, errors = self.activity_type.validate_metadata(self.metadata)
            if not is_valid:
                raise ValidationError({
                    'metadata': errors
                })

        # Validar que end_at sea posterior a scheduled_at
        if self.end_at and self.end_at <= self.scheduled_at:
            raise ValidationError({
                'end_at': 'La hora de fin debe ser posterior a la hora de inicio'
            })

    def save(self, *args, **kwargs):
        # Auto-derivar timezone del venue si existe y no está especificado
        if self.venue and (not self.timezone or self.timezone == 'UTC'):
            if self.venue.timezone and self.venue.timezone != 'UTC':
                self.timezone = self.venue.timezone

        # Auto-generar título si está vacío
        if not self.title and self.activity_type:
            self.title = self._generate_default_title()

        super().save(*args, **kwargs)

    def _generate_default_title(self):
        """Genera un título por defecto según el tipo."""
        if self.activity_type.code == 'flight':
            flight_num = self.metadata.get('flight_number', '')
            origin = self.location_name or ''
            dest = self.destination_name or ''
            if flight_num:
                return f"Vuelo {flight_num}"
            if origin and dest:
                return f"Vuelo {origin} → {dest}"
            return "Vuelo"

        if self.activity_type.code in ('hotel_checkin', 'hotel_checkout'):
            hotel = self.metadata.get('hotel_name', self.location_name or '')
            action = 'Check-in' if self.activity_type.code == 'hotel_checkin' else 'Check-out'
            return f"{action} {hotel}".strip()

        return self.activity_type.name

    # ==================== TIMEZONE METHODS ====================

    def get_timezone(self):
        """
        Obtiene la zona horaria de inicio de la actividad.

        Prioridad:
        1. timezone explícito de la actividad
        2. timezone del venue asociado
        3. timezone del evento asociado
        4. UTC como fallback
        """
        if self.timezone and self.timezone != 'UTC':
            return self.timezone
        if self.venue and self.venue.timezone:
            return self.venue.timezone
        if self.event:
            return self.event.get_timezone()
        return 'UTC'

    def get_destination_timezone(self):
        """
        Obtiene la zona horaria de destino (para vuelos/transportes).

        Returns:
            str: Timezone del destino o el mismo timezone de origen
        """
        if self.destination_timezone:
            return self.destination_timezone
        return self.get_timezone()

    def get_start_local(self):
        """Retorna scheduled_at en la zona horaria local de origen."""
        import pytz
        tz = pytz.timezone(self.get_timezone())
        return self.scheduled_at.astimezone(tz)

    def get_end_local(self):
        """
        Retorna end_at en la zona horaria local de destino.

        Para vuelos: hora de llegada en timezone del aeropuerto de llegada.
        Para otras actividades: hora de fin en timezone de origen.
        """
        if not self.end_at:
            return None
        import pytz

        # Para vuelos y transportes, usar timezone de destino
        if self.activity_type.has_destination and self.destination_timezone:
            tz = pytz.timezone(self.destination_timezone)
        else:
            tz = pytz.timezone(self.get_timezone())

        return self.end_at.astimezone(tz)

    # ==================== TYPE HELPERS ====================

    def is_flight(self):
        """True si es un vuelo."""
        return self.activity_type.code == 'flight'

    def is_lodging(self):
        """True si es check-in o check-out de hotel."""
        return self.activity_type.code in ('hotel_checkin', 'hotel_checkout')

    def is_meeting(self):
        """True si es una reunión."""
        return self.activity_type.category == 'meetings'

    def is_urgent(self):
        """True si es urgente."""
        return self.priority == 'urgent'

    def has_destination(self):
        """True si la actividad tiene un destino diferente al origen."""
        return self.activity_type.has_destination

    # ==================== FLIGHT-SPECIFIC METHODS ====================

    def get_flight_number(self):
        """Obtiene el número de vuelo desde metadata."""
        if not self.is_flight():
            return None
        return self.metadata.get('flight_number')

    def get_airline(self):
        """Obtiene la aerolínea desde metadata."""
        if not self.is_flight():
            return None
        return self.metadata.get('airline')

    def get_flight_duration(self):
        """Calcula la duración del vuelo."""
        if not self.is_flight() or not self.end_at:
            return None
        delta = self.end_at - self.scheduled_at
        total_seconds = int(delta.total_seconds())
        hours = total_seconds // 3600
        minutes = (total_seconds % 3600) // 60
        return f"{hours}h {minutes}m"

    def get_departure_airport(self):
        """Código del aeropuerto de salida."""
        if not self.is_flight():
            return None
        airport_data = self.metadata.get('departure_airport', {})
        if isinstance(airport_data, dict):
            return airport_data.get('code', self.location_name)
        return self.location_name

    def get_arrival_airport(self):
        """Código del aeropuerto de llegada."""
        if not self.is_flight():
            return None
        airport_data = self.metadata.get('arrival_airport', {})
        if isinstance(airport_data, dict):
            return airport_data.get('code', self.destination_name)
        return self.destination_name

    # ==================== LODGING-SPECIFIC METHODS ====================

    def get_hotel_name(self):
        """Obtiene el nombre del hotel desde metadata."""
        if not self.is_lodging():
            return None
        return self.metadata.get('hotel_name', self.location_name)

    def get_confirmation_number(self):
        """Obtiene el número de confirmación desde metadata."""
        return self.metadata.get('confirmation_number')

    # ==================== STATUS METHODS ====================

    def is_past(self):
        """Verifica si la actividad ya pasó."""
        return self.scheduled_at < timezone.now()

    def is_in_progress(self):
        """Verifica si la actividad está en progreso."""
        now = timezone.now()
        if self.end_at:
            return self.scheduled_at <= now <= self.end_at
        return self.status == 'in_progress'

    def mark_completed(self):
        """Marca la actividad como completada."""
        self.status = 'completed'
        self.completed_at = timezone.now()
        self.save(update_fields=['status', 'completed_at', 'updated_at'])
