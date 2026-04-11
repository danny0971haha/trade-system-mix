import json
from unittest.mock import MagicMock, patch

from django.test import TestCase

from apps.alerts.adapters import DiscordWebhookAdapter


class TestDiscordWebhookAdapter(TestCase):
    def setUp(self):
        self.adapter = DiscordWebhookAdapter()

    @patch("apps.alerts.adapters.urlopen")
    def test_send_success(self, mock_urlopen):
        mock_response = MagicMock()
        mock_response.status = 204
        mock_urlopen.return_value.__enter__.return_value = mock_response

        success, error = self.adapter.send("https://discord.com/api/webhooks/test", "Hello")

        self.assertTrue(success)
        self.assertEqual(error, "")

        args, kwargs = mock_urlopen.call_args
        request = args[0]
        self.assertEqual(request.full_url, "https://discord.com/api/webhooks/test")
        self.assertEqual(request.get_method(), "POST")
        self.assertEqual(json.loads(request.data), {"content": "Hello"})

    @patch("apps.alerts.adapters.urlopen")
    def test_send_http_error(self, mock_urlopen):
        from urllib.error import HTTPError

        mock_urlopen.side_effect = HTTPError(
            "https://discord.com/api/webhooks/test", 429, "Too Many Requests", {}, None
        )

        success, error = self.adapter.send("https://discord.com/api/webhooks/test", "Hello")

        self.assertFalse(success)
        self.assertIn("429", error)

    @patch("apps.alerts.adapters.urlopen")
    def test_send_url_error(self, mock_urlopen):
        from urllib.error import URLError

        mock_urlopen.side_effect = URLError("Connection refused")

        success, error = self.adapter.send("https://discord.com/api/webhooks/test", "Hello")

        self.assertFalse(success)
        self.assertIn("Connection refused", error)

    def test_hash_webhook_url_is_deterministic(self):
        url = "https://discord.com/api/webhooks/123/abc"

        hash1 = DiscordWebhookAdapter.hash_webhook_url(url)
        hash2 = DiscordWebhookAdapter.hash_webhook_url(url)

        self.assertEqual(hash1, hash2)
        self.assertEqual(len(hash1), 64)
