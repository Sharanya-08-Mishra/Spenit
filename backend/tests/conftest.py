"""Test setup: point the app at a throwaway SQLite file before it is imported."""
import os
import tempfile

_tmp_dir = tempfile.mkdtemp(prefix="spenit-test-")
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp_dir}/test.db"
