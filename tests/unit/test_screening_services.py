from datetime import date, datetime
from decimal import Decimal

import pytest
from django.test import TestCase
from django.utils import timezone
from zoneinfo import ZoneInfo

from apps.fundamentals.models import FundamentalReport
from apps.instruments.models import Instrument
from apps.market_data.models import DailyBar, QuoteSnapshot
from apps.screening.models import ScreeningCondition, ScreeningField, ScreeningOperator, ScreeningResult, ScreeningRule
from apps.screening.services import ScreeningService


@pytest.mark.django_db
class TestScreeningServiceRunScreen(TestCase):
    def setUp(self):
        self.service = ScreeningService()
        self.instrument = Instrument.objects.create(
            symbol="2330",
            name_zh="台積電",
            market="TWSE",
            asset_type="stock",
            source="test",
            fetched_at=datetime(2026, 1, 1, tzinfo=ZoneInfo("UTC")),
            effective_date=date(2026, 1, 1),
        )

    def test_run_screen_returns_empty_for_no_conditions(self):
        rule = ScreeningRule.objects.create(name="Empty Rule", market="TWSE")

        result = self.service.run_screen(rule.id)

        self.assertEqual(result, [])

    def test_run_screen_matches_pe_ratio(self):
        FundamentalReport.objects.create(
            instrument=self.instrument,
            report_date=date(2026, 3, 31),
            period_type="Q",
            statement_type="income",
            pe_ratio=Decimal("15.5"),
            source="test",
            fetched_at=timezone.now(),
        )

        rule = ScreeningRule.objects.create(name="PE < 20", market="TWSE")
        ScreeningCondition.objects.create(
            rule=rule,
            field=ScreeningField.PE_RATIO,
            operator=ScreeningOperator.LT,
            value=Decimal("20"),
        )

        result = self.service.run_screen(rule.id, save_results=False)

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["instrument"], self.instrument)

    def test_run_screen_excludes_non_matching(self):
        FundamentalReport.objects.create(
            instrument=self.instrument,
            report_date=date(2026, 3, 31),
            period_type="Q",
            statement_type="income",
            pe_ratio=Decimal("25.5"),
            source="test",
            fetched_at=timezone.now(),
        )

        rule = ScreeningRule.objects.create(name="PE < 20", market="TWSE")
        ScreeningCondition.objects.create(
            rule=rule,
            field=ScreeningField.PE_RATIO,
            operator=ScreeningOperator.LT,
            value=Decimal("20"),
        )

        result = self.service.run_screen(rule.id, save_results=False)

        self.assertEqual(len(result), 0)

    def test_run_screen_matches_price(self):
        QuoteSnapshot.objects.create(
            instrument=self.instrument,
            last_price=Decimal("600.00"),
            source="test",
            fetched_at=timezone.now(),
            freshness_status="fresh",
        )

        rule = ScreeningRule.objects.create(name="Price > 500", market="TWSE")
        ScreeningCondition.objects.create(
            rule=rule,
            field=ScreeningField.LAST_PRICE,
            operator=ScreeningOperator.GT,
            value=Decimal("500"),
        )

        result = self.service.run_screen(rule.id, save_results=False)

        self.assertEqual(len(result), 1)

    def test_run_screen_matches_price_change(self):
        DailyBar.objects.create(
            instrument=self.instrument,
            trade_date=date(2026, 4, 8),
            open_price=Decimal("580"),
            high_price=Decimal("590"),
            low_price=Decimal("575"),
            close_price=Decimal("585"),
            volume=1000000,
            turnover_value=585000000,
            source="test",
            fetched_at=timezone.now(),
        )
        DailyBar.objects.create(
            instrument=self.instrument,
            trade_date=date(2026, 4, 9),
            open_price=Decimal("590"),
            high_price=Decimal("610"),
            low_price=Decimal("588"),
            close_price=Decimal("605"),
            volume=1000000,
            turnover_value=605000000,
            source="test",
            fetched_at=timezone.now(),
        )

        rule = ScreeningRule.objects.create(name="Price up > 2%", market="TWSE")
        ScreeningCondition.objects.create(
            rule=rule,
            field=ScreeningField.PRICE_CHANGE_1D,
            operator=ScreeningOperator.GT,
            value=Decimal("2"),
        )

        result = self.service.run_screen(rule.id, save_results=False)

        self.assertEqual(len(result), 1)

    def test_run_screen_multiple_conditions(self):
        QuoteSnapshot.objects.create(
            instrument=self.instrument,
            last_price=Decimal("600.00"),
            volume=5000000,
            source="test",
            fetched_at=timezone.now(),
            freshness_status="fresh",
        )
        FundamentalReport.objects.create(
            instrument=self.instrument,
            report_date=date(2026, 3, 31),
            period_type="Q",
            statement_type="income",
            pe_ratio=Decimal("15.5"),
            dividend_yield=Decimal("3.0"),
            source="test",
            fetched_at=timezone.now(),
        )

        rule = ScreeningRule.objects.create(name="Multi Condition", market="TWSE")
        ScreeningCondition.objects.create(
            rule=rule,
            field=ScreeningField.LAST_PRICE,
            operator=ScreeningOperator.GT,
            value=Decimal("500"),
        )
        ScreeningCondition.objects.create(
            rule=rule,
            field=ScreeningField.PE_RATIO,
            operator=ScreeningOperator.LT,
            value=Decimal("20"),
        )
        ScreeningCondition.objects.create(
            rule=rule,
            field=ScreeningField.DIVIDEND_YIELD,
            operator=ScreeningOperator.GTE,
            value=Decimal("2"),
        )

        result = self.service.run_screen(rule.id, save_results=False)

        self.assertEqual(len(result), 1)

    def test_run_screen_saves_results(self):
        QuoteSnapshot.objects.create(
            instrument=self.instrument,
            last_price=Decimal("600.00"),
            source="test",
            fetched_at=timezone.now(),
            freshness_status="fresh",
        )

        rule = ScreeningRule.objects.create(name="Save Test", market="TWSE")
        ScreeningCondition.objects.create(
            rule=rule,
            field=ScreeningField.LAST_PRICE,
            operator=ScreeningOperator.GT,
            value=Decimal("500"),
        )

        self.service.run_screen(rule.id, save_results=True)

        self.assertTrue(ScreeningResult.objects.filter(rule=rule, instrument=self.instrument).exists())

    def test_run_screen_all_markets(self):
        us_instrument = Instrument.objects.create(
            symbol="AAPL",
            name_zh="Apple Inc.",
            market="NASDAQ",
            asset_type="stock",
            source="test",
            fetched_at=datetime(2026, 1, 1, tzinfo=ZoneInfo("UTC")),
            effective_date=date(2026, 1, 1),
        )
        QuoteSnapshot.objects.create(
            instrument=self.instrument,
            last_price=Decimal("600.00"),
            source="test",
            fetched_at=timezone.now(),
            freshness_status="fresh",
        )
        QuoteSnapshot.objects.create(
            instrument=us_instrument,
            last_price=Decimal("175.00"),
            source="test",
            fetched_at=timezone.now(),
            freshness_status="fresh",
        )

        rule = ScreeningRule.objects.create(name="All Markets", market="ALL")
        ScreeningCondition.objects.create(
            rule=rule,
            field=ScreeningField.LAST_PRICE,
            operator=ScreeningOperator.GT,
            value=Decimal("100"),
        )

        result = self.service.run_screen(rule.id, save_results=False)

        self.assertEqual(len(result), 2)


