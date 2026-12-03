import os
import tempfile

test_directory = tempfile.TemporaryDirectory(prefix="veyora-test-")
os.environ["VEYORA_DATA"] = test_directory.name
for name in ("DATABASE_URL", "MYSQL_HOST", "VEYORA_SECURE_COOKIES", "VEYORA_REDIS_URL", "VEYORA_SMTP_HOST"):
    os.environ.pop(name, None)


def pytest_sessionfinish():
    from storage import engine

    engine.dispose()
    test_directory.cleanup()
