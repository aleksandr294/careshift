import os

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "careshift.settings")
os.environ.setdefault("SECRET_KEY", "test-only-secret-key")
os.environ.setdefault("POSTGRES_URL", "postgresql://u:p@localhost:5432/unused")

django.setup()
