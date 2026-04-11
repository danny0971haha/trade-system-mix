from datetime import date, datetime

import pytest
from django.test import TestCase, Client
from zoneinfo import ZoneInfo

from apps.instruments.models import Instrument
from apps.news_ai.models import NewsArticle, AISummary


@pytest.mark.django_db
class TestNewsAIViews(TestCase):
    def setUp(self):
        self.client = Client()
        self.instrument = Instrument.objects.create(
            symbol="AAPL",
            name_zh="Apple Inc.",
            market="NASDAQ",
            asset_type="stock",
            source="test",
            fetched_at=datetime(2026, 1, 1, tzinfo=ZoneInfo("UTC")),
            effective_date=date(2026, 1, 1),
        )

    def test_news_list_returns_404_for_unknown_symbol(self):
        response = self.client.get("/news/XXXXX/")

        self.assertEqual(response.status_code, 404)

    def test_news_list_returns_200_for_valid_symbol(self):
        response = self.client.get("/news/AAPL/")

        self.assertEqual(response.status_code, 200)

    def test_news_list_context_contains_instrument(self):
        response = self.client.get("/news/AAPL/")

        self.assertIn("instrument", response.context)
        self.assertEqual(response.context["instrument"].symbol, "AAPL")

    def test_news_list_context_contains_articles(self):
        NewsArticle.objects.create(
            instrument=self.instrument,
            title="Test Article",
            url="https://example.com",
            source="example.com",
            description="Test description",
            api_source="brave",
        )

        response = self.client.get("/news/AAPL/")

        self.assertIn("articles", response.context)
        self.assertEqual(len(response.context["articles"]), 1)

    def test_news_list_context_contains_summaries(self):
        AISummary.objects.create(
            instrument=self.instrument,
            prompt="Test prompt",
            result="Test summary",
            model_name="mimo-v2-pro",
        )

        response = self.client.get("/news/AAPL/")

        self.assertIn("summaries", response.context)
        self.assertEqual(len(response.context["summaries"]), 1)

    def test_news_list_empty_state(self):
        response = self.client.get("/news/AAPL/")

        self.assertEqual(response.context["articles"], [])
        self.assertEqual(response.context["summaries"], [])
