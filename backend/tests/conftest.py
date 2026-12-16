"""Test setup: point the app at a throwaway SQLite file and a throwaway JWT secret
before the app is imported. Nothing here touches your real database or .env."""
import os
import secrets
import tempfile

_tmp_dir = tempfile.mkdtemp(prefix="spenit-test-")
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp_dir}/test.db"
os.environ["SECRET_KEY"] = secrets.token_urlsafe(48)
os.environ["ACCESS_TOKEN_EXPIRE_MINUTES"] = "60"
