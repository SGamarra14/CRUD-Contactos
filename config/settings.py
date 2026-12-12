"""Configuración del proyecto. Todo lo que cambia entre entornos se lee de variables de entorno."""
from pathlib import Path

import environ
from django.contrib.messages import constants as niveles
from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent

env = environ.Env()
# Las variables ya definidas en el sistema tienen prioridad sobre las del archivo .env.
environ.Env.read_env(BASE_DIR / ".env")

# --- Entorno ---------------------------------------------------------------------------------

# Sin la variable, se asume producción: olvidar configurarla no debe exponer información.
DEBUG = env.bool("DEBUG", default=False)

SECRET_KEY = env("SECRET_KEY")
SECRET_KEY_DE_EJEMPLO = "clave-de-ejemplo-solo-para-desarrollo"
if not DEBUG and SECRET_KEY == SECRET_KEY_DE_EJEMPLO:
    raise ImproperlyConfigured(
        "SECRET_KEY tiene el valor de ejemplo. Define una clave propia para usar DEBUG=False."
    )

ALLOWED_HOSTS = env.list("ALLOWED_HOSTS", default=[])

# --- Aplicaciones ----------------------------------------------------------------------------

INSTALLED_APPS = [
    # En lugar de "django.contrib.admin", para usar cuentas/sitio_admin.py.
    "config.apps.ConfiguracionAdmin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.postgres",
    "django.contrib.staticfiles",
    "cuentas",
    "contactos",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "config.middleware.HtmxMiddleware",
    # Toda vista exige sesión, salvo las marcadas con @login_not_required.
    "config.middleware.SesionObligatoriaMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "contactos.contexto.menu",
            ],
        },
    },
]

# Bootstrap llama "danger" a lo que Django llama "error".
MESSAGE_TAGS = {niveles.ERROR: "danger"}

# --- Base de datos ---------------------------------------------------------------------------

DATABASES = {"default": env.db("DATABASE_URL")}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# --- Cuentas ---------------------------------------------------------------------------------

AUTH_USER_MODEL = "cuentas.Usuario"

# El primero se usa para guardar contraseñas nuevas.
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
]

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 10},
    },
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
]

LOGIN_URL = "entrar"
LOGIN_REDIRECT_URL = "contactos:inicio"
LOGOUT_REDIRECT_URL = "entrar"

# Administrador que crea el comando crear_usuario_prueba.
SEED_ADMIN_EMAIL = env("SEED_ADMIN_EMAIL", default="")
SEED_ADMIN_PASSWORD = env("SEED_ADMIN_PASSWORD", default="")

# --- Sesión y seguridad ----------------------------------------------------------------------

SESSION_ENGINE = "django.contrib.sessions.backends.db"
SESSION_EXPIRE_AT_BROWSER_CLOSE = False
# Segundos sin uso antes de caducar: el plazo se renueva en cada petición.
SESSION_COOKIE_AGE = env.int("SESSION_COOKIE_AGE", default=30 * 24 * 60 * 60)
SESSION_SAVE_EVERY_REQUEST = True
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"

# Fuera de desarrollo, las cookies solo viajan por HTTPS.
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG

SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
SECURE_REFERRER_POLICY = "same-origin"

# --- Idioma y hora ---------------------------------------------------------------------------

LANGUAGE_CODE = "es"
USE_I18N = True
# Las fechas se guardan con zona horaria y se muestran en hora de Lima.
USE_TZ = True
TIME_ZONE = "America/Lima"

# --- Archivos --------------------------------------------------------------------------------

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

# Las fotos no tienen una URL pública (no se define MEDIA_URL): las sirve una vista con sesión.
MEDIA_ROOT = BASE_DIR / "media"

# --- Logs ------------------------------------------------------------------------------------

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "sin_datos": {
            "()": "config.registro.FormateadorSinDatos",
            "format": "{asctime} {levelname} {name}: {message}",
            "style": "{",
        },
    },
    "handlers": {
        "consola": {"class": "logging.StreamHandler", "formatter": "sin_datos"},
    },
    "root": {"handlers": ["consola"], "level": "INFO"},
    # Sin handlers propios, los mensajes de Django llegan a "root" y usan el mismo formato.
    "loggers": {"django": {"handlers": [], "level": "INFO", "propagate": True}},
}
