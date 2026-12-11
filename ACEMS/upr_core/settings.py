"""
Django settings for UPR Affiliated Colleges Examination & LMS project.

Generated for University of Poonch Rawalakot (UPR).
"""

from pathlib import Path
import os
import sys
from dotenv import load_dotenv

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# Add apps directory to Python path for clean modular imports
APPS_DIR = BASE_DIR / 'apps'
if str(APPS_DIR) not in sys.path:
    sys.path.insert(0, str(APPS_DIR))

# Load environment variables from .env file if present
load_dotenv(BASE_DIR / '.env')

# Quick-start development settings - unsuitable for production
# See https://docs.djangoproject.com/en/stable/howto/deployment/checklist/

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = os.environ.get(
    'DJANGO_SECRET_KEY',
    'django-insecure-upr-examination-lms-dev-secret-key-change-in-production'
)

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = os.environ.get('DJANGO_DEBUG', 'True').lower() in ('true', '1', 'yes')

ALLOWED_HOSTS = [
    host.strip()
    for host in os.environ.get(
        'DJANGO_ALLOWED_HOSTS', 'localhost,127.0.0.1,[::1],::1,0.0.0.0'
    ).split(',')
    if host.strip()
]
# Local development origins are always trusted so the login form works no matter
# whether the site is opened as localhost or 127.0.0.1, on port 8000/8001/8765.
_LOCAL_ORIGINS = [
    f'http://{host}:{port}'
    for host in ('localhost', '127.0.0.1')
    for port in (8000, 8001, 8080, 8765)
]
CSRF_TRUSTED_ORIGINS = _LOCAL_ORIGINS + [
    origin.strip()
    for origin in os.environ.get('CSRF_TRUSTED_ORIGINS', '').split(',')
    if origin.strip()
]

# Cookies are shared by every site on "localhost" regardless of port, so another
# Django project running on your PC overwrites a cookie called "csrftoken" and
# causes "CSRF token from POST incorrect". Project-specific names avoid that.
CSRF_COOKIE_NAME = 'upr_csrftoken'
SESSION_COOKIE_NAME = 'upr_sessionid'
CSRF_FAILURE_VIEW = 'apps.accounts.views.csrf_failure'

# Application definition
DJANGO_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
]

THIRD_PARTY_APPS = [
    'rest_framework',
    'corsheaders',
]

LOCAL_APPS = [
    'apps.core.apps.CoreConfig',
    'apps.accounts.apps.AccountsConfig',
    'apps.academics.apps.AcademicsConfig',
    'apps.exams.apps.ExamsConfig',
]

INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.middleware.gzip.GZipMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'upr_core.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [
            BASE_DIR / 'frontend' / 'templates',
            BASE_DIR / 'frontend',
        ],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
            'builtins': [
                'django.templatetags.static',
            ],
        },
    },
]

WSGI_APPLICATION = 'upr_core.wsgi.application'
ASGI_APPLICATION = 'upr_core.asgi.application'

# Database
# https://docs.djangoproject.com/en/stable/ref/settings/#databases
DB_ENGINE = os.environ.get('DB_ENGINE', 'django.db.backends.postgresql').strip()
DB_NAME = os.environ.get('DB_NAME', 'upr_lms_db').strip()
DB_USER = os.environ.get('DB_USER', 'postgres').strip()
DB_PASSWORD = os.environ.get('DB_PASSWORD', '')
DB_HOST = os.environ.get('DB_HOST', '127.0.0.1').strip()
DB_PORT = os.environ.get('DB_PORT', '5432').strip()

# Production and normal local runs always use PostgreSQL. An explicit opt-in
# SQLite database is available only for isolated automated tests.
if os.environ.get('DJANGO_USE_SQLITE_FOR_TESTS') == '1':
    DATABASES = {'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': ':memory:'}}
