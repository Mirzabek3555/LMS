"""Development settings."""
from .base import *  # noqa

DEBUG = True
ALLOWED_HOSTS = ["*"]

# Debug Toolbar
INSTALLED_APPS += ["debug_toolbar"]
MIDDLEWARE.insert(0, "debug_toolbar.middleware.DebugToolbarMiddleware")
INTERNAL_IPS = ["127.0.0.1"]

# Email — console backend for dev
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

# Simplified logging in dev
LOGGING["root"]["level"] = "DEBUG"
