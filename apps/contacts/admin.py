"""
Configuración del admin de Django para el módulo de Contactos.
"""

from django.contrib import admin
from django.utils.html import format_html
from .models import (
    Contact,
    ContactRole,
    ContactGroup,
    ContactEmail,
    ContactPhone,
    ContactSocialMedia,
    ContactTourRelation
)


@admin.register(ContactRole)
class ContactRoleAdmin(admin.ModelAdmin):
    """Admin para ContactRole."""
    list_display = ['name', 'slug', 'icon', 'color_badge', 'is_active', 'contact_count']
    list_filter = ['is_active', 'created_at']
    search_fields = ['name', 'slug']
    prepopulated_fields = {'slug': ('name',)}

    def color_badge(self, obj):
        """Muestra el color como badge."""
        return format_html(
            '<span style="background-color: {}; padding: 5px 10px; color: white; border-radius: 3px;">{}</span>',
            obj.color, obj.color
        )
    color_badge.short_description = 'Color'

    def contact_count(self, obj):
        """Muestra el número de contactos."""
        return obj.contacts.count()
    contact_count.short_description = 'Contactos'


@admin.register(ContactGroup)
class ContactGroupAdmin(admin.ModelAdmin):
    """Admin para ContactGroup."""
    list_display = ['name', 'tour', 'created_by', 'contact_count', 'created_at']
    list_filter = ['tour', 'created_by', 'created_at']
    search_fields = ['name', 'description']
    prepopulated_fields = {'slug': ('name',)}

    def contact_count(self, obj):
        """Muestra el número de contactos."""
        return obj.contacts.count()
    contact_count.short_description = 'Contactos'


class ContactEmailInline(admin.TabularInline):
    """Inline para emails."""
    model = ContactEmail
    extra = 0


class ContactPhoneInline(admin.TabularInline):
    """Inline para teléfonos."""
    model = ContactPhone
    extra = 0


class ContactSocialMediaInline(admin.TabularInline):
    """Inline para redes sociales."""
    model = ContactSocialMedia
    extra = 0


@admin.register(Contact)
class ContactAdmin(admin.ModelAdmin):
    """Admin para Contact."""
    list_display = [
        'display_name',
        'contact_type',
        'role',
        'primary_email',
        'primary_phone',
        'country',
        'is_favorite',
        'is_emergency'
    ]
    list_filter = ['contact_type', 'role', 'is_favorite', 'is_emergency', 'country', 'created_at']
    search_fields = ['first_name', 'last_name', 'company_name', 'primary_email', 'primary_phone']
    filter_horizontal = ['groups']
    inlines = [ContactEmailInline, ContactPhoneInline, ContactSocialMediaInline]

    def display_name(self, obj):
        """Muestra el nombre para mostrar."""
        return obj.get_display_name()
    display_name.short_description = 'Nombre'
