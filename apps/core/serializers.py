"""
Serializers base para todas las apps del proyecto Giras.

Proporciona serializers base con funcionalidad común.
"""

from rest_framework import serializers
from django.utils import timezone


class BaseModelSerializer(serializers.ModelSerializer):
    """
    Serializer base para todos los modelos que heredan de BaseModel.

    Características:
        - Excluye automáticamente 'id' y 'deleted_at' (campos internos)
        - Usa 'uuid' como lookup_field
        - Incluye created_at y updated_at como read_only
        - Valida que no se permita crear objetos eliminados

    Ejemplo de uso:
        ```python
        class TourSerializer(BaseModelSerializer):
            class Meta:
                model = Tour
                fields = '__all__'
        ```
    """

    # UUID como identificador público
    uuid = serializers.UUIDField(read_only=True)

    # Timestamps como read-only
    created_at = serializers.DateTimeField(read_only=True)
    updated_at = serializers.DateTimeField(read_only=True)

    class Meta:
        # Estos campos NUNCA deben exponerse en APIs públicas
        exclude = ['id', 'deleted_at', 'is_deleted']
        read_only_fields = ['uuid', 'created_at', 'updated_at']

    def validate(self, attrs):
        """
        Validación global del serializer.

        Args:
            attrs: Atributos a validar

        Returns:
            Atributos validados

        Raises:
            serializers.ValidationError: Si la validación falla
        """
        # No permitir crear objetos marcados como eliminados
        if 'is_deleted' in attrs and attrs['is_deleted']:
            raise serializers.ValidationError(
                "No se puede crear un objeto marcado como eliminado"
            )

        return super().validate(attrs)

    def to_representation(self, instance):
        """
        Personaliza la representación del objeto.

        Filtra objetos eliminados (soft delete).

        Args:
            instance: Instancia del modelo

        Returns:
            Diccionario con la representación del objeto o None si está eliminado
        """
        # Si el objeto está eliminado, no mostrarlo en la API
        if hasattr(instance, 'is_deleted') and instance.is_deleted:
            return None

        return super().to_representation(instance)


class TimestampedSerializer(serializers.Serializer):
    """
    Serializer abstracto para objetos con timestamps.

    Útil para serializers que no son ModelSerializer pero necesitan timestamps.
    """

    created_at = serializers.DateTimeField(read_only=True)
    updated_at = serializers.DateTimeField(read_only=True)


class DynamicFieldsModelSerializer(BaseModelSerializer):
    """
    Serializer que permite especificar qué campos incluir dinámicamente.

    Útil para optimizar respuestas de API incluyendo solo campos necesarios.

    Ejemplo de uso:
        ```python
        # En la vista
        serializer = TourSerializer(
            tours,
            many=True,
            fields=('uuid', 'name', 'start_date')  # Solo estos campos
        )

        # O excluir campos
        serializer = TourSerializer(
            tour,
            exclude=('description', 'notes')  # Todos excepto estos
        )
        ```
    """

    def __init__(self, *args, **kwargs):
        """
        Inicializa el serializer con campos dinámicos.

        Args:
            fields: Lista de campos a incluir
            exclude: Lista de campos a excluir
        """
        # Obtener campos a incluir/excluir del contexto
        fields = kwargs.pop('fields', None)
        exclude = kwargs.pop('exclude', None)

        super().__init__(*args, **kwargs)

        if fields is not None:
            # Incluir solo los campos especificados
            allowed = set(fields)
            existing = set(self.fields)
            for field_name in existing - allowed:
                self.fields.pop(field_name)

        if exclude is not None:
            # Excluir los campos especificados
            for field_name in exclude:
                self.fields.pop(field_name, None)


class WriteOnceSerializer(BaseModelSerializer):
    """
    Serializer para campos que solo se pueden escribir una vez (inmutables).

    Útil para campos como 'owner' que no deben cambiar después de la creación.

    Ejemplo de uso:
        ```python
        class TourSerializer(WriteOnceSerializer):
            write_once_fields = ['owner', 'tour_type']

            class Meta:
                model = Tour
                fields = '__all__'
        ```
    """

    write_once_fields = []  # Campos que no se pueden modificar después de crear

    def validate(self, attrs):
        """
        Valida que los campos write_once no se modifiquen en updates.

        Args:
            attrs: Atributos a validar

        Returns:
            Atributos validados

        Raises:
            serializers.ValidationError: Si intenta modificar un campo write_once
        """
        if self.instance is not None:  # Es un update
            for field in self.write_once_fields:
                if field in attrs:
                    original_value = getattr(self.instance, field)
                    new_value = attrs[field]

                    if original_value != new_value:
                        raise serializers.ValidationError({
                            field: f"El campo '{field}' no puede ser modificado después de la creación."
                        })

        return super().validate(attrs)


class BulkActionSerializer(serializers.Serializer):
    """
    Serializer para acciones masivas (bulk operations).

    Ejemplo de uso:
        ```python
        # En el endpoint
        POST /api/tours/bulk_delete/
        {
            "uuids": ["uuid1", "uuid2", "uuid3"],
            "action": "delete"
        }
        ```
    """

    uuids = serializers.ListField(
        child=serializers.UUIDField(),
        required=True,
        help_text="Lista de UUIDs a procesar"
    )
    action = serializers.ChoiceField(
        choices=['delete', 'restore', 'archive'],
        required=True,
        help_text="Acción a realizar"
    )
