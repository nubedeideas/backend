"""
Configuración del admin de Django para el módulo de Eventos.
"""

from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils import timezone
from .models import Event, EventCategory, Venue, Setlist, SetlistSong, ActivityType, Activity


@admin.register(EventCategory)
class EventCategoryAdmin(admin.ModelAdmin):
    """
    Admin para EventCategory.
    """
    list_display = ['name', 'slug', 'icon', 'color_badge', 'is_active', 'event_count']
    list_filter = ['is_active', 'created_at']
    search_fields = ['name', 'slug', 'description']
    prepopulated_fields = {'slug': ('name',)}
    readonly_fields = ['uuid', 'created_at', 'updated_at']

    fieldsets = (
        ('Información Básica', {
            'fields': ('name', 'slug', 'description', 'is_active')
        }),
        ('Visualización', {
            'fields': ('icon', 'color')
        }),
        ('Metadata', {
            'fields': ('uuid', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def color_badge(self, obj):
        """Muestra el color como badge."""
        return format_html(
            '<span style="background-color: {}; padding: 5px 10px; color: white; border-radius: 3px;">{}</span>',
            obj.color,
            obj.color
        )
    color_badge.short_description = 'Color'

    def event_count(self, obj):
        """Muestra el número de eventos."""
        count = obj.events.count()
        return format_html('<strong>{}</strong>', count)
    event_count.short_description = 'Eventos'


@admin.register(Venue)
class VenueAdmin(admin.ModelAdmin):
    """
    Admin para Venue.
    """
    list_display = ['name', 'city', 'country', 'venue_type', 'capacity', 'is_verified', 'event_count']
    list_filter = ['venue_type', 'country', 'is_verified', 'created_at']
    search_fields = ['name', 'city', 'country', 'address']
    readonly_fields = ['uuid', 'created_at', 'updated_at', 'full_address_display', 'coordinates_display']

    fieldsets = (
        ('Información Básica', {
            'fields': ('name', 'venue_type', 'capacity')
        }),
        ('Ubicación', {
            'fields': ('address', 'city', 'state', 'country', 'postal_code', 'full_address_display')
        }),
        ('Geolocalización', {
            'fields': ('latitude', 'longitude', 'coordinates_display')
        }),
        ('Contacto', {
            'fields': ('website', 'phone', 'email')
        }),
        ('Información Adicional', {
            'fields': ('notes', 'is_verified')
        }),
        ('Metadata', {
            'fields': ('uuid', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def full_address_display(self, obj):
        """Muestra la dirección completa."""
        return obj.get_full_address()
    full_address_display.short_description = 'Dirección Completa'

    def coordinates_display(self, obj):
        """Muestra las coordenadas."""
        coords = obj.get_coordinates()
        if coords:
            return f"{coords[0]}, {coords[1]}"
        return "No configuradas"
    coordinates_display.short_description = 'Coordenadas'

    def event_count(self, obj):
        """Muestra el número de eventos."""
        count = obj.events.count()
        url = reverse('admin:events_event_changelist') + f'?venue__id__exact={obj.id}'
        return format_html('<a href="{}">{} eventos</a>', url, count)
    event_count.short_description = 'Eventos'


class SetlistInline(admin.TabularInline):
    """
    Inline para setlists en eventos.
    """
    model = Setlist
    extra = 0
    fields = ['name', 'type', 'is_confirmed']
    readonly_fields = ['uuid']


# DEPRECATED: FlightInline - Usar Activity con activity_type='flight'
# class FlightInline(admin.TabularInline):
#     model = Flight
#     extra = 0
#     fields = ['flight_number', 'airline', 'departure_airport', 'arrival_airport', 'departure_time', 'status']
#     readonly_fields = ['uuid']


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    """
    Admin para Event.
    """
    list_display = [
        'title',
        'date',
        'status_badge',
        'venue_link',
        'category',
        'tour_link',
        'is_featured',
        'is_sold_out'
    ]
    list_filter = [
        'status',
        'category',
        'is_featured',
        'is_sold_out',
        'venue__country',
        'created_at'
    ]
    search_fields = ['title', 'description', 'venue__name', 'venue__city']
    readonly_fields = [
        'uuid',
        'created_at',
        'updated_at',
        'is_past',
        'days_until_display',
        'ticket_price_range_display'
    ]
    date_hierarchy = 'date'
    inlines = [SetlistInline]

    fieldsets = (
        ('Información Básica', {
            'fields': ('tour', 'category', 'venue', 'title', 'description')
        }),
        ('Fecha y Horario', {
            'fields': ('date', 'doors_open_time', 'show_start_time', 'expected_end_time', 'days_until_display')
        }),
        ('Estado', {
            'fields': ('status', 'is_featured', 'is_sold_out')
        }),
        ('Tickets', {
            'fields': ('ticket_price_min', 'ticket_price_max', 'currency', 'ticket_url', 'ticket_price_range_display')
        }),
        ('Asistencia', {
            'fields': ('expected_attendance', 'actual_attendance')
        }),
        ('Información Adicional', {
            'fields': ('weather_forecast', 'stage_plot', 'technical_rider', 'hospitality_rider', 'notes'),
            'classes': ('collapse',)
        }),
        ('Metadata', {
            'fields': ('uuid', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def status_badge(self, obj):
        """Muestra el estado como badge de color."""
        colors = {
            'draft': '#6B7280',
            'scheduled': '#3B82F6',
            'confirmed': '#10B981',
            'cancelled': '#EF4444',
            'postponed': '#F59E0B',
            'in_progress': '#8B5CF6',
            'completed': '#059669',
        }
        color = colors.get(obj.status, '#6B7280')
        return format_html(
            '<span style="background-color: {}; padding: 5px 10px; color: white; border-radius: 3px;">{}</span>',
            color,
            obj.get_status_display()
        )
    status_badge.short_description = 'Estado'

    def venue_link(self, obj):
        """Link al venue."""
        url = reverse('admin:events_venue_change', args=[obj.venue.id])
        return format_html('<a href="{}">{}</a>', url, obj.venue.name)
    venue_link.short_description = 'Venue'

    def tour_link(self, obj):
        """Link al tour."""
        url = reverse('admin:tours_tour_change', args=[obj.tour.id])
        return format_html('<a href="{}">{}</a>', url, obj.tour.name)
    tour_link.short_description = 'Tour'

    def days_until_display(self, obj):
        """Muestra días hasta el evento."""
        days = obj.days_until()
        if days < 0:
            return format_html('<span style="color: #6B7280;">Hace {} días</span>', abs(days))
        elif days == 0:
            return format_html('<span style="color: #10B981; font-weight: bold;">HOY</span>')
        else:
            return format_html('<span style="color: #3B82F6;">En {} días</span>', days)
    days_until_display.short_description = 'Días hasta el evento'

    def ticket_price_range_display(self, obj):
        """Muestra el rango de precios."""
        return obj.get_ticket_price_range()
    ticket_price_range_display.short_description = 'Rango de Precios'


@admin.register(ActivityType)
class ActivityTypeAdmin(admin.ModelAdmin):
    """
    Admin para ActivityType.
    """
    list_display = [
        'code',
        'name',
        'category',
        'icon',
        'color_badge',
        'is_system',
        'user',
        'activity_count'
    ]
    list_filter = ['category', 'is_system', 'has_destination', 'has_duration', 'created_at']
    search_fields = ['code', 'name', 'description']
    readonly_fields = ['uuid', 'created_at', 'updated_at']

    fieldsets = (
        ('Información Básica', {
            'fields': ('user', 'code', 'name', 'category', 'description')
        }),
        ('Visualización', {
            'fields': ('icon', 'color', 'display_order')
        }),
        ('Configuración', {
            'fields': ('is_system', 'is_active', 'has_destination', 'has_duration')
        }),
        ('Valores por Defecto', {
            'fields': ('default_duration_minutes', 'default_reminder_minutes')
        }),
        ('Schema de Metadata', {
            'fields': ('metadata_schema',),
            'classes': ('collapse',)
        }),
        ('Metadata', {
            'fields': ('uuid', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def color_badge(self, obj):
        """Muestra el color como badge."""
        return format_html(
            '<span style="background-color: {}; padding: 5px 10px; color: white; border-radius: 3px;">{}</span>',
            obj.color,
            obj.color
        )
    color_badge.short_description = 'Color'

    def activity_count(self, obj):
        """Muestra el número de actividades."""
        count = obj.activities.count()
        return format_html('<strong>{}</strong>', count)
    activity_count.short_description = 'Actividades'


@admin.register(Activity)
class ActivityAdmin(admin.ModelAdmin):
    """
    Admin para Activity.
    """
    list_display = [
        'title',
        'activity_type',
        'scheduled_at',
        'status_badge',
        'venue',
        'tour_link',
        'event_link'
    ]
    list_filter = ['status', 'priority', 'activity_type__category', 'tour', 'created_at']
    search_fields = ['title', 'description', 'location_name', 'destination_name']
    readonly_fields = ['uuid', 'created_at', 'updated_at', 'local_time_display', 'destination_time_display', 'completed_at', 'last_synced_at']
    date_hierarchy = 'scheduled_at'

    fieldsets = (
        ('Información Básica', {
            'fields': ('tour', 'event', 'activity_type', 'title', 'description', 'all_day')
        }),
        ('Horarios', {
            'fields': ('scheduled_at', 'end_at', 'timezone', 'local_time_display')
        }),
        ('Ubicación', {
            'fields': ('venue', 'location_name', 'location_address')
        }),
        ('Destino (para vuelos/transporte)', {
            'fields': ('destination_name', 'destination_address', 'destination_timezone', 'destination_time_display'),
            'classes': ('collapse',)
        }),
        ('Estado', {
            'fields': ('status', 'priority', 'completed_at')
        }),
        ('Costos', {
            'fields': ('cost', 'currency'),
            'classes': ('collapse',)
        }),
        ('Integración Externa', {
            'fields': ('external_id', 'external_source', 'last_synced_at'),
            'classes': ('collapse',)
        }),
        ('Datos Adicionales', {
            'fields': ('metadata', 'notes', 'created_by'),
            'classes': ('collapse',)
        }),
        ('Metadata', {
            'fields': ('uuid', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def status_badge(self, obj):
        """Muestra el estado como badge."""
        colors = {
            'scheduled': '#3B82F6',
            'confirmed': '#10B981',
            'in_progress': '#8B5CF6',
            'completed': '#059669',
            'cancelled': '#EF4444',
            'postponed': '#F59E0B',
        }
        color = colors.get(obj.status, '#6B7280')
        return format_html(
            '<span style="background-color: {}; padding: 5px 10px; color: white; border-radius: 3px;">{}</span>',
            color,
            obj.get_status_display()
        )
    status_badge.short_description = 'Estado'

    def local_time_display(self, obj):
        """Muestra la hora local de inicio."""
        local_dt = obj.get_start_local()
        if local_dt:
            return f"{local_dt.strftime('%Y-%m-%d %H:%M')} ({obj.get_timezone()})"
        return "-"
    local_time_display.short_description = 'Hora Local Inicio'

    def destination_time_display(self, obj):
        """Muestra la hora local de llegada al destino."""
        if obj.activity_type and obj.activity_type.has_destination:
            local_dt = obj.get_end_local()
            if local_dt:
                return f"{local_dt.strftime('%Y-%m-%d %H:%M')} ({obj.get_destination_timezone()})"
        return "-"
    destination_time_display.short_description = 'Hora Local Destino'

    def tour_link(self, obj):
        """Link al tour."""
        url = reverse('admin:tours_tour_change', args=[obj.tour.id])
        return format_html('<a href="{}">{}</a>', url, obj.tour.name)
    tour_link.short_description = 'Tour'

    def event_link(self, obj):
        """Link al evento."""
        if obj.event:
            url = reverse('admin:events_event_change', args=[obj.event.id])
            return format_html('<a href="{}">{}</a>', url, obj.event.title)
        return "-"
    event_link.short_description = 'Evento'


# =============================================================================
# DEPRECATED: FlightAdmin
# =============================================================================
# @admin.register(Flight)
# class FlightAdmin(admin.ModelAdmin):
#     """DEPRECATED: Usar ActivityAdmin con activity_type='flight'."""
#     pass


class SetlistSongInline(admin.TabularInline):
    """
    Inline para canciones en setlists.
    """
    model = SetlistSong
    extra = 1
    fields = ['order', 'song_title', 'artist', 'duration_minutes', 'is_cover']
    ordering = ['order']


@admin.register(Setlist)
class SetlistAdmin(admin.ModelAdmin):
    """
    Admin para Setlist.
    """
    list_display = ['event', 'type', 'is_confirmed', 'total_songs_display', 'total_duration_display']
    list_filter = ['type', 'is_confirmed', 'event__tour', 'created_at']
    search_fields = ['name', 'event__title']
    readonly_fields = ['uuid', 'created_at', 'updated_at']
    inlines = [SetlistSongInline]

    fieldsets = (
        ('Información Básica', {
            'fields': ('event', 'name', 'type', 'is_confirmed')
        }),
        ('Notas', {
            'fields': ('notes',)
        }),
        ('Metadata', {
            'fields': ('uuid', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def total_songs_display(self, obj):
        """Muestra el total de canciones."""
        count = obj.get_total_songs()
        return format_html('<strong>{}</strong> canciones', count)
    total_songs_display.short_description = 'Total Canciones'

    def total_duration_display(self, obj):
        """Muestra la duración total."""
        duration = obj.get_total_duration()
        return f"{duration} min" if duration else "-"
    total_duration_display.short_description = 'Duración'
