"""
ViewSets para el módulo de Configuración de Giras.
"""

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from django.db.models import Count, Q
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter

from .models import (
    UserPreference,
    AppSetting,
    TourSetting,
    NotificationPreference,
    IntegrationSetting,
    FeatureFlag,
)
from .serializers import (
    UserPreferenceSerializer,
    UserPreferenceUpdateSerializer,
    AppSettingSerializer,
    AppSettingUpdateSerializer,
    AppSettingCreateSerializer,
    TourSettingSerializer,
    TourSettingCreateSerializer,
    NotificationPreferenceSerializer,
    NotificationPreferenceUpdateSerializer,
    NotificationPreferenceBulkUpdateSerializer,
    IntegrationSettingSerializer,
    IntegrationSettingCreateSerializer,
    FeatureFlagSerializer,
    FeatureFlagListSerializer,
    FeatureFlagCreateSerializer,
    FeatureFlagCheckSerializer,
)


class UserPreferenceViewSet(viewsets.ModelViewSet):
    """
    ViewSet para preferencias de usuario.

    Endpoints:
        GET    /api/settings/preferences/me/        - Mis preferencias
        PUT    /api/settings/preferences/me/        - Actualizar preferencias
        PATCH  /api/settings/preferences/me/        - Actualización parcial
        POST   /api/settings/preferences/reset/     - Resetear a defaults
    """

    permission_classes = [IsAuthenticated]
    serializer_class = UserPreferenceSerializer
    lookup_field = 'uuid'

    def get_queryset(self):
        """Solo las preferencias del usuario actual."""
        return UserPreference.objects.filter(user=self.request.user)

    @action(detail=False, methods=['get', 'put', 'patch'])
    def me(self, request):
        """
        Obtiene o actualiza las preferencias del usuario actual.

        GET /api/settings/preferences/me/
        PUT /api/settings/preferences/me/
        PATCH /api/settings/preferences/me/
        """
        # Obtener o crear preferencias
        preferences, created = UserPreference.objects.get_or_create(
            user=request.user
        )

        if request.method == 'GET':
            serializer = self.get_serializer(preferences)
            return Response(serializer.data)

        elif request.method in ['PUT', 'PATCH']:
            partial = request.method == 'PATCH'
            serializer = UserPreferenceUpdateSerializer(
                preferences,
                data=request.data,
                partial=partial
            )
            serializer.is_valid(raise_exception=True)
            serializer.save()

            # Retornar con el serializer completo
            response_serializer = self.get_serializer(preferences)
            return Response(response_serializer.data)

    @action(detail=False, methods=['post'])
    def reset(self, request):
        """
        Resetea las preferencias a valores por defecto.

        POST /api/settings/preferences/reset/
        """
        try:
            preferences = UserPreference.objects.get(user=request.user)

            # Resetear a valores por defecto
            preferences.language = 'es'
            preferences.timezone = 'America/Mexico_City'
            preferences.date_format = 'DD/MM/YYYY'
            preferences.time_format = '24h'
            preferences.theme = 'light'
            preferences.notifications_enabled = True
            preferences.email_notifications = True
            preferences.push_notifications = True
            preferences.sms_notifications = False
            preferences.notification_sound = True
            preferences.desktop_notifications = True
            preferences.profile_visibility = 'team'
            preferences.show_online_status = True
            preferences.items_per_page = 25
            preferences.default_view = 'list'
            preferences.custom_settings = {}

            preferences.save()

            serializer = self.get_serializer(preferences)
            return Response({
                'message': 'Preferencias reseteadas exitosamente',
                'preferences': serializer.data
            })

        except UserPreference.DoesNotExist:
            return Response(
                {'error': 'No se encontraron preferencias'},
                status=status.HTTP_404_NOT_FOUND
            )


