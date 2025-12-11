from django.contrib import admin
from .models import Cliente, Producto, NotaVenta, NotaItem


@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = ("nombres", "apellidos", "documento", "email", "telefono")
    search_fields = ("nombres", "apellidos", "documento", "email")


@admin.register(Producto)
class ProductoAdmin(admin.ModelAdmin):
    list_display = ("nombre", "tipo", "precio", "codigo")
    list_filter = ("tipo",)
    search_fields = ("nombre", "codigo", "sku")


class NotaItemInline(admin.TabularInline):
    model = NotaItem
    extra = 0


@admin.register(NotaVenta)
class NotaVentaAdmin(admin.ModelAdmin):
    list_display = ("numero", "fecha", "cliente", "estado", "total")
    list_filter = ("estado", "fecha")
    search_fields = ("numero", "cliente__nombres", "cliente__apellidos")
    inlines = [NotaItemInline]
