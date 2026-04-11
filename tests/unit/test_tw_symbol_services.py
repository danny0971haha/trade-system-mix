from datetime import date, datetime, time
from decimal import Decimal
from unittest.mock import MagicMock, patch

import pytest
from django.test import TestCase

from apps.instruments.models import Instrument, InstrumentAssetType, InstrumentMarket
from apps.tw_symbol.services import SymbolDetailService


@pytest.mark.django_db
class TestSymbolDetailServiceGetDetail(TestCase):
    def setUp(self):
        self.service = SymbolDetailService()

    def test_get_detail_raises_for_unknown_symbol(self):
        with self.assertRaises(Instrument.DoesNotExist):
            self.service.get_detail("XXXX")

    def test_get_detail_raises_for_non_taiwan_symbol(self):
        Instrument.objects.create(
            symbol="AAPL",
            name_zh="Apple",
            market="NYSE",
            asset_type="stock",
            source="test",
            fetched_at=datetime(2026, 1, 1, tzinfo=__import__("zoneinfo").ZoneInfo("UTC")),
            effective_date=date(2026, 1, 1),
        )
        with self.assertRaises(Instrument.DoesNotExist):
            self.service.get_detail("AAPL")

    def test_get_detail_returns_correct_structure(self):
        instrument = Instrument.objects.create(
            symbol="2330",
            name_zh="台積電",
            market="TWSE",
            asset_type="stock",
            source="test",
            fetched_at=datetime(2026, 1, 1, tzinfo=__import__("zoneinfo").ZoneInfo("UTC")),
            effective_date=date(2026, 1, 1),
        )

        result = self.service.get_detail("2330")

        self.assertIn("instrument", result)
        self.assertIn("quote", result)
        self.assertIn("bars", result)
        self.assertIn("institutional_flows", result)
        self.assertIn("margin_short_balances", result)
        self.assertIn("indicators", result)
        self.assertIn("freshness", result)
        self.assertEqual(result["instrument"], instrument)

    def test_get_detail_handles_missing_snapshot(self):
        Instrument.objects.create(
            symbol="2330",
            name_zh="台積電",
            market="TWSE",
            asset_type="stock",
            source="test",
            fetched_at=datetime(2026, 1, 1, tzinfo=__import__("zoneinfo").ZoneInfo("UTC")),
            effective_date=date(2026, 1, 1),
        )

        result = self.service.get_detail("2330")

        self.assertIsNone(result["quote"])
        self.assertEqual(result["freshness"]["quote_freshness"], "stale")
        self.assertIsNone(result["freshness"]["quote_fetched_at"])

    def test_get_detail_handles_missing_bars(self):
        instrument = Instrument.objects.create(
            symbol="2330",
            name_zh="台積電",
            market="TWSE",
            asset_type="stock",
            source="test",
            fetched_at=datetime(2026, 1, 1, tzinfo=__import__("zoneinfo").ZoneInfo("UTC")),
            effective_date=date(2026, 1, 1),
        )

        from apps.market_data.models import QuoteSnapshot

        QuoteSnapshot.objects.create(
            instrument=instrument,
            last_price=Decimal("600.00"),
            source="test",
            fetched_at=datetime(2026, 4, 10, 14, 0, tzinfo=__import__("zoneinfo").ZoneInfo("UTC")),
            freshness_status="fresh",
        )

        result = self.service.get_detail("2330")

        self.assertEqual(result["bars"], [])
        self.assertEqual(result["freshness"]["bars_count"], 0)
        self.assertIsNone(result["freshness"]["latest_bar_date"])

    def test_get_detail_handles_missing_chip_data(self):
        instrument = Instrument.objects.create(
            symbol="2330",
            name_zh="台積電",
            market="TWSE",
            asset_type="stock",
            source="test",
            fetched_at=datetime(2026, 1, 1, tzinfo=__import__("zoneinfo").ZoneInfo("UTC")),
            effective_date=date(2026, 1, 1),
        )

        result = self.service.get_detail("2330")

        self.assertEqual(result["institutional_flows"], [])
        self.assertEqual(result["margin_short_balances"], [])
        self.assertIsNone(result["freshness"]["chip_latest_date"])

    def test_get_detail_computes_indicators_with_bars(self):
        from apps.market_data.models import DailyBar

        instrument = Instrument.objects.create(
            symbol="2330",
            name_zh="台積電",
            market="TWSE",
            asset_type="stock",
            source="test",
            fetched_at=datetime(2026, 1, 1, tzinfo=__import__("zoneinfo").ZoneInfo("UTC")),
            effective_date=date(2026, 1, 1),
        )

        for day_offset in range(70):
            DailyBar.objects.create(
                instrument=instrument,
                trade_date=date(2026, 1, 1) + __import__("datetime").timedelta(days=day_offset),
                open_price=Decimal("600"),
                high_price=Decimal("610"),
                low_price=Decimal("590"),
                close_price=Decimal("605"),
                volume=1000000,
                turnover_value=605000000,
                source="test",
                fetched_at=datetime(2026, 1, 1, tzinfo=__import__("zoneinfo").ZoneInfo("UTC")),
            )

        result = self.service.get_detail("2330")

        self.assertIsNotNone(result["indicators"]["sma20"])
        self.assertIsNotNone(result["indicators"]["sma60"])
        self.assertIsNotNone(result["indicators"]["ema12"])
        self.assertIsNotNone(result["indicators"]["ema26"])
        self.assertIsNotNone(result["indicators"]["rsi14"])
        self.assertIsNotNone(result["indicators"]["macd"])

    def test_get_detail_indicators_none_when_no_bars(self):
        Instrument.objects.create(
            symbol="2330",
            name_zh="台積電",
            market="TWSE",
            asset_type="stock",
            source="test",
            fetched_at=datetime(2026, 1, 1, tzinfo=__import__("zoneinfo").ZoneInfo("UTC")),
            effective_date=date(2026, 1, 1),
        )

        result = self.service.get_detail("2330")

        self.assertIsNone(result["indicators"]["sma20"])
        self.assertIsNone(result["indicators"]["sma60"])
        self.assertIsNone(result["indicators"]["ema12"])
        self.assertIsNone(result["indicators"]["ema26"])
        self.assertIsNone(result["indicators"]["rsi14"])
        self.assertIsNone(result["indicators"]["macd"])


