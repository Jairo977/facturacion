# -*- coding: utf-8 -*-
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'facturas.settings')
django.setup()

from ventas.models import Producto

p = Producto.objects.filter(nombre__icontains='cámara').first()
if p:
    print("Nombre en BD:", repr(p.nombre))
    print("Tipo de data:", type(p.nombre))
    print("Bytes UTF-8:", p.nombre.encode('utf-8'))
    print("HTML escaped:", str(p.nombre))
else:
    print("No product found")
