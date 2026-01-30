"""
URLs para el módulo de Reportes de Giras.
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    ReportTemplateViewSet,
    ReportViewSet,
    ScheduledReportViewSet,
    ReportShareViewSet,
)

app_name = 'reports'

# Router para ViewSets
router = DefaultRouter()

# Templates de reportes (como sub-recurso)
router.register(
    r'templates',
    ReportTemplateViewSet,
    basename='report-templates'
)

# Reportes (recurso principal en raíz)
router.register(
    r'',
    ReportViewSet,
    basename='reports'
)

# Reportes programados (como sub-recurso)
router.register(
    r'scheduled',
    ScheduledReportViewSet,
    basename='scheduled-reports'
)

# Reportes compartidos (como sub-recurso)
router.register(
    r'shares',
    ReportShareViewSet,
    basename='report-shares'
)

urlpatterns = [
    path('', include(router.urls)),
]
