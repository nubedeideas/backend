"""
Configuración de URLs principal para Giras.
"""

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    # Django Admin
    path('admin/', admin.site.urls),

    # API Routes
    path('api/', include('api.urls')),

    # Authentication
    path('api/', include('apps.authentication.urls')),

    # Webhooks (TODO: Implement webhooks module)
    # path('webhooks/', include('webhooks.urls')),
]

# Servir archivos media en desarrollo
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)

# Django Debug Toolbar en desarrollo
if settings.DEBUG and 'debug_toolbar' in settings.INSTALLED_APPS:
    import debug_toolbar
    urlpatterns = [
        path('__debug__/', include(debug_toolbar.urls)),
    ] + urlpatterns

# Personalizar admin site
admin.site.site_header = "Giras Admin"
admin.site.site_title = "Giras Admin Portal"
admin.site.index_title = "Bienvenido al Panel de Administración de Giras"
