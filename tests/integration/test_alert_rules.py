import os
from datetime import date, datetime, timedelta
from decimal import Decimal
from io import StringIO
from unittest.mock import MagicMock, patch

import pytest
from django.core.management import call_command, CommandError
from django.test import TestCase
from django.utils import timezone
from zoneinfo import ZoneInfo

from apps.alerts.models import AlertRule, AlertRuleType, Watchlist
from apps.instruments.models import Instrument
from apps.market_data.models import DailyBar, QuoteSnapshot
from apps.tw_chip.models import InstitutionalFlow, MarginShortBalance


@pytest.mark.django_db
class TestCheckAlertRulesDryRun(TestCase):
    def setUp(self):
        self.instrument = Instrument.objects.create(
            symbol="2330",
            name_zh="台積電",
            market="TWSE",
            asset_type="stock",
            source="test",
            fetched_at=datetime(2026, 1, 1, tzinfo=ZoneInfo("UTC")),
            effective_date=date(2026, 1, 1),
        )
        self.watchlist = Watchlist.objects.create(name="My Watchlist")
        self.watchlist.instruments.add(self.instrument)

    def test_dry_run_prints_triggered_alerts(self):
        QuoteSnapshot.objects.create(
            instrument=self.instrument,
            last_price=Decimal("600.00"),
            source="test",
            fetched_at=timezone.now(),
            freshness_status="fresh",
        )

        AlertRule.objects.create(
            name="TSMC Price Alert",
            watchlist=self.watchlist,
            rule_type=AlertRuleType.PRICE_THRESHOLD,
            threshold_value=Decimal("500.00"),
            is_active=True,
        )

        out = StringIO()
        call_command(
            "check_alert_rules",
            dry_run=True,
            webhook_url="https://discord.com/api/webhooks/test",
            stdout=out,
        )

        output = out.getvalue()
        self.assertIn("[DRY RUN]", output)
        self.assertIn("TSMC Price Alert", output)
        self.assertIn("600", output)

    def test_dry_run_no_trigger_below_threshold(self):
        QuoteSnapshot.objects.create(
            instrument=self.instrument,
            last_price=Decimal("400.00"),
            source="test",
            fetched_at=timezone.now(),
            freshness_status="fresh",
        )

        AlertRule.objects.create(
            name="TSMC Price Alert",
            watchlist=self.watchlist,
            rule_type=AlertRuleType.PRICE_THRESHOLD,
            threshold_value=Decimal("500.00"),
            is_active=True,
        )

        out = StringIO()
        call_command(
            "check_alert_rules",
            dry_run=True,
            webhook_url="https://discord.com/api/webhooks/test",
            stdout=out,
        )

        output = out.getvalue()
        self.assertNotIn("[DRY RUN]", output)

    def test_dry_run_skips_inactive_rules(self):
        AlertRule.objects.create(
            name="Inactive Rule",
            watchlist=self.watchlist,
            rule_type=AlertRuleType.PRICE_THRESHOLD,
            threshold_value=Decimal("100.00"),
            is_active=False,
        )

        out = StringIO()
        call_command(
            "check_alert_rules",
            dry_run=True,
            webhook_url="https://discord.com/api/webhooks/test",
            stdout=out,
        )

        output = out.getvalue()
        self.assertIn("No active alert rules found", output)

    def test_missing_webhook_url_raises(self):
        AlertRule.objects.create(
            name="Test",
            watchlist=self.watchlist,
            rule_type=AlertRuleType.PRICE_THRESHOLD,
            threshold_value=Decimal("100.00"),
            is_active=True,
        )

        with self.assertRaises(CommandError):
            call_command("check_alert_rules", dry_run=True, webhook_url="")


