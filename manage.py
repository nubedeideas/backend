#!/usr/bin/env python
"""
Script de administración de Django para Giras.

Para más información sobre este archivo, ver:
https://docs.djangoproject.com/en/4.2/ref/django-admin/
"""

import os
import sys


def main():
    """
    Ejecuta tareas administrativas.
    """
    # Usar development settings por defecto
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.development')

    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "No se pudo importar Django. ¿Está instalado y "
            "disponible en tu variable de entorno PYTHONPATH? "
            "¿Olvidaste activar un entorno virtual?"
        ) from exc

    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    main()
