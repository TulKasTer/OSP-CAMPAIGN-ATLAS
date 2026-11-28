"""Django settings for the OSP Campaign Atlas web application.

Centralizes environment-driven configuration, repository-relative paths,
application limits, database defaults, internationalization, and security headers.
"""

from __future__ import annotations

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = BASE_DIR.parent.parent


def _load_dotenv_file(env_path: Path) -> None:
    if not env_path.is_file():
        return
    try:
        from dotenv import load_dotenv

        load_dotenv(env_path, override=False)
        return
    except ImportError:
        pass

    for raw_line in env_path.read_text(encoding='utf-8').splitlines():
        line = raw_line.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        key, val = line.split('=', 1)
        key = key.strip()
        val = val.strip().strip('"').strip("'")
        if key:
            os.environ.setdefault(key, val)


def _env_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    return raw.strip().lower() in ('1', 'true', 'yes', 'on')


def _env_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        return int(raw.strip())
    except ValueError:
        return default


def _env_float(name: str, default: float) -> float:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        return float(raw.strip())
    except ValueError:
        return default


def _env_list(name: str, default: str) -> list[str]:
    raw = os.getenv(name, default)
    return [item.strip() for item in raw.split(',') if item.strip()]


_load_dotenv_file(REPO_ROOT / '.env')


# Core Security & Runtime Settings
SECRET_KEY = os.getenv(
    'DJANGO_SECRET_KEY',
    'django-insecure-local-development-only',
)

DEBUG = _env_bool('DJANGO_DEBUG', True)

ALLOWED_HOSTS = _env_list('DJANGO_ALLOWED_HOSTS', 'localhost,127.0.0.1')

CSRF_TRUSTED_ORIGINS = _env_list(
    'DJANGO_CSRF_TRUSTED_ORIGINS',
    'http://localhost:8000,http://127.0.0.1:8000',
)

if not DEBUG:
    SECURE_CONTENT_TYPE_NOSNIFF = True
    X_FRAME_OPTIONS = 'DENY'


# Application Definition
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'myapp',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.locale.LocaleMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'myproject.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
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

WSGI_APPLICATION = 'myproject.wsgi.application'


# Database
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': os.getenv('DJANGO_DB_PATH') or str(BASE_DIR / 'db.sqlite3'),
    }
}

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'


# Password Validation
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


# Internationalization
LANGUAGE_CODE = 'en-us'

LANGUAGES = [
    ('en', 'English'),
    ('es', 'Spanish'),
]

TIME_ZONE = os.getenv('DJANGO_TIME_ZONE', 'UTC')

USE_I18N = True

USE_TZ = True

LOCALE_PATHS = [BASE_DIR / 'locale']


# Static Files
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'


# Authentication Redirects
LOGIN_URL = 'login'
LOGIN_REDIRECT_URL = 'campaigns'
LOGOUT_REDIRECT_URL = 'login'


# Email
MAILERS = {
    'default': {
        'BACKEND': 'django.core.mail.backends.console.EmailBackend',
    },
}


# Repository Paths & Domain Configuration (Zero Hardcoded Magic Values)
ATLAS_DATA_DIR = Path(os.getenv('ATLAS_DATA_DIR') or (REPO_ROOT / 'data'))
ATLAS_FROZEN_CSV_PATH = Path(
    os.getenv('ATLAS_FROZEN_CSV_PATH') or (ATLAS_DATA_DIR / 'dataset_v1_FROZEN.csv')
)
ATLAS_ANALYSIS_DIR = REPO_ROOT / 'analysis'
ATLAS_ANALYSIS_OUTPUTS_DIR = ATLAS_ANALYSIS_DIR / 'outputs'
ATLAS_FIGURES_DIR = REPO_ROOT / 'figures'
ATLAS_TEMPLATES_DOC_DIR = REPO_ROOT / 'templates'
ATLAS_WRITING_DIR = REPO_ROOT / 'writing'
ATLAS_DECISION_LOG_PATH = REPO_ROOT / 'log' / 'decision_log.md'
ATLAS_DOCS_DIR = REPO_ROOT / 'docs'
ATLAS_SCHEMAS_DIR = REPO_ROOT / 'schemas'

ATLAS_AUTO_IMPORT_ON_STARTUP = _env_bool('ATLAS_AUTO_IMPORT_ON_STARTUP', True)
ATLAS_DEFAULT_PAGE_SIZE = _env_int('ATLAS_DEFAULT_PAGE_SIZE', 15)
ATLAS_MAX_PAGE_SIZE = _env_int('ATLAS_MAX_PAGE_SIZE', 100)
ATLAS_RECENT_ITEMS_LIMIT = _env_int('ATLAS_RECENT_ITEMS_LIMIT', 5)
ATLAS_AUDIT_LOG_LIMIT = _env_int('ATLAS_AUDIT_LOG_LIMIT', 100)
ATLAS_AGREEMENT_LOG_LIMIT = _env_int('ATLAS_AGREEMENT_LOG_LIMIT', 20)
ATLAS_SOURCE_MAX_CHARS = _env_int('ATLAS_SOURCE_MAX_CHARS', 24000)
ATLAS_SOURCE_FETCH_TIMEOUT = _env_int('ATLAS_SOURCE_FETCH_TIMEOUT', 20)
ATLAS_TEMPLATE_THRESHOLD = _env_int('ATLAS_TEMPLATE_THRESHOLD', 3)

LLM_API_URL = os.getenv('LLM_API_URL', 'http://localhost:5000').rstrip('/')
LLM_STATUS_TIMEOUT = _env_float('LLM_STATUS_TIMEOUT', 2.5)
