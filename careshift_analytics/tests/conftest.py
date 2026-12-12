import os

os.environ.setdefault("SECRET_KEY", "test-only-secret-key")
os.environ.setdefault("POSTGRES_URL", "postgresql+asyncpg://u:p@localhost:5432/unused")
