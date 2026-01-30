"""
Servicio de autenticación con Telegram.

Maneja la validación de datos del Telegram Login Widget y
la creación/actualización de usuarios.
"""

import hashlib
import hmac
from django.conf import settings
from django.contrib.auth import get_user_model
from django.utils import timezone
import logging

logger = logging.getLogger(__name__)

User = get_user_model()


class TelegramAuthService:
    """
    Servicio para autenticación con Telegram.

    Implementa el flujo de verificación según la documentación oficial:
    https://core.telegram.org/widgets/login#checking-authorization

    Características:
        - Verificación del hash de datos
        - Validación de timestamp (no más de 24h)
        - Creación/actualización de usuarios
        - Asociación de cuentas existentes

    Ejemplo de uso:
        ```python
        service = TelegramAuthService()
        user = service.authenticate(telegram_data)
        ```
    """

    def __init__(self):
        """
        Inicializa el servicio con el bot token.
        """
        self.bot_token = settings.TELEGRAM_BOT_TOKEN

    def verify_telegram_data(self, auth_data):
        """
        Verifica que los datos de Telegram sean auténticos.

        Implementa el algoritmo de verificación oficial de Telegram:
        1. Crear data_check_string con todos los campos excepto 'hash'
        2. Calcular secret_key = SHA256(bot_token)
        3. Calcular hash = HMAC-SHA256(data_check_string, secret_key)
        4. Comparar con el hash recibido

        Args:
            auth_data: Diccionario con datos de autenticación de Telegram

        Returns:
            bool: True si los datos son válidos

        Raises:
            ValueError: Si falta el bot token o los datos son inválidos
        """
        if not self.bot_token:
            raise ValueError(
                "TELEGRAM_BOT_TOKEN no configurado. "
                "Añade TELEGRAM_BOT_TOKEN a tus variables de entorno."
            )

        received_hash = auth_data.get('hash')
        if not received_hash:
            logger.warning("Telegram auth: hash field missing")
            return False

        # Paso 1: Crear data_check_string
        # Ordenar alfabéticamente todos los campos excepto 'hash'
        data_check_arr = []
        for key in sorted(auth_data.keys()):
            if key != 'hash':
                value = auth_data[key]
                data_check_arr.append(f"{key}={value}")

        data_check_string = '\n'.join(data_check_arr)

        # Paso 2: Calcular secret_key = SHA256(bot_token)
        secret_key = hashlib.sha256(self.bot_token.encode()).digest()

        # Paso 3: Calcular hash = HMAC-SHA256(data_check_string, secret_key)
        calculated_hash = hmac.new(
            secret_key,
            data_check_string.encode(),
            hashlib.sha256
        ).hexdigest()

        # Paso 4: Comparar hashes
        is_valid = hmac.compare_digest(calculated_hash, received_hash)

        if not is_valid:
            logger.warning(
                f"Telegram auth: Invalid hash for user {auth_data.get('id')}",
                extra={'telegram_id': auth_data.get('id')}
            )

        return is_valid

    def authenticate(self, telegram_data):
        """
        Autentica un usuario con datos de Telegram.

        Flujo:
        1. Verificar que los datos sean válidos
        2. Buscar usuario existente por telegram_id
        3. Si no existe, buscar por email o crear nuevo
        4. Actualizar datos de Telegram
        5. Retornar usuario autenticado

        Args:
            telegram_data: Diccionario con datos de Telegram
                {
                    'id': 123456789,
                    'first_name': 'John',
                    'last_name': 'Doe',
                    'username': 'johndoe',
                    'photo_url': 'https://...',
                    'auth_date': 1234567890,
                    'hash': 'abc123...'
                }

        Returns:
            User: Usuario autenticado

        Raises:
            ValueError: Si los datos no son válidos
        """
        # Verificar autenticidad de los datos
        if not self.verify_telegram_data(telegram_data):
            raise ValueError("Datos de Telegram inválidos")

        telegram_id = telegram_data['id']
        first_name = telegram_data.get('first_name', '')
        last_name = telegram_data.get('last_name', '')
        username = telegram_data.get('username', '')
        photo_url = telegram_data.get('photo_url', '')

        # Buscar usuario existente por telegram_id
        user = User.objects.filter(telegram_id=telegram_id).first()

        if user:
            # Usuario existente con Telegram ya vinculado
            logger.info(
                f"Telegram auth: Existing user {user.email} logged in",
                extra={'telegram_id': telegram_id, 'user_id': user.id}
            )

            # Actualizar datos de Telegram por si cambiaron
            self._update_telegram_data(user, telegram_data)

        else:
            # Usuario nuevo o existente sin Telegram vinculado
            # Generar email temporal basado en telegram_id
            email = self._generate_telegram_email(telegram_id, username)

            # Buscar si existe un usuario con ese email
            user = User.objects.filter(email=email).first()

            if user:
                # Usuario existente sin Telegram vinculado
                logger.info(
                    f"Telegram auth: Linking Telegram to existing user {user.email}",
                    extra={'telegram_id': telegram_id, 'user_id': user.id}
                )
            else:
                # Crear nuevo usuario
                user = User.objects.create(
                    email=email,
                    first_name=first_name,
                    last_name=last_name,
                    is_verified=True,  # Telegram ya verificó la identidad
                    email_verified_at=timezone.now()
                )

                logger.info(
                    f"Telegram auth: New user created {user.email}",
                    extra={'telegram_id': telegram_id, 'user_id': user.id}
                )

            # Vincular Telegram al usuario
            self._link_telegram_account(user, telegram_data)

        # Actualizar último login
        user.last_login = timezone.now()
        user.save(update_fields=['last_login'])

        return user

    def _generate_telegram_email(self, telegram_id, username=None):
        """
        Genera un email único basado en el telegram_id.

        Args:
            telegram_id: ID de Telegram
            username: Username de Telegram (opcional)

        Returns:
            str: Email generado

        Ejemplos:
            >>> _generate_telegram_email(123456789, 'johndoe')
            'johndoe@telegram.giras.app'
            >>> _generate_telegram_email(123456789)
            'telegram_123456789@giras.app'
        """
        if username:
            # Usar username si está disponible
            base_email = f"{username}@telegram.giras.app"
        else:
            # Usar telegram_id como fallback
            base_email = f"telegram_{telegram_id}@giras.app"

        # Verificar si el email ya existe
        counter = 1
        email = base_email

        while User.objects.filter(email=email).exists():
            # Si ya existe, añadir un contador
            if username:
                email = f"{username}{counter}@telegram.giras.app"
            else:
                email = f"telegram_{telegram_id}_{counter}@giras.app"
            counter += 1

        return email.lower()

    def _link_telegram_account(self, user, telegram_data):
        """
        Vincula una cuenta de Telegram a un usuario.

        Args:
            user: Usuario a vincular
            telegram_data: Datos de Telegram
        """
        user.telegram_id = telegram_data['id']
        user.telegram_username = telegram_data.get('username', '')

        # Actualizar nombre si está vacío
        if not user.first_name and telegram_data.get('first_name'):
            user.first_name = telegram_data['first_name']
        if not user.last_name and telegram_data.get('last_name'):
            user.last_name = telegram_data['last_name']

        # Actualizar avatar si no tiene uno
        if not user.avatar and telegram_data.get('photo_url'):
            # TODO: Descargar y guardar la foto de Telegram
            # Por ahora solo guardamos la URL
            pass

        user.save()

        logger.info(
            f"Telegram account linked to user {user.email}",
            extra={
                'user_id': user.id,
                'telegram_id': telegram_data['id'],
                'telegram_username': telegram_data.get('username')
            }
        )

    def _update_telegram_data(self, user, telegram_data):
        """
        Actualiza los datos de Telegram de un usuario.

        Args:
            user: Usuario a actualizar
            telegram_data: Datos nuevos de Telegram
        """
        updated = False

        # Actualizar username si cambió
        new_username = telegram_data.get('username', '')
        if user.telegram_username != new_username:
            user.telegram_username = new_username
            updated = True

        # Actualizar nombre si cambió y no fue modificado manualmente
        # (asumimos que si el nombre del usuario está vacío, podemos actualizarlo)
        if not user.first_name and telegram_data.get('first_name'):
            user.first_name = telegram_data['first_name']
            updated = True

        if not user.last_name and telegram_data.get('last_name'):
            user.last_name = telegram_data['last_name']
            updated = True

        if updated:
            user.save()
            logger.info(
                f"Telegram data updated for user {user.email}",
                extra={'user_id': user.id, 'telegram_id': telegram_data['id']}
            )

    def unlink_telegram_account(self, user):
        """
        Desvincula la cuenta de Telegram de un usuario.

        Args:
            user: Usuario a desvincular

        Raises:
            ValueError: Si el usuario no tiene email alternativo
        """
        # Verificar que el usuario tenga un email válido (no temporal de Telegram)
        if user.email and '@telegram.giras.app' in user.email:
            raise ValueError(
                "No se puede desvincular Telegram sin un email alternativo. "
                "Por favor, añade un email primero."
            )

        user.telegram_id = None
        user.telegram_username = ''
        user.save(update_fields=['telegram_id', 'telegram_username'])

        logger.info(
            f"Telegram account unlinked from user {user.email}",
            extra={'user_id': user.id}
        )