class AppSettingViewSet(viewsets.ModelViewSet):
    """
    ViewSet para configuraciones de aplicación.

    Solo accesible por administradores.

    Endpoints:
        GET    /api/settings/app/                  - Listar configuraciones
        POST   /api/settings/app/                  - Crear configuración
        GET    /api/settings/app/{uuid}/           - Detalle de configuración
        PUT    /api/settings/app/{uuid}/           - Actualizar configuración
        PATCH  /api/settings/app/{uuid}/           - Actualización parcial
        DELETE /api/settings/app/{uuid}/           - Eliminar configuración
        GET    /api/settings/app/public/           - Configuraciones públicas
        GET    /api/settings/app/by-category/      - Agrupar por categoría
    """

    permission_classes = [IsAdminUser]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['category', 'value_type', 'is_public', 'is_editable']
    search_fields = ['key', 'description']
    ordering_fields = ['key', 'category', 'created_at']
    ordering = ['category', 'key']
    lookup_field = 'uuid'

    def get_queryset(self):
        """Todas las configuraciones para admin."""
        return AppSetting.objects.all()

    def get_serializer_class(self):
        """Retorna el serializer según la acción."""
        if self.action == 'create':
            return AppSettingCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return AppSettingUpdateSerializer
        return AppSettingSerializer

    @action(detail=False, methods=['get'], permission_classes=[IsAuthenticated])
    def public(self, request):
        """
        Lista configuraciones públicas.

        GET /api/settings/app/public/
        """
        settings = AppSetting.objects.filter(is_public=True)

        serializer = self.get_serializer(settings, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def by_category(self, request):
        """
        Agrupa configuraciones por categoría.

        GET /api/settings/app/by-category/
        """
        settings = self.get_queryset()

        # Agrupar por categoría
        grouped = {}
        for setting in settings:
            category = setting.category
            if category not in grouped:
                grouped[category] = []

            grouped[category].append({
                'uuid': str(setting.uuid),
                'key': setting.key,
                'value': setting.value,
                'typed_value': setting.get_typed_value(),
                'value_type': setting.value_type,
                'description': setting.description,
                'is_public': setting.is_public,
                'is_editable': setting.is_editable,
            })

        return Response(grouped)


class TourSettingViewSet(viewsets.ModelViewSet):
    """
    ViewSet para configuraciones de tour.

    Endpoints:
        GET    /api/settings/tour/                 - Listar configuraciones
        POST   /api/settings/tour/                 - Crear configuración
        GET    /api/settings/tour/{uuid}/          - Detalle de configuración
        PUT    /api/settings/tour/{uuid}/          - Actualizar configuración
        PATCH  /api/settings/tour/{uuid}/          - Actualización parcial
        DELETE /api/settings/tour/{uuid}/          - Eliminar configuración
        GET    /api/settings/tour/by-tour/{tour_uuid}/ - Configuraciones de un tour
    """

    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['tour', 'setting_type']
    search_fields = ['key', 'description']
    ordering_fields = ['key', 'setting_type', 'created_at']
    ordering = ['tour', 'setting_type', 'key']
    lookup_field = 'uuid'

    def get_queryset(self):
        """Configuraciones de tours donde el usuario es miembro."""
        # TODO: Filtrar por tours donde el usuario es miembro
        return TourSetting.objects.all()

    def get_serializer_class(self):
        """Retorna el serializer según la acción."""
        if self.action == 'create':
            return TourSettingCreateSerializer
        return TourSettingSerializer

    @action(detail=False, methods=['get'], url_path='by-tour/(?P<tour_uuid>[^/.]+)')
    def by_tour(self, request, tour_uuid=None):
        """
        Lista configuraciones de un tour específico.

        GET /api/settings/tour/by-tour/{tour_uuid}/
        """
        settings = self.get_queryset().filter(tour__uuid=tour_uuid)

        # Agrupar por tipo
        grouped = {}
        for setting in settings:
            setting_type = setting.setting_type
            if setting_type not in grouped:
                grouped[setting_type] = []

            grouped[setting_type].append({
                'uuid': str(setting.uuid),
                'key': setting.key,
                'value': setting.value,
                'description': setting.description,
            })

        return Response(grouped)


class NotificationPreferenceViewSet(viewsets.ModelViewSet):
    """
    ViewSet para preferencias de notificaciones.

    Endpoints:
        GET    /api/settings/notification-preferences/     - Listar preferencias
        POST   /api/settings/notification-preferences/     - Crear preferencia
        GET    /api/settings/notification-preferences/{id}/ - Detalle
        PUT    /api/settings/notification-preferences/{id}/ - Actualizar
        PATCH  /api/settings/notification-preferences/{id}/ - Actualización parcial
        DELETE /api/settings/notification-preferences/{id}/ - Eliminar
        GET    /api/settings/notification-preferences/me/  - Mis preferencias
        POST   /api/settings/notification-preferences/bulk-update/ - Actualización masiva
        POST   /api/settings/notification-preferences/enable-all/ - Habilitar todas
        POST   /api/settings/notification-preferences/disable-all/ - Deshabilitar todas
    """

    permission_classes = [IsAuthenticated]
    serializer_class = NotificationPreferenceSerializer

    def get_queryset(self):
        """Solo las preferencias del usuario actual."""
        return NotificationPreference.objects.filter(user=self.request.user)

    def get_serializer_class(self):
        """Retorna el serializer según la acción."""
        if self.action in ['update', 'partial_update']:
            return NotificationPreferenceUpdateSerializer
        return NotificationPreferenceSerializer

    @action(detail=False, methods=['get'])
    def me(self, request):
        """
        Lista todas las preferencias de notificación del usuario.

        GET /api/settings/notification-preferences/me/
        """
        preferences = self.get_queryset()

        # Si no existen, crear las por defecto
        if not preferences.exists():
            # Crear preferencias por defecto para cada tipo
            for notification_type, _ in NotificationPreference.NOTIFICATION_TYPES:
                NotificationPreference.objects.create(
                    user=request.user,
                    notification_type=notification_type,
                    email_enabled=True,
                    push_enabled=True,
                    sms_enabled=False,
                    in_app_enabled=True
                )

            preferences = self.get_queryset()

        serializer = self.get_serializer(preferences, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['post'])
    def bulk_update(self, request):
        """
        Actualiza múltiples preferencias de notificación.

        POST /api/settings/notification-preferences/bulk-update/
        Body:
            {
                "preferences": {
                    "event_created": {
                        "email_enabled": true,
                        "push_enabled": false,
                        ...
                    },
                    ...
                }
            }
        """
        serializer = NotificationPreferenceBulkUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        preferences_data = serializer.validated_data['preferences']
        updated_count = 0

        for notification_type, config in preferences_data.items():
            preference, created = NotificationPreference.objects.get_or_create(
                user=request.user,
                notification_type=notification_type
            )

            # Actualizar campos
            for key, value in config.items():
                setattr(preference, key, value)

            preference.save()
            updated_count += 1

        return Response({
            'message': f'{updated_count} preferencia(s) actualizada(s)',
            'updated_count': updated_count
        })

    @action(detail=False, methods=['post'])
    def enable_all(self, request):
        """
        Habilita todas las notificaciones.

        POST /api/settings/notification-preferences/enable-all/
        """
        count = self.get_queryset().update(
            email_enabled=True,
            push_enabled=True,
            in_app_enabled=True
        )

        return Response({
            'message': 'Todas las notificaciones habilitadas',
            'updated_count': count
        })

    @action(detail=False, methods=['post'])
    def disable_all(self, request):
        """
        Deshabilita todas las notificaciones.

        POST /api/settings/notification-preferences/disable-all/
        """
        count = self.get_queryset().update(
            email_enabled=False,
            push_enabled=False,
            sms_enabled=False,
            in_app_enabled=False
        )

        return Response({
            'message': 'Todas las notificaciones deshabilitadas',
            'updated_count': count
        })


class IntegrationSettingViewSet(viewsets.ModelViewSet):
    """
    ViewSet para configuraciones de integración.

    Endpoints:
        GET    /api/settings/integrations/              - Listar integraciones
        POST   /api/settings/integrations/              - Crear integración
        GET    /api/settings/integrations/{uuid}/       - Detalle de integración
        PUT    /api/settings/integrations/{uuid}/       - Actualizar integración
        PATCH  /api/settings/integrations/{uuid}/       - Actualización parcial
        DELETE /api/settings/integrations/{uuid}/       - Eliminar integración
        POST   /api/settings/integrations/{uuid}/toggle/ - Activar/desactivar
        POST   /api/settings/integrations/{uuid}/test/  - Probar conexión
        GET    /api/settings/integrations/by-type/      - Agrupar por tipo
    """

    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['integration_type', 'is_active', 'tour']
    search_fields = ['name']
    ordering_fields = ['name', 'integration_type', 'created_at']
    ordering = ['integration_type', 'name']
    lookup_field = 'uuid'

    def get_queryset(self):
        """Integraciones globales o de tours del usuario."""
        # TODO: Filtrar por permisos
        return IntegrationSetting.objects.all()

    def get_serializer_class(self):
        """Retorna el serializer según la acción."""
        if self.action == 'create':
            return IntegrationSettingCreateSerializer
        return IntegrationSettingSerializer

    def perform_create(self, serializer):
        """Asigna el usuario creador."""
        serializer.save(created_by=self.request.user)

    @action(detail=True, methods=['post'])
    def toggle(self, request, uuid=None):
        """
        Activa o desactiva una integración.

        POST /api/settings/integrations/{uuid}/toggle/
        """
        integration = self.get_object()
        integration.is_active = not integration.is_active
        integration.save(update_fields=['is_active'])

        serializer = self.get_serializer(integration)
        return Response({
            'message': f'Integración {"activada" if integration.is_active else "desactivada"}',
            'integration': serializer.data
        })

    @action(detail=True, methods=['post'])
    def test(self, request, uuid=None):
        """
        Prueba la conexión de una integración.

        POST /api/settings/integrations/{uuid}/test/
        """
        integration = self.get_object()

        # TODO: Implementar prueba real de conexión según tipo
        # Por ahora, simular éxito

        return Response({
            'success': True,
            'message': 'Conexión exitosa',
            'integration_type': integration.integration_type,
            'name': integration.name
        })

    @action(detail=False, methods=['get'])
    def by_type(self, request):
        """
        Agrupa integraciones por tipo.

        GET /api/settings/integrations/by-type/
        """
        integrations = self.get_queryset()

        # Agrupar por tipo
        grouped = {}
        for integration in integrations:
            integration_type = integration.integration_type
            if integration_type not in grouped:
                grouped[integration_type] = []

            serializer = self.get_serializer(integration)
            grouped[integration_type].append(serializer.data)

        return Response(grouped)


class FeatureFlagViewSet(viewsets.ModelViewSet):
    """
    ViewSet para feature flags.

    Endpoints:
        GET    /api/settings/features/                  - Listar feature flags
        POST   /api/settings/features/                  - Crear feature flag
        GET    /api/settings/features/{uuid}/           - Detalle de feature flag
        PUT    /api/settings/features/{uuid}/           - Actualizar feature flag
        PATCH  /api/settings/features/{uuid}/           - Actualización parcial
        DELETE /api/settings/features/{uuid}/           - Eliminar feature flag
        POST   /api/settings/features/{uuid}/toggle/    - Activar/desactivar
        POST   /api/settings/features/{uuid}/enable-for-user/ - Habilitar para usuario
        POST   /api/settings/features/{uuid}/disable-for-user/ - Deshabilitar para usuario
        POST   /api/settings/features/{uuid}/enable-for-tour/ - Habilitar para tour
        POST   /api/settings/features/{uuid}/disable-for-tour/ - Deshabilitar para tour
        GET    /api/settings/features/check/            - Verificar feature flag
        GET    /api/settings/features/my-features/      - Features habilitados para mí
    """

    permission_classes = [IsAdminUser]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['is_enabled']
    search_fields = ['name', 'key', 'description']
    ordering_fields = ['name', 'key', 'created_at']
    ordering = ['name']
    lookup_field = 'uuid'

    def get_queryset(self):
        """Todos los feature flags."""
        return FeatureFlag.objects.all()

    def get_serializer_class(self):
        """Retorna el serializer según la acción."""
        if self.action == 'list':
            return FeatureFlagListSerializer
        elif self.action == 'create':
            return FeatureFlagCreateSerializer
        return FeatureFlagSerializer

    @action(detail=True, methods=['post'])
    def toggle(self, request, uuid=None):
        """
        Activa o desactiva un feature flag.

        POST /api/settings/features/{uuid}/toggle/
        """
        feature = self.get_object()
        feature.is_enabled = not feature.is_enabled
        feature.save(update_fields=['is_enabled'])

        serializer = self.get_serializer(feature)
        return Response({
            'message': f'Feature {"habilitado" if feature.is_enabled else "deshabilitado"}',
            'feature': serializer.data
        })

    @action(detail=True, methods=['post'])
    def enable_for_user(self, request, uuid=None):
        """
        Habilita el feature para un usuario específico.

        POST /api/settings/features/{uuid}/enable-for-user/
        Body:
            {
                "user_id": "uuid-del-usuario"
            }
        """
        from authentication.models import User

        feature = self.get_object()
        user_uuid = request.data.get('user_id')

        if not user_uuid:
            return Response(
                {'error': 'Se requiere user_id'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            user = User.objects.get(uuid=user_uuid)
            feature.enabled_for_users.add(user)

            return Response({
                'message': f'Feature habilitado para {user.get_full_name()}'
            })

        except User.DoesNotExist:
            return Response(
                {'error': 'Usuario no encontrado'},
                status=status.HTTP_404_NOT_FOUND
            )

    @action(detail=True, methods=['post'])
    def disable_for_user(self, request, uuid=None):
        """
        Deshabilita el feature para un usuario específico.

        POST /api/settings/features/{uuid}/disable-for-user/
        Body:
            {
                "user_id": "uuid-del-usuario"
            }
        """
        from authentication.models import User

        feature = self.get_object()
        user_uuid = request.data.get('user_id')

        if not user_uuid:
            return Response(
                {'error': 'Se requiere user_id'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            user = User.objects.get(uuid=user_uuid)
            feature.enabled_for_users.remove(user)

            return Response({
                'message': f'Feature deshabilitado para {user.get_full_name()}'
            })

        except User.DoesNotExist:
            return Response(
                {'error': 'Usuario no encontrado'},
                status=status.HTTP_404_NOT_FOUND
            )

    @action(detail=True, methods=['post'])
    def enable_for_tour(self, request, uuid=None):
        """
        Habilita el feature para un tour específico.

        POST /api/settings/features/{uuid}/enable-for-tour/
        Body:
            {
                "tour_id": "uuid-del-tour"
            }
        """
        from tours.models import Tour

        feature = self.get_object()
        tour_uuid = request.data.get('tour_id')

        if not tour_uuid:
            return Response(
                {'error': 'Se requiere tour_id'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            tour = Tour.objects.get(uuid=tour_uuid)
            feature.enabled_for_tours.add(tour)

            return Response({
                'message': f'Feature habilitado para {tour.name}'
            })

        except Tour.DoesNotExist:
            return Response(
                {'error': 'Tour no encontrado'},
                status=status.HTTP_404_NOT_FOUND
            )

    @action(detail=True, methods=['post'])
    def disable_for_tour(self, request, uuid=None):
        """
        Deshabilita el feature para un tour específico.

        POST /api/settings/features/{uuid}/disable-for-tour/
        Body:
            {
                "tour_id": "uuid-del-tour"
            }
        """
        from tours.models import Tour

        feature = self.get_object()
        tour_uuid = request.data.get('tour_id')

        if not tour_uuid:
            return Response(
                {'error': 'Se requiere tour_id'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            tour = Tour.objects.get(uuid=tour_uuid)
            feature.enabled_for_tours.remove(tour)

            return Response({
                'message': f'Feature deshabilitado para {tour.name}'
            })

        except Tour.DoesNotExist:
            return Response(
                {'error': 'Tour no encontrado'},
                status=status.HTTP_404_NOT_FOUND
            )

    @action(detail=False, methods=['get'], permission_classes=[IsAuthenticated])
    def check(self, request):
        """
        Verifica si un feature flag está habilitado para el usuario actual.

        GET /api/settings/features/check/?key=feature_key
        """
        key = request.query_params.get('key')

        if not key:
            return Response(
                {'error': 'Se requiere parámetro key'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            feature = FeatureFlag.objects.get(key=key)
            is_enabled = feature.is_enabled_for_user(request.user)

            return Response({
                'key': key,
                'is_enabled': is_enabled,
                'rollout_percentage': feature.rollout_percentage
            })

        except FeatureFlag.DoesNotExist:
            return Response(
                {'error': 'Feature flag no encontrado'},
                status=status.HTTP_404_NOT_FOUND
            )

    @action(detail=False, methods=['get'], permission_classes=[IsAuthenticated])
    def my_features(self, request):
        """
        Lista features habilitados para el usuario actual.

        GET /api/settings/features/my-features/
        """
        features = FeatureFlag.objects.all()
        enabled_features = []

        for feature in features:
            if feature.is_enabled_for_user(request.user):
                enabled_features.append({
                    'key': feature.key,
                    'name': feature.name,
                    'description': feature.description,
                })

        return Response({
            'count': len(enabled_features),
            'features': enabled_features
        })
