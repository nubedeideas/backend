"""
Tests para autenticación con Telegram.

Cubre:
- Validación del serializer
- Verificación de datos de Telegram
- Flujo de autenticación completo
- Creación y vinculación de usuarios
- Manejo de errores
"""

import hashlib
import hmac
import time
from unittest.mock import patch, MagicMock
from django.test import TestCase, override_settings
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APITestCase
from rest_framework import status

from apps.authentication.serializers import TelegramAuthSerializer
from apps.authentication.services import TelegramAuthService

User = get_user_model()


class TelegramAuthSerializerTest(TestCase):
    """
    Tests para TelegramAuthSerializer.

    Verifica la validación de datos del Telegram Login Widget.
    """

    def setUp(self):
        """Configuración inicial de tests."""
        self.valid_data = {
            'id': 123456789,
            'first_name': 'John',
            'last_name': 'Doe',
            'username': 'johndoe',
            'photo_url': 'https://t.me/i/userpic/320/johndoe.jpg',
            'auth_date': int(time.time()),
            'hash': 'abc123def456'
        }

    def test_valid_data(self):
        """Debe validar datos correctos de Telegram."""
        serializer = TelegramAuthSerializer(data=self.valid_data)
        self.assertTrue(serializer.is_valid())
        self.assertEqual(serializer.validated_data['id'], 123456789)
        self.assertEqual(serializer.validated_data['first_name'], 'John')

    def test_missing_required_fields(self):
        """Debe rechazar datos sin campos requeridos."""
        required_fields = ['id', 'first_name', 'auth_date', 'hash']

        for field in required_fields:
            data = self.valid_data.copy()
            del data[field]

            serializer = TelegramAuthSerializer(data=data)
            self.assertFalse(serializer.is_valid())
            self.assertIn(field, serializer.errors)

    def test_optional_fields(self):
        """Debe aceptar datos sin campos opcionales."""
        data = {
            'id': 123456789,
            'first_name': 'John',
            'auth_date': int(time.time()),
            'hash': 'abc123def456'
        }

        serializer = TelegramAuthSerializer(data=data)
        self.assertTrue(serializer.is_valid())
        self.assertEqual(serializer.validated_data.get('last_name', ''), '')
        self.assertEqual(serializer.validated_data.get('username', ''), '')

    def test_expired_auth_date(self):
        """Debe rechazar datos con auth_date expirado (>24h)."""
        data = self.valid_data.copy()
        # Auth date de hace 25 horas
        data['auth_date'] = int(time.time()) - (25 * 3600)

        serializer = TelegramAuthSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn('auth_date', serializer.errors)

    def test_future_auth_date(self):
        """Debe aceptar auth_date actual o reciente."""
        data = self.valid_data.copy()
        # Auth date de hace 1 hora
        data['auth_date'] = int(time.time()) - 3600

        serializer = TelegramAuthSerializer(data=data)
        self.assertTrue(serializer.is_valid())

    def test_invalid_data_types(self):
        """Debe rechazar tipos de datos incorrectos."""
        # ID como string
        data = self.valid_data.copy()
        data['id'] = 'not_a_number'
        serializer = TelegramAuthSerializer(data=data)
        self.assertFalse(serializer.is_valid())

        # auth_date como string
        data = self.valid_data.copy()
        data['auth_date'] = 'not_a_timestamp'
        serializer = TelegramAuthSerializer(data=data)
        self.assertFalse(serializer.is_valid())

    def test_invalid_photo_url(self):
        """Debe rechazar URLs de foto inválidas."""
        data = self.valid_data.copy()
        data['photo_url'] = 'not_a_valid_url'

        serializer = TelegramAuthSerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn('photo_url', serializer.errors)