class TestSymbolDetailServiceFreshness(TestCase):
    def setUp(self):
        self.service = SymbolDetailService()

    def test_freshness_quote_freshness_from_snapshot(self):
        mock_quote = MagicMock()
        mock_quote.freshness_status = "fresh"
        mock_quote.fetched_at = datetime(2026, 4, 10, 14, 0, tzinfo=__import__("zoneinfo").ZoneInfo("UTC"))

        result = self.service._build_freshness(
            quote=mock_quote, bars=[], institutional_flows=[], margin_short_balances=[]
        )

        self.assertEqual(result["quote_freshness"], "fresh")
        self.assertEqual(result["quote_fetched_at"], "2026-04-10T14:00:00+00:00")

    def test_freshness_quote_stale_when_no_snapshot(self):
        result = self.service._build_freshness(
            quote=None, bars=[], institutional_flows=[], margin_short_balances=[]
        )

        self.assertEqual(result["quote_freshness"], "stale")
        self.assertIsNone(result["quote_fetched_at"])

    def test_freshness_chip_latest_date_from_flows(self):
        mock_flow = MagicMock()
        mock_flow.trade_date = date(2026, 4, 9)
        mock_msb = MagicMock()
        mock_msb.trade_date = date(2026, 4, 8)

        result = self.service._build_freshness(
            quote=None, bars=[], institutional_flows=[mock_flow], margin_short_balances=[mock_msb]
        )

        self.assertEqual(result["chip_latest_date"], "2026-04-09")
