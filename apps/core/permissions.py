"""
Permisos personalizados para el proyecto Giras.

Define permisos reutilizables para controlar acceso a recursos.
"""

from rest_framework import permissions


class IsOwner(permissions.BasePermission):
    """
    Permiso que solo permite acceso al owner del objeto.

    El objeto debe tener un campo 'owner' que apunte al usuario.

    Ejemplo de uso:
        ```python
        class TourViewSet(viewsets.ModelViewSet):
            permission_classes = [IsAuthenticated, IsOwner]
        ```
    """

    message = 'Solo el propietario puede realizar esta acción.'

    def has_object_permission(self, request, view, obj):
        """
        Verifica si el usuario es el owner del objeto.

        Args:
            request: Request object
            view: Vista actual
            obj: Objeto a verificar

        Returns:
            bool: True si el usuario es el owner
        """
        # Los métodos seguros (GET, HEAD, OPTIONS) pueden necesitar permisos diferentes
        # Verificar si el objeto tiene el atributo 'owner'
        if not hasattr(obj, 'owner'):
            return False

        return obj.owner == request.user


class IsOwnerOrReadOnly(permissions.BasePermission):
    """
    Permiso que permite lectura a todos pero escritura solo al owner.

    Útil para recursos que son visibles pero solo editables por el owner.

    Ejemplo:
        ```python
        class EventViewSet(viewsets.ModelViewSet):
            permission_classes = [IsAuthenticated, IsOwnerOrReadOnly]
        ```
    """

    message = 'Solo el propietario puede modificar este recurso.'

    def has_object_permission(self, request, view, obj):
        """
        Verifica permisos del objeto.

        Args:
            request: Request object
            view: Vista actual
            obj: Objeto a verificar

        Returns:
            bool: True si tiene permiso
        """
        # Métodos seguros siempre permitidos
        if request.method in permissions.SAFE_METHODS:
            return True

        # Métodos de escritura solo para el owner
        if not hasattr(obj, 'owner'):
            return False

        return obj.owner == request.user


class IsTourMember(permissions.BasePermission):
    """
    Permiso que verifica si el usuario es miembro del tour.

    El objeto debe tener una relación con Tour (directa o a través de FK).

    Ejemplo:
        ```python
        class EventViewSet(viewsets.ModelViewSet):
            permission_classes = [IsAuthenticated, IsTourMember]
        ```
    """

    message = 'Debes ser miembro del tour para acceder a este recurso.'

    def has_object_permission(self, request, view, obj):
        """
        Verifica si el usuario es miembro del tour asociado.

        Args:
            request: Request object
            view: Vista actual
            obj: Objeto a verificar

        Returns:
            bool: True si es miembro del tour
        """
        # Obtener el tour del objeto
        tour = None

        # Si el objeto es un Tour directamente
        if hasattr(obj, 'members'):
            tour = obj
        # Si el objeto tiene FK a Tour
        elif hasattr(obj, 'tour'):
            tour = obj.tour
        # Si el objeto tiene FK a Event (que tiene FK a Tour)
        elif hasattr(obj, 'event') and hasattr(obj.event, 'tour'):
            tour = obj.event.tour

        if tour is None:
            return False

        # Verificar si el usuario es owner o miembro del tour
        if tour.owner == request.user:
            return True

        # Verificar si está en la lista de miembros
        return tour.members.filter(user=request.user, is_active=True).exists()


