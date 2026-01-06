# -*- coding: utf-8 -*-
from pathlib import Path
import os
from decouple import config
import dj_database_url

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = config('SECRET_KEY', default='django-insecure-test-key')
DEBUG = config('DEBUG', default=True, cast=bool)
ALLOWED_HOSTS = config('ALLOWED_HOSTS', default='127.0.0.1,localhost,192.168.100.46,192.168.100.67,192.168.100.67:8000,0.0.0.0,192.168.100.50', cast=lambda v: [s.strip() for s in v.split(',')])

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'widget_tweaks',
    'rest_framework',
    'ventas',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'facturas.middleware.UTF8Middleware',
]

ROOT_URLCONF = 'facturas.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [Path(BASE_DIR, 'templates')],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'facturas.wsgi.application'

# Database
if DEBUG:
    # Use SQLite for development
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }
else:
    # Production: use PostgreSQL from DATABASE_URL
    DATABASE_URL = config('DATABASE_URL', default=None)
    if not DATABASE_URL:
        raise ImproperlyConfigured(
            'DATABASE_URL is required and must point to a Postgres database.\n'
            'Set it in your .env file, e.g.:\n'
            "DATABASE_URL='postgres://USER:PASS@HOST:5432/DBNAME'"
        )

    # Parse the DATABASE_URL and ensure it's not sqlite
    db_config = dj_database_url.parse(DATABASE_URL)
    eng = (db_config.get('ENGINE') or '').lower()
    if 'sqlite' in eng or DATABASE_URL.startswith('sqlite:'):
        raise ImproperlyConfigured('DATABASE_URL must point to a Postgres database, not sqlite')

    DATABASES = {
        'default': db_config
    }

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

LANGUAGE_CODE = 'es'
TIME_ZONE = 'America/Guayaquil'
USE_I18N = True
USE_TZ = True

STATIC_URL = 'static/'
STATICFILES_DIRS = [Path(BASE_DIR, 'static')]
STATIC_ROOT = Path(BASE_DIR, 'staticfiles')

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# REST Framework Configuration
REST_FRAMEWORK = {
    'DEFAULT_RENDERER_CLASSES': (
        'rest_framework.renderers.JSONRenderer',
    ),
    'DEFAULT_PARSER_CLASSES': (
        'rest_framework.parsers.JSONParser',
    ),
}

import os

# ... existing code ...

# Configuración de email (Brevo)
# EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
# EMAIL_HOST = 'smtp-relay.brevo.com'
# EMAIL_PORT = 587
# EMAIL_USE_TLS = True
# EMAIL_HOST_USER = os.getenv('EMAIL_HOST_USER', '9d2ac2001@smtp-brevo.com')
# EMAIL_HOST_PASSWORD = os.getenv('EMAIL_HOST_PASSWORD', 'bskrxuVtR8c81Od')
# DEFAULT_FROM_EMAIL = os.getenv('DEFAULT_FROM_EMAIL', 'Chokma Tech <jwruiz@espe.edu.ec>')

# Datos de empresa
COMPANY = {
    'NAME': 'Chokma Tech',
    'ADDRESS': 'Bolivia y 9 de octubre Riobamba-Ecuador',
    'PHONE': '0961286799',
    'EMAIL': 'ruizsaenzj@yahoo.com',
    'SERIE': '001',
    'SUCURSAL': '001',
}
