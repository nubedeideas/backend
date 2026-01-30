"""
Admin para la app Tours.
"""

from django.contrib import admin
from django.utils.html import format_html
from .models import Tour, TourMember


class TourMemberInline(admin.TabularInline):
    """
    Inline para miembros del tour.
    """

    model = TourMember
    extra = 0
    fields = ['user', 'role', 'position', 'is_active', 'joined_at']
    readonly_fields = ['joined_at']
    autocomplete_fields = ['user']


@admin.register(Tour)
class TourAdmin(admin.ModelAdmin):
    """
    Admin para el modelo Tour.
    """

    list_display = [
        'name',
        'artist_name',
        'owner',
        'status',
        'start_date',
        'end_date',
        'members_count_display',
        'has_spotify_display',
        'created_at'
    ]
    list_filter = ['status', 'start_date', 'created_at']
    search_fields = [
        'name',
        'artist_name',
        'owner__email',
        'description'
    ]
    readonly_fields = [
        'uuid',
        'created_at',
        'updated_at',
        'duration_days',
        'spotify_synced_at',
        'google_sheet_synced_at'
    ]
    autocomplete_fields = ['owner']
    date_hierarchy = 'start_date'
    ordering = ['-start_date', '-created_at']
    inlines = [TourMemberInline]

    fieldsets = (
        ('Información Básica', {
            'fields': (
                'uuid',
                'owner',
                'name',
                'description',
                'artist_name',
                'genre',
                'status'
            )
        }),
        ('Fechas', {
            'fields': (
                'start_date',
                'end_date',
                'duration_days'
            )
        }),
        ('Información Financiera', {
            'fields': (
                'budget',
                'currency',
                'team_size'
            ),
            'classes': ('collapse',)
        }),
        ('Integración Spotify', {
            'fields': (
                'spotify_artist_id',
                'spotify_artist_url',
                'spotify_image_url',
                'spotify_followers',
                'spotify_synced_at'
            ),
            'classes': ('collapse',)
        }),
        ('Integración Google Sheets', {
            'fields': (
                'google_sheet_id',
                'google_sheet_url',
                'google_sheet_synced_at'
            ),
            'classes': ('collapse',)
        }),
        ('Configuración', {
            'fields': (
                'enable_notifications',
                'notification_channels',
                'tags',
                'settings'
            ),
            'classes': ('collapse',)
        }),
        ('Notas', {
            'fields': ('notes',),
            'classes': ('collapse',)
        }),
        ('Metadata', {
            'fields': (
                'created_at',
                'updated_at'
            ),
            'classes': ('collapse',)
        })
    )

    def members_count_display(self, obj):
        """
        Muestra el número de miembros activos.
        """
        count = obj.members.filter(is_active=True).count()
        return format_html(
            '<span style="font-weight: bold;">{}</span> miembros',
            count
        )

    members_count_display.short_description = 'Miembros'

    def has_spotify_display(self, obj):
        """
        Muestra si tiene integración con Spotify.
        """
        if obj.has_spotify_integration:
            return format_html(
                '<span style="color: #1DB954;">✓ Spotify</span>'
            )
        return format_html('<span style="color: #999;">—</span>')

    has_spotify_display.short_description = 'Integración'

    def get_queryset(self, request):
        """
        Optimiza el queryset con prefetch.
        """
        qs = super().get_queryset(request)
        return qs.select_related('owner').prefetch_related('members')


@admin.register(TourMember)
class TourMemberAdmin(admin.ModelAdmin):
    """
    Admin para el modelo TourMember.
    """

    list_display = [
        'user',
        'tour',
        'role',
        'position',
        'is_active',
        'joined_at'
    ]
    list_filter = ['role', 'is_active', 'joined_at']
    search_fields = [
        'user__email',
        'user__first_name',
        'user__last_name',
        'tour__name',
        'position'
    ]
    readonly_fields = [
        'uuid',
        'created_at',
        'updated_at',
        'joined_at',
        'left_at'
    ]
    autocomplete_fields = ['tour', 'user']
    date_hierarchy = 'joined_at'
    ordering = ['-joined_at']

    fieldsets = (
        ('Información Básica', {
            'fields': (
                'uuid',
                'tour',
                'user',
                'role',
                'position'
            )
        }),
        ('Estado', {
            'fields': (
                'is_active',
                'joined_at',
                'left_at'
            )
        }),
        ('Notas', {
            'fields': ('notes',),
            'classes': ('collapse',)
        }),
        ('Metadata', {
            'fields': (
                'created_at',
                'updated_at'
            ),
            'classes': ('collapse',)
        })
    )

    def get_queryset(self, request):
        """
        Optimiza el queryset con select_related.
        """
        qs = super().get_queryset(request)
        return qs.select_related('tour', 'user')
