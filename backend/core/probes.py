"""Dependency probes used by readiness and startup endpoints."""

from uuid import uuid4

from django.core.cache import caches
from django.db import connection
from django.db.migrations.executor import MigrationExecutor


READY = 'ready'
NOT_READY = 'not_ready'


def collect_dependency_checks():
    """Return generic dependency states without exposing connection details."""
    checks = {
        'database': NOT_READY,
        'cache': NOT_READY,
        'migrations': NOT_READY,
    }

    try:
        with connection.cursor() as cursor:
            cursor.execute('SELECT 1')
            cursor.fetchone()
        checks['database'] = READY

        executor = MigrationExecutor(connection)
        targets = executor.loader.graph.leaf_nodes()
        if not executor.migration_plan(targets):
            checks['migrations'] = READY
    except Exception:  # A probe must report dependency failure, not raise it.
        pass

    cache = None
    cache_key = f'readiness:{uuid4().hex}'
    try:
        cache = caches['default']
        cache.set(cache_key, READY, timeout=5)
        if cache.get(cache_key) == READY:
            checks['cache'] = READY
    except Exception:  # Redis/cache outages are represented by HTTP 503.
        pass
    finally:
        if cache is not None:
            try:
                cache.delete(cache_key)
            except Exception:
                pass

    return checks


def dependencies_are_ready(checks):
    return all(value == READY for value in checks.values())
