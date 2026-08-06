from django.test import override_settings
from unittest.mock import MagicMock, patch

from rest_framework.test import APITestCase


@override_settings(ALLOWED_HOSTS=['testserver'])
class HealthCheckTests(APITestCase):
    def test_health_check_is_public_and_uses_contract_envelope(self):
        response = self.client.get('/api/health/')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data,
            {
                'code': 'OK',
                'message': '',
                'data': {'status': 'healthy'},
            },
        )

    def test_readiness_and_startup_are_public_and_ready(self):
        for path in ('/api/readiness/', '/api/startup/'):
            response = self.client.get(path)

            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.data['code'], 'OK')
            self.assertEqual(response.data['data']['status'], 'ready')
            self.assertEqual(
                response.data['data']['checks'],
                {
                    'database': 'ready',
                    'cache': 'ready',
                    'migrations': 'ready',
                },
            )

    @patch('core.probes.connection.cursor')
    def test_database_failure_only_fails_dependency_probes(self, cursor):
        cursor.side_effect = ConnectionError('database unavailable')

        readiness = self.client.get('/api/readiness/')
        liveness = self.client.get('/api/health/')

        self.assertEqual(readiness.status_code, 503)
        self.assertEqual(readiness.data['code'], 'SERVICE_NOT_READY')
        self.assertEqual(
            readiness.data['errors']['dependencies'],
            ['database', 'migrations'],
        )
        self.assertNotIn('database unavailable', str(readiness.data))
        self.assertEqual(liveness.status_code, 200)

    @patch('core.probes.caches')
    def test_cache_failure_returns_generic_503(self, cache_handler):
        cache = MagicMock()
        cache.set.side_effect = ConnectionError('redis secret details')
        cache.delete.side_effect = ConnectionError('redis unavailable')
        cache_handler.__getitem__.return_value = cache

        response = self.client.get('/api/readiness/')

        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.data['code'], 'SERVICE_NOT_READY')
        self.assertEqual(response.data['errors']['dependencies'], ['cache'])
        self.assertNotIn('redis secret details', str(response.data))

    @patch('core.probes.MigrationExecutor')
    def test_pending_migration_returns_503(self, executor_class):
        executor = executor_class.return_value
        executor.loader.graph.leaf_nodes.return_value = [('accounts', '9999')]
        executor.migration_plan.return_value = [object()]

        response = self.client.get('/api/startup/')

        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.data['errors']['dependencies'],
            ['migrations'],
        )