@override_settings(TELEGRAM_BOT_TOKEN='123456789:ABCdefGHIjklMNOpqrsTUVwxyz')
class TelegramAuthServiceTest(TestCase):
    """
    Tests para TelegramAuthService.

    Verifica la lógica de verificación y autenticación con Telegram.
    """

    def setUp(self):
        """Configuración inicial de tests."""
        self.service = TelegramAuthService()
        self.telegram_data = {
            'id': 123456789,
            'first_name': 'John',
            'last_name': 'Doe',
            'username': 'johndoe',
            'photo_url': 'https://t.me/i/userpic/320/johndoe.jpg',
            'auth_date': int(time.time()),
        }

        # Calcular hash válido
        self.telegram_data['hash'] = self._generate_valid_hash(self.telegram_data)

    def _generate_valid_hash(self, data):
        """
        Genera un hash válido para los datos de Telegram.

        Implementa el mismo algoritmo que Telegram usa.
        """
        # Crear data_check_string
        data_check_arr = []
        for key in sorted(data.keys()):
            if key != 'hash':
                data_check_arr.append(f"{key}={data[key]}")

        data_check_string = '\n'.join(data_check_arr)

        # Calcular secret_key
        bot_token = '123456789:ABCdefGHIjklMNOpqrsTUVwxyz'
        secret_key = hashlib.sha256(bot_token.encode()).digest()

        # Calcular hash
        calculated_hash = hmac.new(
            secret_key,
            data_check_string.encode(),
            hashlib.sha256
        ).hexdigest()

        return calculated_hash

    def test_verify_telegram_data_valid(self):
        """Debe verificar correctamente datos válidos de Telegram."""
        is_valid = self.service.verify_telegram_data(self.telegram_data)
        self.assertTrue(is_valid)

    def test_verify_telegram_data_invalid_hash(self):
        """Debe rechazar datos con hash inválido."""
        data = self.telegram_data.copy()
        data['hash'] = 'invalid_hash_123'

        is_valid = self.service.verify_telegram_data(data)
        self.assertFalse(is_valid)

    def test_verify_telegram_data_missing_hash(self):
        """Debe rechazar datos sin hash."""
        data = self.telegram_data.copy()
        del data['hash']

        is_valid = self.service.verify_telegram_data(data)
        self.assertFalse(is_valid)

    def test_verify_telegram_data_tampered_data(self):
        """Debe rechazar datos modificados (mantiene hash original)."""
        data = self.telegram_data.copy()
        # Cambiar el ID pero mantener el hash original
        data['id'] = 987654321

        is_valid = self.service.verify_telegram_data(data)
        self.assertFalse(is_valid)

    @override_settings(TELEGRAM_BOT_TOKEN=None)
    def test_verify_telegram_data_no_bot_token(self):
        """Debe lanzar error si no hay bot token configurado."""
        service = TelegramAuthService()

        with self.assertRaises(ValueError) as context:
            service.verify_telegram_data(self.telegram_data)

        self.assertIn('TELEGRAM_BOT_TOKEN no configurado', str(context.exception))

    def test_authenticate_new_user(self):
        """Debe crear un nuevo usuario al autenticar por primera vez."""
        user = self.service.authenticate(self.telegram_data)

        self.assertIsNotNone(user)
        self.assertEqual(user.telegram_id, 123456789)
        self.assertEqual(user.telegram_username, 'johndoe')
        self.assertEqual(user.first_name, 'John')
        self.assertEqual(user.last_name, 'Doe')
        self.assertTrue(user.is_verified)
        self.assertIsNotNone(user.email_verified_at)

        # Verificar que el email fue generado correctamente
        self.assertIn('johndoe@telegram.giras.app', user.email.lower())

    def test_authenticate_existing_user_with_telegram(self):
        """Debe autenticar usuario existente con Telegram vinculado."""
        # Crear usuario con Telegram
        user = User.objects.create(
            email='johndoe@telegram.giras.app',
            telegram_id=123456789,
            telegram_username='johndoe',
            first_name='John',
            last_name='Doe',
            is_verified=True
        )

        # Autenticar con mismos datos
        authenticated_user = self.service.authenticate(self.telegram_data)

        self.assertEqual(authenticated_user.id, user.id)
        self.assertEqual(authenticated_user.telegram_id, 123456789)

    def test_authenticate_existing_user_without_telegram(self):
        """Debe vincular Telegram a usuario existente sin Telegram."""
        # Crear usuario sin Telegram
        user = User.objects.create(
            email='johndoe@telegram.giras.app',
            first_name='John',
            is_verified=True
        )

        # Autenticar con Telegram
        authenticated_user = self.service.authenticate(self.telegram_data)

        self.assertEqual(authenticated_user.id, user.id)
        self.assertEqual(authenticated_user.telegram_id, 123456789)
        self.assertEqual(authenticated_user.telegram_username, 'johndoe')

    def test_authenticate_updates_telegram_data(self):
        """Debe actualizar datos de Telegram si cambiaron."""
        # Crear usuario con Telegram
        user = User.objects.create(
            email='johndoe@telegram.giras.app',
            telegram_id=123456789,
            telegram_username='old_username',
            first_name='John',
            is_verified=True
        )

        # Autenticar con username actualizado
        authenticated_user = self.service.authenticate(self.telegram_data)

        self.assertEqual(authenticated_user.telegram_username, 'johndoe')

    def test_authenticate_invalid_data(self):
        """Debe lanzar error con datos inválidos."""
        data = self.telegram_data.copy()
        data['hash'] = 'invalid_hash'

        with self.assertRaises(ValueError) as context:
            self.service.authenticate(data)

        self.assertIn('inválidos', str(context.exception))

    def test_generate_telegram_email_with_username(self):
        """Debe generar email basado en username."""
        email = self.service._generate_telegram_email(123456789, 'johndoe')
        self.assertEqual(email, 'johndoe@telegram.giras.app')

    def test_generate_telegram_email_without_username(self):
        """Debe generar email basado en telegram_id si no hay username."""
        email = self.service._generate_telegram_email(123456789)
        self.assertEqual(email, 'telegram_123456789@giras.app')

    def test_generate_telegram_email_duplicate(self):
        """Debe generar email único si ya existe."""
        # Crear usuario con el email que se generaría
        User.objects.create(
            email='johndoe@telegram.giras.app',
            is_verified=True
        )

        # Intentar generar email con mismo username
        email = self.service._generate_telegram_email(123456789, 'johndoe')

        # Debe añadir un contador
        self.assertEqual(email, 'johndoe1@telegram.giras.app')

    def test_generate_telegram_email_multiple_duplicates(self):
        """Debe manejar múltiples duplicados."""
        # Crear varios usuarios
        User.objects.create(email='johndoe@telegram.giras.app', is_verified=True)
        User.objects.create(email='johndoe1@telegram.giras.app', is_verified=True)
        User.objects.create(email='johndoe2@telegram.giras.app', is_verified=True)

        email = self.service._generate_telegram_email(123456789, 'johndoe')
        self.assertEqual(email, 'johndoe3@telegram.giras.app')

    def test_unlink_telegram_account(self):
        """Debe desvincular cuenta de Telegram correctamente."""
        # Crear usuario con email real (no temporal de Telegram)
        user = User.objects.create(
            email='john@example.com',
            telegram_id=123456789,
            telegram_username='johndoe',
            is_verified=True
        )

        # Desvincular Telegram
        self.service.unlink_telegram_account(user)

        user.refresh_from_db()
        self.assertIsNone(user.telegram_id)
        self.assertEqual(user.telegram_username, '')

    def test_unlink_telegram_account_no_alternative_email(self):
        """Debe rechazar desvincular si solo tiene email de Telegram."""
        # Crear usuario con email temporal de Telegram
        user = User.objects.create(
            email='johndoe@telegram.giras.app',
            telegram_id=123456789,
            telegram_username='johndoe',
            is_verified=True
        )

        # Intentar desvincular debe fallar
        with self.assertRaises(ValueError) as context:
            self.service.unlink_telegram_account(user)

        self.assertIn('email alternativo', str(context.exception))


