from datetime import date, datetime
from decimal import Decimal
from unittest.mock import MagicMock, patch

from django.test import TestCase
from zoneinfo import ZoneInfo

from apps.instruments.models import Instrument
from apps.us_symbol.services import UsSymbolDetailService


class TestUsSymbolDetailService(TestCase):
    def setUp(self):
        self.service = UsSymbolDetailService()

    def test_get_detail_raises_for_unknown_symbol(self):
        with self.assertRaises(Instrument.DoesNotExist):
            self.service.get_detail("AAPL")

    def test_get_detail_raises_for_taiwan_symbol(self):
        Instrument.objects.create(
            symbol="2330",
            name_zh="台積電",
            market="TWSE",
            asset_type="stock",
            source="test",
            fetched_at=datetime(2026, 1, 1, tzinfo=ZoneInfo("UTC")),
            effective_date=date(2026, 1, 1),
        )
        with self.assertRaises(Instrument.DoesNotExist):
            self.service.get_detail("2330")

    def test_get_detail_returns_correct_structure(self):
        Instrument.objects.create(
            symbol="AAPL",
            name_zh="Apple Inc.",
            market="NASDAQ",
            asset_type="stock",
            source="test",
            fetched_at=datetime(2026, 1, 1, tzinfo=ZoneInfo("UTC")),
            effective_date=date(2026, 1, 1),
        )

        result = self.service.get_detail("AAPL")

        self.assertIn("instrument", result)
        self.assertIn("quote", result)
        self.assertIn("bars", result)
        self.assertIn("indicators", result)
        self.assertIn("freshness", result)
        self.assertNotIn("institutional_flows", result)
        self.assertNotIn("margin_short_balances", result)

    def test_get_detail_handles_missing_snapshot(self):
        Instrument.objects.create(
            symbol="AAPL",
            name_zh="Apple Inc.",
            market="NASDAQ",
            asset_type="stock",
            source="test",
            fetched_at=datetime(2026, 1, 1, tzinfo=ZoneInfo("UTC")),
            effective_date=date(2026, 1, 1),
        )

        result = self.service.get_detail("AAPL")

        self.assertIsNone(result["quote"])
        self.assertEqual(result["freshness"]["quote_freshness"], "stale")

    def test_get_detail_handles_missing_bars(self):
        Instrument.objects.create(
            symbol="AAPL",
            name_zh="Apple Inc.",
            market="NASDAQ",
            asset_type="stock",
            source="test",
            fetched_at=datetime(2026, 1, 1, tzinfo=ZoneInfo("UTC")),
            effective_date=date(2026, 1, 1),
        )

        result = self.service.get_detail("AAPL")

        self.assertEqual(result["bars"], [])
        self.assertEqual(result["freshness"]["bars_count"], 0)
        self.assertIsNone(result["freshness"]["latest_bar_date"])

    def test_get_detail_case_insensitive_symbol(self):
        Instrument.objects.create(
            symbol="AAPL",
            name_zh="Apple Inc.",
            market="NASDAQ",
            asset_type="stock",
            source="test",
            fetched_at=datetime(2026, 1, 1, tzinfo=ZoneInfo("UTC")),
            effective_date=date(2026, 1, 1),
        )

        result = self.service.get_detail("aapl")

        self.assertEqual(result["instrument"].symbol, "AAPL")