@pytest.mark.django_db
class TestScreeningServiceFieldValues(TestCase):
    def setUp(self):
        self.service = ScreeningService()
        self.instrument = Instrument.objects.create(
            symbol="2330",
            name_zh="台積電",
            market="TWSE",
            asset_type="stock",
            source="test",
            fetched_at=datetime(2026, 1, 1, tzinfo=ZoneInfo("UTC")),
            effective_date=date(2026, 1, 1),
        )

    def test_get_field_value_missing_data_returns_none(self):
        result = self.service._get_field_value(self.instrument, ScreeningField.PE_RATIO)
        self.assertIsNone(result)

    def test_get_field_value_pe_ratio(self):
        FundamentalReport.objects.create(
            instrument=self.instrument,
            report_date=date(2026, 3, 31),
            period_type="Q",
            statement_type="income",
            pe_ratio=Decimal("15.5"),
            source="test",
            fetched_at=timezone.now(),
        )

        result = self.service._get_field_value(self.instrument, ScreeningField.PE_RATIO)

        self.assertEqual(result, Decimal("15.5"))

    def test_get_field_value_last_price(self):
        QuoteSnapshot.objects.create(
            instrument=self.instrument,
            last_price=Decimal("600.00"),
            source="test",
            fetched_at=timezone.now(),
            freshness_status="fresh",
        )

        result = self.service._get_field_value(self.instrument, ScreeningField.LAST_PRICE)

        self.assertEqual(result, Decimal("600.00"))

    def test_get_field_value_volume(self):
        QuoteSnapshot.objects.create(
            instrument=self.instrument,
            volume=5000000,
            source="test",
            fetched_at=timezone.now(),
            freshness_status="fresh",
        )

        result = self.service._get_field_value(self.instrument, ScreeningField.VOLUME)

        self.assertEqual(result, Decimal("5000000"))

    def test_get_field_value_sma_insufficient_data(self):
        DailyBar.objects.create(
            instrument=self.instrument,
            trade_date=date(2026, 4, 9),
            open_price=Decimal("600"),
            high_price=Decimal("610"),
            low_price=Decimal("590"),
            close_price=Decimal("605"),
            volume=1000000,
            turnover_value=605000000,
            source="test",
            fetched_at=timezone.now(),
        )

        result = self.service._get_field_value(self.instrument, ScreeningField.SMA_20)

        self.assertIsNone(result)
