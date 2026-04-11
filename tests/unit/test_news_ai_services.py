from datetime import date, datetime
from unittest.mock import MagicMock, patch

from django.test import TestCase
from django.utils import timezone
from zoneinfo import ZoneInfo

from apps.instruments.models import Instrument
from apps.news_ai.adapters import BraveNewsAdapter, NormalizedNewsRecord
from apps.news_ai.mimo_adapter import MimoAIAdapter, AIAnalysisResult
from apps.news_ai.models import NewsArticle, AISummary
from apps.news_ai.services import NewsService, AIService


class TestBraveNewsAdapter(TestCase):
    def setUp(self):
        self.adapter = BraveNewsAdapter(api_key="test-key")

    @patch("apps.news_ai.adapters.urlopen")
    def test_fetch_news_success(self, mock_urlopen):
        mock_response = MagicMock()
        mock_response.read.return_value = b'{"web": {"results": [{"title": "Test News", "url": "https://example.com", "meta_url": {"hostname": "example.com"}, "description": "Test description"}]}}'
        mock_urlopen.return_value.__enter__.return_value = mock_response

        result = self.adapter.fetch_news("AAPL", count=5)

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].title, "Test News")
        self.assertEqual(result[0].url, "https://example.com")

    @patch("apps.news_ai.adapters.urlopen")
    def test_fetch_news_empty_results(self, mock_urlopen):
        mock_response = MagicMock()
        mock_response.read.return_value = b'{"web": {"results": []}}'
        mock_urlopen.return_value.__enter__.return_value = mock_response

        result = self.adapter.fetch_news("AAPL", count=5)

        self.assertEqual(len(result), 0)

    @patch("apps.news_ai.adapters.urlopen")
    def test_fetch_news_handles_errors(self, mock_urlopen):
        from urllib.error import URLError
        mock_urlopen.side_effect = URLError("Connection refused")

        result = self.adapter.fetch_news("AAPL", count=5)

        self.assertEqual(len(result), 0)


class TestMimoAIAdapter(TestCase):
    def setUp(self):
        self.adapter = MimoAIAdapter(api_key="test-key")

    @patch("apps.news_ai.mimo_adapter.urlopen")
    def test_analyze_symbol_success(self, mock_urlopen):
        mock_response = MagicMock()
        mock_response.read.return_value = b'{"choices": [{"message": {"content": "Positive sentiment"}}]}'
        mock_urlopen.return_value.__enter__.return_value = mock_response

        result = self.adapter.analyze_symbol("AAPL", ["Test headline"], "NASDAQ")

        self.assertTrue(result.success)
        self.assertEqual(result.result, "Positive sentiment")
        self.assertEqual(result.model_name, "mimo-v2-pro")

    @patch("apps.news_ai.mimo_adapter.urlopen")
    def test_analyze_symbol_handles_errors(self, mock_urlopen):
        from urllib.error import URLError
        mock_urlopen.side_effect = URLError("Connection refused")

        result = self.adapter.analyze_symbol("AAPL", ["Test headline"], "NASDAQ")

        self.assertFalse(result.success)
        self.assertIn("unavailable", result.result)


class TestNewsService(TestCase):
    def setUp(self):
        self.instrument = Instrument.objects.create(
            symbol="AAPL",
            name_zh="Apple Inc.",
            market="NASDAQ",
            asset_type="stock",
            source="test",
            fetched_at=datetime(2026, 1, 1, tzinfo=ZoneInfo("UTC")),
            effective_date=date(2026, 1, 1),
        )

    def test_fetch_and_save_news_without_adapter(self):
        service = NewsService(brave_adapter=None)
        result = service.fetch_and_save_news("AAPL")

        self.assertEqual(result, [])

    def test_fetch_and_save_news_with_adapter(self):
        mock_adapter = MagicMock()
        mock_adapter.fetch_news.return_value = [
            NormalizedNewsRecord(
                title="Test News",
                url="https://example.com",
                source="example.com",
                description="Test description",
                image_url="",
                api_source="brave",
                fetched_at=timezone.now(),
            )
        ]

        service = NewsService(brave_adapter=mock_adapter)
        result = service.fetch_and_save_news("AAPL")

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].title, "Test News")
        self.assertTrue(NewsArticle.objects.filter(url="https://example.com").exists())

    def test_get_recent_news(self):
        NewsArticle.objects.create(
            instrument=self.instrument,
            title="Recent News",
            url="https://example.com",
            source="example.com",
            description="Test",
            api_source="brave",
        )

        service = NewsService()
        result = service.get_recent_news("AAPL")

        self.assertEqual(len(result), 1)


class TestAIService(TestCase):
    def setUp(self):
        self.instrument = Instrument.objects.create(
            symbol="AAPL",
            name_zh="Apple Inc.",
            market="NASDAQ",
            asset_type="stock",
            source="test",
            fetched_at=datetime(2026, 1, 1, tzinfo=ZoneInfo("UTC")),
            effective_date=date(2026, 1, 1),
        )

    def test_generate_summary_without_adapter(self):
        service = AIService(mimo_adapter=None)
        result = service.generate_summary("AAPL")

        self.assertIsNone(result)

    def test_generate_summary_with_adapter(self):
        mock_adapter = MagicMock()
        mock_adapter.analyze_symbol.return_value = AIAnalysisResult(
            prompt="Test prompt",
            result="Positive sentiment",
            model_name="mimo-v2-pro",
            created_at=timezone.now(),
            success=True,
        )

        service = AIService(mimo_adapter=mock_adapter)
        result = service.generate_summary("AAPL")

        self.assertIsNotNone(result)
        self.assertEqual(result.result, "Positive sentiment")
        self.assertTrue(AISummary.objects.filter(instrument=self.instrument).exists())

    def test_get_recent_summaries(self):
        AISummary.objects.create(
            instrument=self.instrument,
            prompt="Test prompt",
            result="Test result",
            model_name="mimo-v2-pro",
        )

        service = AIService()
        result = service.get_recent_summaries("AAPL")

        self.assertEqual(len(result), 1)
