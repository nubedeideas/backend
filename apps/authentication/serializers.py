"""
Serializers para autenticación en Giras.
"""

from rest_framework import serializers
from django.contrib.auth import get_user_model
from apps.core.serializers import BaseModelSerializer
from .models import MagicLink, Session

User = get_user_model()


class UserSerializer(BaseModelSerializer):
    """
    Serializer para el modelo User.

    Excluye campos sensibles como tokens y contraseñas.
    """

    full_name = serializers.SerializerMethodField()

    class Meta:
        model = User
        exclude = [
            'id', 'deleted_at', 'is_deleted', 'password',
            'google_access_token', 'google_refresh_token'
        ]
        read_only_fields = [
            'uuid', 'created_at', 'updated_at', 'last_login',
            'google_id', 'telegram_id', 'is_verified', 'email_verified_at'
        ]

    def get_full_name(self, obj):
        """Retorna el nombre completo del usuario."""
        return obj.get_full_name()


class UserCreateSerializer(serializers.ModelSerializer):
    """
    Serializer para creación de usuarios.
    """

    password = serializers.CharField(write_only=True, required=False)

    class Meta:
        model = User
        fields = ['email', 'first_name', 'last_name', 'password']

    def create(self, validated_data):
        """Crea un nuevo usuario."""
        password = validated_data.pop('password', None)
        user = User.objects.create_user(**validated_data, password=password)
        return user


class MagicLinkRequestSerializer(serializers.Serializer):
    """
    Serializer para solicitar un magic link.
    """

    email = serializers.EmailField(required=True)

    def validate_email(self, value):
        """Valida y normaliza el email."""
        return value.lower().strip()


class MagicLinkVerifySerializer(serializers.Serializer):
    """
    Serializer para verificar un magic link.
    """

    token = serializers.CharField(required=True, max_length=255)


class GoogleOAuthSerializer(serializers.Serializer):
    """
    Serializer para autenticación con Google OAuth.
    """

    code = serializers.CharField(required=True)
    redirect_uri = serializers.URLField(required=False)


class TelegramAuthSerializer(serializers.Serializer):
    """
    Serializer para autenticación con Telegram.

    Valida los datos recibidos del Telegram Login Widget.

    Campos requeridos (del widget):
        - id: Telegram user ID
        - first_name: Nombre del usuario
        - auth_date: Timestamp de autenticación
        - hash: Hash de verificación

    Campos opcionales:
        - last_name: Apellido del usuario
        - username: Username de Telegram
        - photo_url: URL de la foto de perfil
    """

    id = serializers.IntegerField(required=True, help_text='Telegram user ID')
    first_name = serializers.CharField(required=True, max_length=150)
    last_name = serializers.CharField(required=False, allow_blank=True, max_length=150)
    username = serializers.CharField(required=False, allow_blank=True, max_length=255)
    photo_url = serializers.URLField(required=False, allow_blank=True)
    auth_date = serializers.IntegerField(required=True, help_text='Unix timestamp')
    hash = serializers.CharField(required=True, max_length=64, help_text='Verification hash')

    def validate_auth_date(self, value):
        """
        Valida que la fecha de autenticación no sea muy antigua.

        Telegram recomienda aceptar solo datos de menos de 24 horas.
        """
        import time
        current_timestamp = int(time.time())
        max_age = 86400  # 24 horas en segundos

        if current_timestamp - value > max_age:
            raise serializers.ValidationError(
                'Los datos de autenticación han expirado. Por favor, intenta nuevamente.'
            )

        return value

    def validate(self, attrs):
        """
        Validación adicional de los datos de Telegram.
        """
        # Verificar que el hash sea válido (se hará en el servicio)
        if not attrs.get('hash'):
            raise serializers.ValidationError({
                'hash': 'Hash de verificación requerido'
            })

        return super().validate(attrs)


class LoginResponseSerializer(serializers.Serializer):
    """
    Serializer para la respuesta de login exitoso.
    """

    access_token = serializers.CharField()
    refresh_token = serializers.CharField()
    user = UserSerializer()
    expires_in = serializers.IntegerField()
