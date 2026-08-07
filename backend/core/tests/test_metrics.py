"""Tests for in-process RED metrics and the scrape endpoint."""

from django.test import override_settings
from rest_framework.test import APITestCase

from core.metrics import observe_request, render_prometheus_text, reset_metrics, snapshot


@override_settings(ALLOWED_HOSTS=['testserver'])
class MetricsEndpointTests(APITestCase):
    def setUp(self):
        reset_metrics()

    def tearDown(self):
        reset_metrics()

    def test_metrics_endpoint_exposes_prometheus_text(self):
        observe_request(
            method='GET',
            path='/api/health/',
            status_code=200,
            duration_ms=12.5,
        )
        response = self.client.get('/api/metrics/')

        self.assertEqual(response.status_code, 200)
        self.assertIn('text/plain', response['Content-Type'])
        body = response.content.decode('utf-8')
        self.assertIn('http_requests_total{', body)
        self.assertIn('route="/api/health/"', body)
        self.assertIn('status_class="2xx"', body)

    def test_metrics_json_snapshot_and_path_normalization(self):
        observe_request(
            method='GET',
            path='/api/schedules/42/',
            status_code=404,
            duration_ms=8,
        )
        response = self.client.get('/api/metrics/?format=json')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['code'], 'OK')
        data = response.data['data']
        self.assertTrue(
            any(
                item['route'] == '/api/schedules/:id/'
                and item['status_class'] == '4xx'
                for item in data['requests']
            )
        )
        text = render_prometheus_text()
        self.assertIn('le="10"', text)
        self.assertGreaterEqual(snapshot()['uptime_seconds'], 0)
