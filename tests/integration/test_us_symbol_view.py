from datetime import date, datetime
from decimal import Decimal

import pytest
from django.test import TestCase, Client
from zoneinfo import ZoneInfo

from apps.instruments.models import Instrument
from apps.market_data.models import DailyBar, QuoteSnapshot
from apps.news_ai.models import AISummary, NewsArticle


@pytest.mark.django_db
class TestUsSymbolDetailView(TestCase):
    def setUp(self):
        self.client = Client()

    def test_view_returns_404_for_unknown_symbol(self):
        response = self.client.get("/us/XXXXX/")

        self.assertEqual(response.status_code, 404)

    def test_view_returns_200_for_valid_symbol(self):
        instrument = Instrument.objects.create(
            symbol="AAPL",
            name_zh="Apple Inc.",
            market="NASDAQ",
            asset_type="stock",
            source="test",
            fetched_at=datetime(2026, 1, 1, tzinfo=ZoneInfo("UTC")),
            effective_date=date(2026, 1, 1),
        )

        QuoteSnapshot.objects.create(
            instrument=instrument,
            last_price=Decimal("175.50"),
            source="test",
            fetched_at=datetime(2026, 4, 10, 14, 0, tzinfo=ZoneInfo("UTC")),
            freshness_status="fresh",
        )

        DailyBar.objects.create(
            instrument=instrument,
            trade_date=date(2026, 4, 9),
            open_price=Decimal("174.00"),
            high_price=Decimal("176.00"),
            low_price=Decimal("173.50"),
            close_price=Decimal("175.50"),
            volume=1000000,
            turnover_value=0,
            source="test",
            fetched_at=datetime(2026, 1, 1, tzinfo=ZoneInfo("UTC")),
        )

        response = self.client.get("/us/AAPL/")

        self.assertEqual(response.status_code, 200)

    def test_view_context_contains_instrument(self):
        Instrument.objects.create(
            symbol="AAPL",
            name_zh="Apple Inc.",
            market="NASDAQ",
            asset_type="stock",
            source="test",
            fetched_at=datetime(2026, 1, 1, tzinfo=ZoneInfo("UTC")),
            effective_date=date(2026, 1, 1),
        )

        response = self.client.get("/us/AAPL/")

        self.assertIn("instrument", response.context)
        self.assertEqual(response.context["instrument"].symbol, "AAPL")

    def test_view_context_contains_freshness(self):
        Instrument.objects.create(
            symbol="AAPL",
            name_zh="Apple Inc.",
            market="NASDAQ",
            asset_type="stock",
            source="test",
            fetched_at=datetime(2026, 1, 1, tzinfo=ZoneInfo("UTC")),
            effective_date=date(2026, 1, 1),
        )

        response = self.client.get("/us/AAPL/")

        self.assertIn("freshness", response.context)
        self.assertEqual(response.context["freshness"]["quote_freshness"], "stale")

    def test_view_context_contains_chart_data_json(self):
        Instrument.objects.create(
            symbol="AAPL",
            name_zh="Apple Inc.",
            market="NASDAQ",
            asset_type="stock",
            source="test",
            fetched_at=datetime(2026, 1, 1, tzinfo=ZoneInfo("UTC")),
            effective_date=date(2026, 1, 1),
        )

        response = self.client.get("/us/AAPL/")

        self.assertIn("chart_data_json", response.context)

    def test_view_context_contains_all_expected_keys(self):
        Instrument.objects.create(
            symbol="AAPL",
            name_zh="Apple Inc.",
            market="NASDAQ",
            asset_type="stock",
            source="test",
            fetched_at=datetime(2026, 1, 1, tzinfo=ZoneInfo("UTC")),
            effective_date=date(2026, 1, 1),
        )

        response = self.client.get("/us/AAPL/")

        expected_keys = [
            "instrument",
            "quote",
            "bars",
            "indicators",
            "freshness",
            "chart_data_json",
        ]

        for key in expected_keys:
            self.assertIn(key, response.context, f"Context should contain '{key}'")

    def test_view_renders_embedded_news_and_ai_preview_with_canonical_symbol(self):
        instrument = Instrument.objects.create(
            symbol="AAPL",
            name_zh="Apple Inc.",
            market="NASDAQ",
            asset_type="stock",
            source="test",
            fetched_at=datetime(2026, 1, 1, tzinfo=ZoneInfo("UTC")),
            effective_date=date(2026, 1, 1),
        )

        article = NewsArticle.objects.create(
            instrument=instrument,
            title="Apple launches compact AI preview",
            url="https://example.com/apple-ai-preview",
            source="Example News",
            description="Apple shipped a compact preview for symbol detail pages.",
            api_source="brave",
        )
        summary = AISummary.objects.create(
            instrument=instrument,
            prompt="Summarize recent Apple headlines",
            result="AI summary for Apple.",
            model_name="mimo-v2-pro",
        )
        summary.news_articles.add(article)

        response = self.client.get("/us/aapl/")

        self.assertEqual(response.status_code, 200)
        self.assertIn("recent_news_articles", response.context)
        self.assertIn("latest_ai_summary", response.context)
        self.assertEqual(len(response.context["recent_news_articles"]), 1)
        self.assertEqual(response.context["recent_news_articles"][0].title, article.title)
        self.assertEqual(response.context["latest_ai_summary"].id, summary.id)
        self.assertContains(response, "News &amp; AI")
        self.assertContains(response, "Apple launches compact AI preview")
        self.assertContains(response, "AI summary for Apple.")
        self.assertContains(response, 'href="/news/AAPL/"')

    def test_view_hides_embedded_news_and_ai_section_when_no_data_exists(self):
        Instrument.objects.create(
            symbol="AAPL",
            name_zh="Apple Inc.",
            market="NASDAQ",
            asset_type="stock",
            source="test",
            fetched_at=datetime(2026, 1, 1, tzinfo=ZoneInfo("UTC")),
            effective_date=date(2026, 1, 1),
        )

        response = self.client.get("/us/AAPL/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["recent_news_articles"], [])
        self.assertIsNone(response.context["latest_ai_summary"])
        self.assertNotContains(response, "News &amp; AI")