@override_settings(TELEGRAM_BOT_TOKEN='123456789:ABCdefGHIjklMNOpqrsTUVwxyz')
class TelegramAuthViewTest(APITestCase):
    """
    Tests para el endpoint de autenticación con Telegram.

    Verifica el endpoint POST /api/auth/telegram/
    """

    def setUp(self):
        """Configuración inicial de tests."""
        self.url = '/api/auth/telegram/'

        self.telegram_data = {
            'id': 123456789,
            'first_name': 'John',
            'last_name': 'Doe',
            'username': 'johndoe',
            'photo_url': 'https://t.me/i/userpic/320/johndoe.jpg',
            'auth_date': int(time.time()),
        }

        # Calcular hash válido
        self.telegram_data['hash'] = self._generate_valid_hash(self.telegram_data)

    def _generate_valid_hash(self, data):
        """Genera un hash válido para los datos de Telegram."""
        data_check_arr = []
        for key in sorted(data.keys()):
            if key != 'hash':
                data_check_arr.append(f"{key}={data[key]}")

        data_check_string = '\n'.join(data_check_arr)
        bot_token = '123456789:ABCdefGHIjklMNOpqrsTUVwxyz'
        secret_key = hashlib.sha256(bot_token.encode()).digest()

        return hmac.new(
            secret_key,
            data_check_string.encode(),
            hashlib.sha256
        ).hexdigest()

    def test_telegram_auth_success_new_user(self):
        """Debe autenticar y crear nuevo usuario correctamente."""
        response = self.client.post(self.url, self.telegram_data, format='json')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access_token', response.data)
        self.assertIn('refresh_token', response.data)
        self.assertIn('user', response.data)
        self.assertIn('expires_in', response.data)

        # Verificar que el usuario fue creado
        user = User.objects.get(telegram_id=123456789)
        self.assertEqual(user.telegram_username, 'johndoe')
        self.assertEqual(user.first_name, 'John')
        self.assertTrue(user.is_verified)

    def test_telegram_auth_success_existing_user(self):
        """Debe autenticar usuario existente correctamente."""
        # Crear usuario
        user = User.objects.create(
            email='johndoe@telegram.giras.app',
            telegram_id=123456789,
            telegram_username='johndoe',
            is_verified=True
        )

        response = self.client.post(self.url, self.telegram_data, format='json')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['user']['uuid'], str(user.uuid))

    def test_telegram_auth_invalid_hash(self):
        """Debe rechazar autenticación con hash inválido."""
        data = self.telegram_data.copy()
        data['hash'] = 'invalid_hash_123'

        response = self.client.post(self.url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('error', response.data)

    def test_telegram_auth_expired_data(self):
        """Debe rechazar datos expirados (>24h)."""
        data = self.telegram_data.copy()
        data['auth_date'] = int(time.time()) - (25 * 3600)
        data['hash'] = self._generate_valid_hash(data)

        response = self.client.post(self.url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('auth_date', response.data)

    def test_telegram_auth_missing_required_fields(self):
        """Debe rechazar solicitud sin campos requeridos."""
        data = {'id': 123456789}  # Faltan otros campos

        response = self.client.post(self.url, data, format='json')

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    @override_settings(TELEGRAM_BOT_TOKEN=None)
    def test_telegram_auth_no_bot_token(self):
        """Debe retornar error 500 si no hay bot token configurado."""
        response = self.client.post(self.url, self.telegram_data, format='json')

        self.assertEqual(response.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)
        self.assertIn('error', response.data)

    def test_telegram_auth_response_format(self):
        """Debe retornar el formato correcto de respuesta."""
        response = self.client.post(self.url, self.telegram_data, format='json')

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Verificar estructura de la respuesta
        self.assertIn('access_token', response.data)
        self.assertIn('refresh_token', response.data)
        self.assertIn('user', response.data)
        self.assertIn('expires_in', response.data)

        # Verificar que access_token es un string válido
        self.assertIsInstance(response.data['access_token'], str)
        self.assertGreater(len(response.data['access_token']), 0)

        # Verificar estructura del usuario
        user_data = response.data['user']
        self.assertIn('uuid', user_data)
        self.assertIn('email', user_data)
        self.assertIn('first_name', user_data)
        self.assertIn('telegram_id', user_data)
        self.assertEqual(user_data['telegram_id'], 123456789)

    def test_telegram_auth_updates_last_login(self):
        """Debe actualizar last_login al autenticar."""
        # Primera autenticación
        self.client.post(self.url, self.telegram_data, format='json')

        user = User.objects.get(telegram_id=123456789)
        first_login = user.last_login
        self.assertIsNotNone(first_login)

        # Esperar un momento
        import time
        time.sleep(0.1)

        # Segunda autenticación
        self.client.post(self.url, self.telegram_data, format='json')

        user.refresh_from_db()
        second_login = user.last_login

        # last_login debe haberse actualizado
        self.assertGreater(second_login, first_login)


class TelegramAuthIntegrationTest(APITestCase):
    """
    Tests de integración para el flujo completo de autenticación con Telegram.

    Prueba el flujo end-to-end desde el widget de Telegram hasta el usuario autenticado.
    """

    @override_settings(TELEGRAM_BOT_TOKEN='123456789:ABCdefGHIjklMNOpqrsTUVwxyz')
    def test_complete_auth_flow_new_user(self):
        """Debe completar el flujo completo para un nuevo usuario."""
        # Simular datos del Telegram Login Widget
        telegram_data = {
            'id': 987654321,
            'first_name': 'Jane',
            'last_name': 'Smith',
            'username': 'janesmith',
            'auth_date': int(time.time()),
        }

        # Generar hash válido
        data_check_arr = []
        for key in sorted(telegram_data.keys()):
            data_check_arr.append(f"{key}={telegram_data[key]}")

        data_check_string = '\n'.join(data_check_arr)
        bot_token = '123456789:ABCdefGHIjklMNOpqrsTUVwxyz'
        secret_key = hashlib.sha256(bot_token.encode()).digest()
        telegram_data['hash'] = hmac.new(
            secret_key,
            data_check_string.encode(),
            hashlib.sha256
        ).hexdigest()

        # 1. Autenticar con Telegram
        response = self.client.post('/api/auth/telegram/', telegram_data, format='json')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        access_token = response.data['access_token']

        # 2. Usar el access token para acceder a /api/auth/me/
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {access_token}')
        me_response = self.client.get('/api/auth/me/')

        self.assertEqual(me_response.status_code, status.HTTP_200_OK)
        self.assertEqual(me_response.data['telegram_id'], 987654321)
        self.assertEqual(me_response.data['telegram_username'], 'janesmith')
        self.assertEqual(me_response.data['first_name'], 'Jane')

    @override_settings(TELEGRAM_BOT_TOKEN='123456789:ABCdefGHIjklMNOpqrsTUVwxyz')
    def test_complete_auth_flow_existing_user(self):
        """Debe completar el flujo completo para usuario existente."""
        # Crear usuario existente
        existing_user = User.objects.create(
            email='existing@telegram.giras.app',
            telegram_id=555555555,
            telegram_username='existinguser',
            first_name='Existing',
            is_verified=True
        )

        # Simular autenticación
        telegram_data = {
            'id': 555555555,
            'first_name': 'Existing',
            'username': 'existinguser',
            'auth_date': int(time.time()),
        }

        # Generar hash
        data_check_arr = []
        for key in sorted(telegram_data.keys()):
            data_check_arr.append(f"{key}={telegram_data[key]}")

        data_check_string = '\n'.join(data_check_arr)
        bot_token = '123456789:ABCdefGHIjklMNOpqrsTUVwxyz'
        secret_key = hashlib.sha256(bot_token.encode()).digest()
        telegram_data['hash'] = hmac.new(
            secret_key,
            data_check_string.encode(),
            hashlib.sha256
        ).hexdigest()

        # Autenticar
        response = self.client.post('/api/auth/telegram/', telegram_data, format='json')

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['user']['uuid'], str(existing_user.uuid))
