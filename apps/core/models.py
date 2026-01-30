"""
Modelos base para todas las apps del proyecto Giras.

Este módulo contiene modelos abstractos que proporcionan funcionalidad
común para todos los modelos del proyecto.
"""

import uuid
from django.db import models
from django.utils import timezone


class TimeStampedModel(models.Model):
    """
    Modelo abstracto que proporciona campos de timestamp.

    Campos:
        created_at: Fecha y hora de creación
        updated_at: Fecha y hora de última actualización
    """

    created_at = models.DateTimeField(
        verbose_name='Fecha de creación',
        auto_now_add=True,
        db_index=True,
        help_text='Fecha y hora de creación del registro'
    )
    updated_at = models.DateTimeField(
        verbose_name='Fecha de actualización',
        auto_now=True,
        help_text='Fecha y hora de última actualización del registro'
    )

    class Meta:
        abstract = True
        ordering = ['-created_at']


class SoftDeleteModel(models.Model):
    """
    Modelo abstracto que proporciona funcionalidad de soft delete.

    En lugar de eliminar registros de la base de datos, los marca como eliminados.

    Campos:
        deleted_at: Fecha y hora de eliminación (null si no está eliminado)
        is_deleted: Indica si el registro está eliminado
    """

    deleted_at = models.DateTimeField(
        verbose_name='Fecha de eliminación',
        null=True,
        blank=True,
        db_index=True,
        help_text='Fecha y hora de eliminación lógica del registro'
    )
    is_deleted = models.BooleanField(
        verbose_name='Está eliminado',
        default=False,
        db_index=True,
        help_text='Indica si el registro ha sido eliminado lógicamente'
    )

    class Meta:
        abstract = True

    def delete(self, using=None, keep_parents=False, hard=False):
        """
        Soft delete del registro.

        Args:
            using: Base de datos a usar
            keep_parents: Mantener registros padre
            hard: Si es True, elimina físicamente el registro

        Returns:
            Tupla (número de objetos eliminados, diccionario con detalles)
        """
        if hard:
            # Eliminación física real
            return super().delete(using=using, keep_parents=keep_parents)

        # Soft delete
        self.is_deleted = True
        self.deleted_at = timezone.now()
        self.save(update_fields=['is_deleted', 'deleted_at'])
        return (1, {self._meta.label: 1})

    def restore(self):
        """
        Restaura un registro eliminado lógicamente.
        """
        self.is_deleted = False
        self.deleted_at = None
        self.save(update_fields=['is_deleted', 'deleted_at'])


class BaseModel(TimeStampedModel, SoftDeleteModel):
    """
    Modelo base para TODOS los modelos del proyecto Giras.

    ⚠️ IMPORTANTE: TODOS los modelos deben heredar de BaseModel.

    Campos incluidos:
        - id: BIGINT para relaciones internas
        - uuid: UUID para URLs públicas (NUNCA exponer el id)
        - created_at: Timestamp de creación
        - updated_at: Timestamp de actualización
        - deleted_at: Timestamp de eliminación (soft delete)
        - is_deleted: Indicador de eliminación lógica

    Ejemplo de uso:
        ```python
        class Tour(BaseModel):
            name = models.CharField(max_length=200)
            # ... otros campos
        ```

    URLs deben usar UUID:
        ✅ CORRECTO: /api/tours/{uuid}/
        ❌ INCORRECTO: /api/tours/1234/
    """

    id = models.BigAutoField(
        primary_key=True,
        verbose_name='ID',
        help_text='ID interno (NUNCA exponer en APIs públicas)'
    )
    uuid = models.UUIDField(
        verbose_name='UUID',
        default=uuid.uuid4,
        editable=False,
        unique=True,
        db_index=True,
        help_text='UUID único para URLs públicas'
    )

    class Meta:
        abstract = True
        ordering = ['-created_at']

    def __str__(self):
        """
        Representación en string del modelo.

        Returns:
            String con el nombre de la clase y el UUID
        """
        return f"{self.__class__.__name__} ({self.uuid})"

    def __repr__(self):
        """
        Representación técnica del modelo.

        Returns:
            String con el nombre de la clase, ID y UUID
        """
        return f"<{self.__class__.__name__} id={self.id} uuid={self.uuid}>"


class SingletonModel(models.Model):
    """
    Modelo abstracto que permite solo una instancia.

    Útil para configuraciones globales o settings de la aplicación.

    Ejemplo:
        ```python
        class AppConfiguration(SingletonModel):
            maintenance_mode = models.BooleanField(default=False)
        ```
    """

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        """
        Sobrescribe save para asegurar solo una instancia.
        """
        self.pk = 1
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        """
        Previene la eliminación del singleton.
        """
        pass

    @classmethod
    def load(cls):
        """
        Carga o crea la única instancia del modelo.

        Returns:
            Instancia del modelo singleton
        """
        obj, created = cls.objects.get_or_create(pk=1)
        return obj