class IsTourMemberOrReadOnly(permissions.BasePermission):
    """
    Permiso que permite lectura a todos pero escritura solo a miembros del tour.

    Útil para recursos que son visibles pero solo editables por miembros del tour.

    Ejemplo:
        ```python
        class EventViewSet(viewsets.ModelViewSet):
            permission_classes = [IsAuthenticated, IsTourMemberOrReadOnly]
        ```
    """

    message = 'Debes ser miembro del tour para modificar este recurso.'

    def has_object_permission(self, request, view, obj):
        """
        Verifica permisos del objeto.

        Args:
            request: Request object
            view: Vista actual
            obj: Objeto a verificar

        Returns:
            bool: True si tiene permiso
        """
        # Métodos seguros siempre permitidos
        if request.method in permissions.SAFE_METHODS:
            return True

        # Métodos de escritura solo para miembros del tour
        # Obtener el tour del objeto
        tour = None

        # Si el objeto es un Tour directamente
        if hasattr(obj, 'members'):
            tour = obj
        # Si el objeto tiene FK a Tour
        elif hasattr(obj, 'tour'):
            tour = obj.tour
        # Si el objeto tiene FK a Event (que tiene FK a Tour)
        elif hasattr(obj, 'event') and hasattr(obj.event, 'tour'):
            tour = obj.event.tour

        if tour is None:
            return False

        # Verificar si el usuario es owner o miembro del tour
        if tour.owner == request.user:
            return True

        # Verificar si está en la lista de miembros
        return tour.members.filter(user=request.user, is_active=True).exists()


class IsTourAdmin(permissions.BasePermission):
    """
    Permiso que verifica si el usuario es admin del tour.

    Solo el owner o miembros con rol admin pueden acceder.

    Ejemplo:
        ```python
        class EventViewSet(viewsets.ModelViewSet):
            permission_classes = [IsAuthenticated, IsTourAdmin]
        ```
    """

    message = 'Debes ser administrador del tour para realizar esta acción.'

    def has_object_permission(self, request, view, obj):
        """
        Verifica si el usuario es admin del tour.

        Args:
            request: Request object
            view: Vista actual
            obj: Objeto a verificar

        Returns:
            bool: True si es admin del tour
        """
        # Obtener el tour
        tour = None

        if hasattr(obj, 'members'):
            tour = obj
        elif hasattr(obj, 'tour'):
            tour = obj.tour
        elif hasattr(obj, 'event') and hasattr(obj.event, 'tour'):
            tour = obj.event.tour

        if tour is None:
            return False

        # El owner siempre es admin
        if tour.owner == request.user:
            return True

        # Verificar si es miembro con rol admin
        member = tour.members.filter(user=request.user, is_active=True).first()
        if member and hasattr(member, 'role'):
            return member.role in ['admin', 'tour_manager']

        return False


class IsAuthenticated(permissions.IsAuthenticated):
    """
    Extensión del permiso IsAuthenticated con mensaje personalizado.

    Hereda de DRF IsAuthenticated pero con mensajes en español.
    """

    message = 'Debes estar autenticado para acceder a este recurso.'


class IsAuthenticatedOrReadOnly(permissions.IsAuthenticatedOrReadOnly):
    """
    Extensión del permiso IsAuthenticatedOrReadOnly con mensaje personalizado.

    Permite acceso de lectura a todos, pero escritura solo a autenticados.
    """

    message = 'Debes estar autenticado para realizar esta acción.'


class IsSuperUser(permissions.BasePermission):
    """
    Permiso que solo permite acceso a superusuarios.

    Útil para endpoints administrativos.

    Ejemplo:
        ```python
        class AdminAnalyticsViewSet(viewsets.ReadOnlyModelViewSet):
            permission_classes = [IsSuperUser]
        ```
    """

    message = 'Solo los administradores del sistema pueden acceder a este recurso.'

    def has_permission(self, request, view):
        """
        Verifica si el usuario es superuser.

        Args:
            request: Request object
            view: Vista actual

        Returns:
            bool: True si es superuser
        """
        return request.user and request.user.is_authenticated and request.user.is_superuser


class HasAPIKey(permissions.BasePermission):
    """
    Permiso que verifica si la request incluye una API key válida.

    Útil para webhooks o integraciones externas.

    Ejemplo:
        ```python
        class WebhookView(APIView):
            permission_classes = [HasAPIKey]
        ```
    """

    message = 'API key inválida o faltante.'

    def has_permission(self, request, view):
        """
        Verifica la API key en los headers.

        Args:
            request: Request object
            view: Vista actual

        Returns:
            bool: True si la API key es válida
        """
        from django.conf import settings

        api_key = request.headers.get('X-API-Key')

        if not api_key:
            return False

        # Verificar contra las API keys configuradas
        valid_keys = getattr(settings, 'VALID_API_KEYS', [])
        return api_key in valid_keys
