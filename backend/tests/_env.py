"""Isolated configuration for tests: a temporary database and upload folder, never the real development ones.
Imported before any `app` module so that app.core.config reads these values."""
import os
import tempfile

_tmp = tempfile.mkdtemp(prefix="dv-test-")
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp}/test.db"
os.environ["UPLOAD_DIR"] = f"{_tmp}/uploads"
os.environ["JWT_SECRET"] = "test-secret-not-for-production-0123456789"
os.environ["RATE_LIMIT_DISABLED"] = "1"  # tests that need the limiter switch it on explicitly
os.environ["ADMIN_EMAILS"] = "admin@example.com"
