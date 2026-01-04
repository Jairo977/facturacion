# Facturas - Sistema de Gestión de Ventas

Un sistema web moderno para la gestión de facturas y ventas construido con Django, Bootstrap y Lucide icons.

## 🚀 Características

- ✅ Gestión completa de clientes y productos
- ✅ Creación y gestión de notas de venta
- ✅ Generación automática de PDFs
- ✅ API REST para integración
- ✅ Interfaz moderna con Lucide icons
- ✅ Responsive design con Bootstrap
- ✅ Sistema de correos electrónicos

## 📋 Requisitos del Sistema

- Python 3.8+
- PostgreSQL (producción) / SQLite (desarrollo)
- Node.js y npm (para Vite bundling)

## 🛠️ Instalación y Configuración

### 1. Clonación del Repositorio

```bash
git clone <repository-url>
cd facturas
```

### 2. Configuración del Entorno

```bash
# Instalar dependencias de Python
pip install -r requirements.txt

# Instalar dependencias de Node.js
npm install

# Construir assets con Vite
npm run build
```

### 3. Configuración de la Base de Datos

#### Desarrollo (SQLite)
```bash
python manage.py migrate
```

#### Producción (PostgreSQL)
```bash
# Crear base de datos PostgreSQL
createdb facturas
# O configurar vía variables de entorno
```

### 4. Configuración de Variables de Entorno

```bash
# Copiar archivo de ejemplo
cp .env.example .env

# Editar .env con tus configuraciones
nano .env
```

### 5. Ejecutar Migraciones y Crear Usuario Admin

```bash
python manage.py migrate
python manage.py createsuperuser
```

### 6. Ejecutar el Servidor

#### Desarrollo
```bash
python manage.py runserver
```

#### Producción
```bash
# Usar el script de despliegue
chmod +x deploy.sh
./deploy.sh
```

## 🔧 Configuración de Producción

### Variables de Entorno Requeridas (.env)

```env
# Django
SECRET_KEY=tu-clave-secreta-muy-segura
DEBUG=False
ALLOWED_HOSTS=tudominio.com,www.tudominio.com

# Base de Datos
DATABASE_URL=postgresql://usuario:password@localhost:5432/facturas

# Correo Electrónico
EMAIL_HOST=smtp-relay.brevo.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=tu-usuario-brevo
EMAIL_HOST_PASSWORD=tu-password-brevo
DEFAULT_FROM_EMAIL=Tu Empresa <noreply@tudominio.com>
```

### Despliegue con Docker (Opcional)

```dockerfile
# Dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
RUN python manage.py collectstatic --noinput

EXPOSE 8000
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "facturas.wsgi:application"]
```

## 📱 Uso de la Aplicación

1. **Acceder al Admin**: `http://localhost:8000/admin/`
2. **API Endpoints**: `http://localhost:8000/api/`
3. **Interfaz de Ventas**: `http://localhost:8000/ventas/`

### Endpoints de API

- `GET /api/clientes/` - Lista de clientes
- `POST /api/clientes/` - Crear cliente
- `GET /api/productos/` - Lista de productos
- `POST /api/productos/` - Crear producto
- `GET /api/notas/` - Lista de notas de venta
- `POST /api/notas/` - Crear nota de venta

## 🎨 Desarrollo Frontend

### Construir Assets

```bash
# Desarrollo con hot reload
npm run dev

# Construcción para producción
npm run build
```

### Estructura de Assets

```
static/
├── js/           # JavaScript personalizado
├── css/          # CSS personalizado
├── img/          # Imágenes
└── dist/         # Assets compilados por Vite
```

## 🔒 Seguridad

- ✅ Configuración de producción con HTTPS
- ✅ Variables de entorno para datos sensibles
- ✅ Validación CSRF habilitada
- ✅ Headers de seguridad configurados

## 📊 Base de Datos

### Modelos Principales

- **Cliente**: Información de clientes
- **Producto**: Catálogo de productos
- **Nota**: Notas de venta con items
- **ItemNota**: Items individuales de cada nota

## 🐛 Solución de Problemas

### Errores Comunes

1. **Error de Static Files**: Ejecutar `python manage.py collectstatic`
2. **Error de Base de Datos**: Verificar configuración en `.env`
3. **Error de Email**: Verificar credenciales de Brevo

### Logs

```bash
# Ver logs de Django
python manage.py shell -c "import logging; logging.basicConfig()"

# Ver logs del sistema
sudo journalctl -u facturas
```

## 🤝 Contribución

1. Fork el proyecto
2. Crear rama de feature (`git checkout -b feature/AmazingFeature`)
3. Commit cambios (`git commit -m 'Add some AmazingFeature'`)
4. Push a la rama (`git push origin feature/AmazingFeature`)
5. Abrir Pull Request

## 📄 Licencia

Este proyecto está bajo la Licencia MIT - ver el archivo [LICENSE](LICENSE) para más detalles.

## 📞 Soporte

Para soporte técnico, contactar a: ruizsaenzj@yahoo.com