else:
    if DB_ENGINE != 'django.db.backends.postgresql':
        raise RuntimeError('This project requires PostgreSQL (DB_ENGINE=django.db.backends.postgresql).')
    if not DB_NAME or not DB_USER:
        raise RuntimeError('Set DB_NAME and DB_USER in the environment or .env file.')
    DATABASES = {
        'default': {
            'ENGINE': DB_ENGINE,
            'NAME': DB_NAME,
            'USER': DB_USER,
            'PASSWORD': DB_PASSWORD,
            'HOST': DB_HOST,
            'PORT': DB_PORT,
            # Persistent connections go stale when PostgreSQL restarts or the PC
            # sleeps (-> 500 errors), so they are off in development and
            # health-checked otherwise.
            'CONN_MAX_AGE': 0 if DEBUG else 60,
            'CONN_HEALTH_CHECKS': True,
            'OPTIONS': {
                'connect_timeout': 5,
                'sslmode': os.environ.get('DB_SSLMODE', 'prefer'),
            },
        }
    }

# Password validation
# https://docs.djangoproject.com/en/stable/ref/settings/#auth-password-validators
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

# Password reset emails are printed to the runserver console in development.
# Configure SMTP variables in .env for delivery to users.
EMAIL_BACKEND = os.environ.get(
    'EMAIL_BACKEND', 'django.core.mail.backends.console.EmailBackend'
).strip()
EMAIL_HOST = os.environ.get('EMAIL_HOST', '').strip()
EMAIL_PORT = int(os.environ.get('EMAIL_PORT', '587'))
EMAIL_USE_TLS = os.environ.get('EMAIL_USE_TLS', 'True').lower() in ('1', 'true', 'yes')
EMAIL_USE_SSL = os.environ.get('EMAIL_USE_SSL', 'False').lower() in ('1', 'true', 'yes')
EMAIL_HOST_USER = os.environ.get('EMAIL_HOST_USER', '').strip()
EMAIL_HOST_PASSWORD = os.environ.get('EMAIL_HOST_PASSWORD', '')
DEFAULT_FROM_EMAIL = os.environ.get('DEFAULT_FROM_EMAIL', 'UPR Examination & LMS <no-reply@localhost>')

# Internationalization
# https://docs.djangoproject.com/en/stable/topics/i18n/
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Asia/Karachi'
USE_I18N = True
USE_TZ = True

# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/stable/howto/static-files/
STATIC_URL = '/static/'
STATICFILES_DIRS = [
    BASE_DIR / 'frontend' / 'assets',
]
STATIC_ROOT = BASE_DIR / 'staticfiles'

# Media uploads (Student photos, Challan receipts, Documents)
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'
# Admission documents / notice attachments: NOT under MEDIA_ROOT, never served directly.
PRIVATE_MEDIA_ROOT = BASE_DIR / 'private_media'
# Roll-number-slip rule: below this attendance % (after enough lectures) a student is not eligible. 0 disables.
ATTENDANCE_MIN_PERCENT = int(os.environ.get('ATTENDANCE_MIN_PERCENT', '75'))
ATTENDANCE_MIN_LECTURES = int(os.environ.get('ATTENDANCE_MIN_LECTURES', '8'))
# Public application form: max submissions per IP per hour.
APPLY_RATE_LIMIT = int(os.environ.get('APPLY_RATE_LIMIT', '10'))

# Default primary key field type
# https://docs.djangoproject.com/en/stable/ref/settings/#default-auto-field
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Custom User Model & Authentication Configuration
AUTH_USER_MODEL = 'accounts.CustomUser'

AUTHENTICATION_BACKENDS = [
    'apps.accounts.backends.EmailOrUsernameModelBackend',
    'django.contrib.auth.backends.ModelBackend',
]

LOGIN_URL = 'accounts:login'
LOGIN_REDIRECT_URL = 'accounts:portal_redirect'
LOGOUT_REDIRECT_URL = 'accounts:login'

# Django REST Framework Settings
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.SessionAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
}

# CORS configuration
CORS_ALLOW_ALL_ORIGINS = DEBUG
