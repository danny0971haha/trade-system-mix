from datetime import date, datetime
from decimal import Decimal

import pytest
from django.test import TestCase, Client
from zoneinfo import ZoneInfo

from apps.instruments.models import Instrument, InstrumentAssetType, InstrumentMarket
from apps.market_data.models import DailyBar, QuoteSnapshot
from apps.news_ai.models import AISummary, NewsArticle


@pytest.mark.django_db
class TestSymbolDetailView(TestCase):
    def setUp(self):
        self.client = Client()

    def test_view_returns_404_for_unknown_symbol(self):
        response = self.client.get("/tw/XXXXX/")

        self.assertEqual(response.status_code, 404)

    def test_view_returns_200_for_valid_symbol(self):
        instrument = Instrument.objects.create(
            symbol="2330",
            name_zh="台積電",
            market="TWSE",
            asset_type="stock",
            source="test",
            fetched_at=datetime(2026, 1, 1, tzinfo=ZoneInfo("UTC")),
            effective_date=date(2026, 1, 1),
        )

        QuoteSnapshot.objects.create(
            instrument=instrument,
            last_price=Decimal("600.00"),
            source="test",
            fetched_at=datetime(2026, 4, 10, 14, 0, tzinfo=ZoneInfo("UTC")),
            freshness_status="fresh",
        )

        DailyBar.objects.create(
            instrument=instrument,
            trade_date=date(2026, 4, 9),
            open_price=Decimal("595"),
            high_price=Decimal("605"),
            low_price=Decimal("590"),
            close_price=Decimal("600"),
            volume=1000000,
            turnover_value=600000000,
            source="test",
            fetched_at=datetime(2026, 1, 1, tzinfo=ZoneInfo("UTC")),
        )

        response = self.client.get("/tw/2330/")

        self.assertEqual(response.status_code, 200)

    def test_view_context_contains_instrument(self):
        Instrument.objects.create(
            symbol="2330",
            name_zh="台積電",
            market="TWSE",
            asset_type="stock",
            source="test",
            fetched_at=datetime(2026, 1, 1, tzinfo=ZoneInfo("UTC")),
            effective_date=date(2026, 1, 1),
        )

        response = self.client.get("/tw/2330/")

        self.assertIn("instrument", response.context)
        self.assertEqual(response.context["instrument"].symbol, "2330")

    def test_view_context_contains_freshness(self):
        Instrument.objects.create(
            symbol="2330",
            name_zh="台積電",
            market="TWSE",
            asset_type="stock",
            source="test",
            fetched_at=datetime(2026, 1, 1, tzinfo=ZoneInfo("UTC")),
            effective_date=date(2026, 1, 1),
        )

        response = self.client.get("/tw/2330/")

        self.assertIn("freshness", response.context)
        self.assertEqual(response.context["freshness"]["quote_freshness"], "stale")

    def test_view_context_contains_chart_data_json(self):
        Instrument.objects.create(
            symbol="2330",
            name_zh="台積電",
            market="TWSE",
            asset_type="stock",
            source="test",
            fetched_at=datetime(2026, 1, 1, tzinfo=ZoneInfo("UTC")),
            effective_date=date(2026, 1, 1),
        )

        response = self.client.get("/tw/2330/")

        self.assertIn("chart_data_json", response.context)

    def test_view_context_contains_all_expected_keys(self):
        Instrument.objects.create(
            symbol="2330",
            name_zh="台積電",
            market="TWSE",
            asset_type="stock",
            source="test",
            fetched_at=datetime(2026, 1, 1, tzinfo=ZoneInfo("UTC")),
            effective_date=date(2026, 1, 1),
        )

        response = self.client.get("/tw/2330/")

        expected_keys = [
            "instrument",
            "quote",
            "bars",
            "institutional_flows",
            "margin_short_balances",
            "indicators",
            "freshness",
            "chart_data_json",
        ]

        for key in expected_keys:
            self.assertIn(key, response.context, f"Context should contain '{key}'")

    def test_view_context_quote_is_none_without_snapshot(self):
        Instrument.objects.create(
            symbol="2330",
            name_zh="台積電",
            market="TWSE",
            asset_type="stock",
            source="test",
            fetched_at=datetime(2026, 1, 1, tzinfo=ZoneInfo("UTC")),
            effective_date=date(2026, 1, 1),
        )

        response = self.client.get("/tw/2330/")

        self.assertIsNone(response.context["quote"])

    def test_view_context_bars_is_empty_without_data(self):
        Instrument.objects.create(
            symbol="2330",
            name_zh="台積電",
            market="TWSE",
            asset_type="stock",
            source="test",
            fetched_at=datetime(2026, 1, 1, tzinfo=ZoneInfo("UTC")),
            effective_date=date(2026, 1, 1),
        )

        response = self.client.get("/tw/2330/")

        self.assertEqual(response.context["bars"], [])

    def test_view_context_contains_news_ai_preview_keys(self):
        instrument = Instrument.objects.create(
            symbol="2330",
            name_zh="台積電",
            market="TWSE",
            asset_type="stock",
            source="test",
            fetched_at=datetime(2026, 1, 1, tzinfo=ZoneInfo("UTC")),
            effective_date=date(2026, 1, 1),
        )
        article = NewsArticle.objects.create(
            instrument=instrument,
            title="TSMC expands advanced packaging capacity",
            url="https://example.com/tsmc-capacity",
            source="example.com",
            description="Capacity expansion update",
            api_source="brave",
        )
        summary = AISummary.objects.create(
            instrument=instrument,
            prompt="Summarize the latest developments",
            result="AI summary for TSMC.",
            model_name="mimo-v2-pro",
        )
        summary.news_articles.add(article)

        response = self.client.get("/tw/2330/")

        self.assertIn("recent_news_articles", response.context)
        self.assertIn("latest_ai_summary", response.context)
        self.assertEqual(len(response.context["recent_news_articles"]), 1)
        self.assertEqual(response.context["recent_news_articles"][0].title, article.title)
        self.assertEqual(response.context["latest_ai_summary"].id, summary.id)

    def test_view_renders_news_ai_preview_section_when_data_exists(self):
        instrument = Instrument.objects.create(
            symbol="2330",
            name_zh="台積電",
            market="TWSE",
            asset_type="stock",
            source="test",
            fetched_at=datetime(2026, 1, 1, tzinfo=ZoneInfo("UTC")),
            effective_date=date(2026, 1, 1),
        )
        article = NewsArticle.objects.create(
            instrument=instrument,
            title="TSMC raises CoWoS guidance",
            url="https://example.com/tsmc-cowos",
            source="example.com",
            description="Demand remains elevated for AI packaging.",
            api_source="brave",
        )
        summary = AISummary.objects.create(
            instrument=instrument,
            prompt="Summarize the latest developments",
            result="Demand for AI-related packaging remains strong.",
            model_name="mimo-v2-pro",
        )
        summary.news_articles.add(article)

        response = self.client.get("/tw/2330/")

        self.assertContains(response, "News &amp; AI")
        self.assertContains(response, "TSMC raises CoWoS guidance")
        self.assertContains(response, "Demand for AI-related packaging remains strong.")
        self.assertContains(response, 'href="/news/2330/"')

    def test_view_hides_news_ai_preview_section_when_no_data_exists(self):
        Instrument.objects.create(
            symbol="2330",
            name_zh="台積電",
            market="TWSE",
            asset_type="stock",
            source="test",
            fetched_at=datetime(2026, 1, 1, tzinfo=ZoneInfo("UTC")),
            effective_date=date(2026, 1, 1),
        )

        response = self.client.get("/tw/2330/")

        self.assertNotContains(response, "News &amp; AI")
        self.assertEqual(response.context["recent_news_articles"], [])
        self.assertIsNone(response.context["latest_ai_summary"])
