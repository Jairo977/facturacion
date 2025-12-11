from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('clientes/', views.cliente_list, name='cliente_list'),
    path('clientes/nuevo/', views.cliente_nuevo, name='cliente_nuevo'),
    path('clientes/<int:pk>/editar/', views.cliente_nuevo, name='cliente_editar'),
    path('clientes/<int:pk>/eliminar/', views.cliente_delete, name='cliente_delete'),
    path('api/cliente/buscar/', views.buscar_cliente, name='buscar_cliente'),
    path('api/productos/buscar/', views.buscar_productos, name='buscar_productos'),
    path('productos/', views.producto_list, name='producto_list'),
    path('productos/nuevo/', views.producto_create, name='producto_create'),
    path('productos/<int:pk>/editar/', views.producto_create, name='producto_update'),
    path('productos/<int:pk>/eliminar/', views.producto_delete, name='producto_delete'),
    path('notas/', views.nota_list, name='nota_list'),
    path('notas/nueva/', views.nota_create, name='nota_create'),
    path('notas/<int:pk>/', views.nota_detail, name='nota_detail'),
    path('notas/<int:pk>/editar/', views.nota_create, name='nota_update'),
    path('notas/<int:pk>/eliminar/', views.nota_delete, name='nota_delete'),
    path('notas/<int:pk>/pdf/', views.nota_pdf, name='nota_pdf'),
    path('notas/<int:pk>/enviar/', views.nota_enviar_email, name='nota_enviar_email'),
]
