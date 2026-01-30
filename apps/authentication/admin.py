"""
Admin para la app authentication.
"""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.translation import gettext_lazy as _
from .models import User, MagicLink, Session


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """
    Admin personalizado para el modelo User.
    """

    list_display = ['email', 'first_name', 'last_name', 'is_active', 'is_verified', 'is_staff', 'created_at']
    list_filter = ['is_active', 'is_verified', 'is_staff', 'is_superuser', 'created_at']
    search_fields = ['email', 'first_name', 'last_name', 'phone_number']
    ordering = ['-created_at']
    readonly_fields = ['uuid', 'created_at', 'updated_at', 'last_login', 'email_verified_at']

    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        (_('Información Personal'), {'fields': ('first_name', 'last_name', 'phone_number', 'avatar', 'bio')}),
        (_('Configuración'), {'fields': ('timezone', 'language')}),
        (_('Integraciones'), {'fields': ('google_id', 'telegram_id', 'telegram_username')}),
        (_('Permisos'), {'fields': ('is_active', 'is_verified', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        (_('Metadata'), {'fields': ('uuid', 'created_at', 'updated_at', 'last_login', 'email_verified_at', 'last_login_ip')}),
    )

    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'password1', 'password2', 'first_name', 'last_name'),
        }),
    )


@admin.register(MagicLink)
class MagicLinkAdmin(admin.ModelAdmin):
    """
    Admin para MagicLink.
    """

    list_display = ['email', 'token', 'is_used', 'expires_at', 'created_at']
    list_filter = ['is_used', 'created_at', 'expires_at']
    search_fields = ['email', 'token']
    ordering = ['-created_at']
    readonly_fields = ['uuid', 'token', 'created_at', 'updated_at', 'used_at']


@admin.register(Session)
class SessionAdmin(admin.ModelAdmin):
    """
    Admin para Session.
    """

    list_display = ['user', 'device_name', 'is_active', 'last_activity', 'ip_address']
    list_filter = ['is_active', 'created_at', 'last_activity']
    search_fields = ['user__email', 'ip_address', 'device_name']
    ordering = ['-last_activity']
    readonly_fields = ['uuid', 'created_at', 'updated_at', 'refresh_token']