@pytest.mark.django_db
class TestAlertRuleEvaluation(TestCase):
    def setUp(self):
        self.instrument = Instrument.objects.create(
            symbol="2330",
            name_zh="台積電",
            market="TWSE",
            asset_type="stock",
            source="test",
            fetched_at=datetime(2026, 1, 1, tzinfo=ZoneInfo("UTC")),
            effective_date=date(2026, 1, 1),
        )
        self.watchlist = Watchlist.objects.create(name="My Watchlist")
        self.watchlist.instruments.add(self.instrument)

    def test_price_change_rule_triggers_on_up_move(self):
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

        rule = AlertRule.objects.create(
            name="Price Change Alert",
            watchlist=self.watchlist,
            rule_type=AlertRuleType.PRICE_CHANGE,
            threshold_value=Decimal("2.0"),
            is_active=True,
        )

        out = StringIO()
        call_command(
            "check_alert_rules",
            dry_run=True,
            webhook_url="https://discord.com/api/webhooks/test",
            stdout=out,
        )

        output = out.getvalue()
        self.assertIn("[DRY RUN]", output)
        self.assertIn("up", output)

    def test_institutional_flow_rule_triggers_on_large_net(self):
        InstitutionalFlow.objects.create(
            instrument=self.instrument,
            trade_date=date(2026, 4, 9),
            foreign_buy_volume=5000000,
            foreign_sell_volume=1000000,
            foreign_net_volume=4000000,
            investment_trust_buy_volume=1000000,
            investment_trust_sell_volume=500000,
            investment_trust_net_volume=500000,
            dealer_buy_volume=500000,
            dealer_sell_volume=300000,
            dealer_net_volume=200000,
            three_institutions_net_volume=4700000,
            source="test",
            fetched_at=timezone.now(),
        )

        AlertRule.objects.create(
            name="Large Institutional Flow",
            watchlist=self.watchlist,
            rule_type=AlertRuleType.INSTITUTIONAL_FLOW,
            threshold_value=Decimal("1000000"),
            is_active=True,
        )

        out = StringIO()
        call_command(
            "check_alert_rules",
            dry_run=True,
            webhook_url="https://discord.com/api/webhooks/test",
            stdout=out,
        )

        output = out.getvalue()
        self.assertIn("[DRY RUN]", output)
        self.assertIn("4,700,000", output)


@pytest.mark.django_db
class TestAlertCooldown(TestCase):
    def setUp(self):
        self.instrument = Instrument.objects.create(
            symbol="2330",
            name_zh="台積電",
            market="TWSE",
            asset_type="stock",
            source="test",
            fetched_at=datetime(2026, 1, 1, tzinfo=ZoneInfo("UTC")),
            effective_date=date(2026, 1, 1),
        )
        self.watchlist = Watchlist.objects.create(name="My Watchlist")
        self.watchlist.instruments.add(self.instrument)

    @patch("apps.alerts.adapters.urlopen")
    def test_cooldown_prevents_duplicate_alerts(self, mock_urlopen):
        from apps.alerts.models import AlertDeliveryLog, AlertRule, AlertRuleType

        mock_response = MagicMock()
        mock_response.status = 204
        mock_urlopen.return_value.__enter__.return_value = mock_response

        QuoteSnapshot.objects.create(
            instrument=self.instrument,
            last_price=Decimal("600.00"),
            source="test",
            fetched_at=timezone.now(),
            freshness_status="fresh",
        )

        rule = AlertRule.objects.create(
            name="Price Alert",
            watchlist=self.watchlist,
            rule_type=AlertRuleType.PRICE_THRESHOLD,
            threshold_value=Decimal("500.00"),
            is_active=True,
            cooldown_minutes=60,
        )

        AlertDeliveryLog.objects.create(
            alert_rule=rule,
            instrument=self.instrument,
            message="Previous alert",
            webhook_url_hash="abc123",
            status="sent",
            delivered_at=timezone.now() - timedelta(minutes=30),
        )

        out = StringIO()
        call_command(
            "check_alert_rules",
            dry_run=False,
            webhook_url="https://discord.com/api/webhooks/test",
            stdout=out,
        )

        output = out.getvalue()
        self.assertIn("0 alerts", output)
