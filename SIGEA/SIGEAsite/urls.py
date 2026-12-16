from django.contrib import admin
from django.conf import settings
from django.conf.urls.static import static
from django.http import JsonResponse
from django.urls import path, include
from Usuarios.views import me, register


def health(request):
    """Endpoint de salud para monitoreo/healthchecks (público, sin sesión)."""
    return JsonResponse({'status': 'ok'})


urlpatterns = [
    path('health', health, name='health'),
    path('health/', health),
    path('admin/', admin.site.urls),
    path('api/me/', me, name='me'),
    path('api/register/', register, name='register'),
    path('api/usuarios/', include('Usuarios.urls')),
    path('api/inventario/', include('Inventario.urls')),
    path('api/predios/', include('Predios.urls')),
    path('api/UPs/', include('UPs.urls')),
    path('api/visitas/', include('Visitas.urls')),
    path('api/documentos/', include('documentos.urls')),
    path(r'api/auth/', include('knox.urls'))
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

