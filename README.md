# Sistema de Facturación

Sistema web para gestionar notas de venta, clientes y productos.

## 🚀 Instalación

1. **Crear entorno virtual**
```bash
python -m venv venv
venv\Scripts\activate  # Windows
```

2. **Instalar dependencias**
```bash
pip install -r requirements.txt
```

3. **Configurar base de datos**
```bash
python manage.py migrate
```

4. **Crear superusuario**
```bash
python manage.py createsuperuser
```

5. **Ejecutar servidor**
```bash
python manage.py runserver
# O con Waitress para producción
waitress-serve --listen=0.0.0.0:8000 facturas.wsgi:application
```

## 📱 Uso

- **Web**: http://localhost:8000/
- **Admin**: http://localhost:8000/admin/

## 🛠️ Tecnologías

- Django 5.2.8
- Waitress (servidor WSGI)
- SQLite
