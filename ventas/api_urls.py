from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .api_views import (
    ClienteViewSet, ProductoViewSet, 
    NotaVentaViewSet, NotaItemViewSet
)

# Crear router para registrar los ViewSets
router = DefaultRouter()
router.register(r'clientes', ClienteViewSet, basename='api-cliente')
router.register(r'productos', ProductoViewSet, basename='api-producto')
router.register(r'notas', NotaVentaViewSet, basename='api-nota')
router.register(r'items', NotaItemViewSet, basename='api-item')

# URLs de la API v1
urlpatterns = [
    path('v1/', include(router.urls)),
]
