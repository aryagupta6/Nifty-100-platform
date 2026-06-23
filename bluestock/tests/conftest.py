import pytest
from django.conf import settings
from django.apps import apps
from unittest.mock import MagicMock

# 1. Mock Redis Connection class for throttling tests
class MockRedisConnection:
    def __init__(self):
        self.store = {}
        self.ttls = {}

    def incr(self, key):
        self.store[key] = self.store.get(key, 0) + 1
        return self.store[key]

    def decr(self, key):
        self.store[key] = self.store.get(key, 0) - 1
        return self.store[key]

    def expire(self, key, seconds):
        self.ttls[key] = seconds
        return True

@pytest.fixture(autouse=True)
def mock_redis_connection(monkeypatch):
    """Automatically mock django_redis get_redis_connection for all tests."""
    mock_conn = MockRedisConnection()
    
    # We patch both django_redis.get_redis_connection and direct imports in throttling.py
    import django_redis
    monkeypatch.setattr(django_redis, "get_redis_connection", lambda alias="default": mock_conn)
    
    import api_management.throttling
    monkeypatch.setattr(api_management.throttling, "get_redis_connection", lambda alias="default": mock_conn)
    
    return mock_conn

# 2. Configure Django to use LocMemCache in-memory backend for standard caching (nonce checks)
def pytest_configure():
    settings.CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "unique-test-cache-location",
        }
    }

# 3. Create tables for unmanaged models (managed = False) in the test database
@pytest.fixture(scope='session', autouse=True)
def setup_unmanaged_models(django_db_setup, django_db_blocker):
    """
    Ensure unmanaged models (like our PostgreSQL star schema fact/dim tables)
    have their tables created in the test database before tests run.
    """
    with django_db_blocker.unblock():
        from django.db import connection
        unmanaged_models = [
            model for model in apps.get_models()
            if not model._meta.managed
        ]
        
        # Get existing tables to prevent duplicate creation errors and database transaction aborts
        existing_tables = connection.introspection.table_names()
        
        for model in unmanaged_models:
            if model._meta.db_table in existing_tables:
                continue
            
            # Temporarily mark as managed to let the schema_editor create the table
            model._meta.managed = True
            try:
                # Open separate schema_editor block for each model to isolate transactions
                with connection.schema_editor() as schema_editor:
                    schema_editor.create_model(model)
            except Exception:
                # Ignore exceptions if table already exists or has key issues
                pass
            finally:
                # Revert to unmanaged
                model._meta.managed = False
