import logging
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from apps.alerts.adapters import DiscordWebhookAdapter
from apps.alerts.models import AlertDeliveryLog, AlertRule, AlertRuleType, Watchlist
from apps.instruments.models import Instrument
from apps.market_data.models import QuoteSnapshot
from apps.tw_chip.models import InstitutionalFlow, MarginShortBalance

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Evaluates active alert rules against current market data and sends Discord notifications."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Print what would be sent without making actual Discord requests.",
        )
        parser.add_argument(
            "--webhook-url",
            type=str,
            default="",
            help="Discord webhook URL to use for all alerts (overrides env).",
        )
        parser.add_argument(
            "--rule-ids",
            type=int,
            nargs="*",
            help="Limit evaluation to specific alert rule IDs.",
        )

    def handle(self, *args: Any, **options: Any) -> str | None:
        dry_run = options["dry_run"]
        webhook_url = options["webhook_url"]
        rule_ids = options["rule_ids"]

        if not webhook_url:
            import os
            webhook_url = os.getenv("DISCORD_WEBHOOK_URL", "")

        if not webhook_url:
            raise CommandError(
                "No Discord webhook URL provided. Use --webhook-url or set DISCORD_WEBHOOK_URL."
            )

        rules = AlertRule.objects.filter(is_active=True)
        if rule_ids:
            rules = rules.filter(id__in=rule_ids)

        if not rules.exists():
            self.stdout.write("No active alert rules found.")
            return

        adapter = DiscordWebhookAdapter()
        now = timezone.now()
        sent_count = 0

        for rule in rules:
            instruments = rule.watchlist.instruments.all()
            for instrument in instruments:
                triggered, trigger_message = self._evaluate_rule(rule, instrument, now)
                if not triggered:
                    continue

                message = self._format_message(rule, instrument, trigger_message)

                if dry_run:
                    self.stdout.write(f"[DRY RUN] Would send: {message}")
                    sent_count += 1
                    continue

                success, error = adapter.send(webhook_url, message)
                webhook_hash = DiscordWebhookAdapter.hash_webhook_url(webhook_url)

                AlertDeliveryLog.objects.create(
                    alert_rule=rule,
                    instrument=instrument,
                    message=message,
                    webhook_url_hash=webhook_hash,
                    status="sent" if success else "failed",
                    error_message=error,
                )

                if success:
                    sent_count += 1
                    self.stdout.write(self.style.SUCCESS(f"Sent alert for {instrument}"))
                else:
                    self.stdout.write(
                        self.style.WARNING(f"Failed to send alert for {instrument}: {error}")
                    )

        self.stdout.write(f"Processed {rules.count()} rules, sent {sent_count} alerts.")

    def _evaluate_rule(
        self, rule: AlertRule, instrument: Instrument, now: datetime
    ) -> tuple[bool, str]:
        cooldown_cutoff = now - timedelta(minutes=rule.cooldown_minutes)
        recent_log = AlertDeliveryLog.objects.filter(
            alert_rule=rule,
            instrument=instrument,
            delivered_at__gte=cooldown_cutoff,
        ).exists()

        if recent_log:
            return False, ""

        if rule.rule_type == AlertRuleType.PRICE_THRESHOLD:
            return self._check_price_threshold(rule, instrument)
        elif rule.rule_type == AlertRuleType.PRICE_CHANGE:
            return self._check_price_change(rule, instrument)
        elif rule.rule_type == AlertRuleType.INSTITUTIONAL_FLOW:
            return self._check_institutional_flow(rule, instrument)
        elif rule.rule_type == AlertRuleType.MARGIN_SHORT:
            return self._check_margin_short(rule, instrument)

        return False, ""

    def _check_price_threshold(self, rule: AlertRule, instrument: Instrument) -> tuple[bool, str]:
        quote = (
            QuoteSnapshot.objects.filter(instrument=instrument)
            .order_by("-fetched_at")
            .first()
        )
        if not quote or quote.last_price is None:
            return False, ""

        if quote.last_price >= rule.threshold_value:
            return True, f"Price {quote.last_price} >= threshold {rule.threshold_value}"

        return False, ""

    def _check_price_change(self, rule: AlertRule, instrument: Instrument) -> tuple[bool, str]:
        bars = list(
            instrument.daily_bars.order_by("-trade_date")[:2]
        )
        if len(bars) < 2:
            return False, ""

        current = bars[0].close_price
        previous = bars[1].close_price
        if previous == 0:
            return False, ""

        pct_change = ((current - previous) / previous) * Decimal("100")
        if abs(pct_change) >= rule.threshold_value:
            direction = "up" if pct_change > 0 else "down"
            return True, f"Price {direction} {abs(pct_change):.2f}% (threshold {rule.threshold_value}%)"

        return False, ""

    def _check_institutional_flow(
        self, rule: AlertRule, instrument: Instrument
    ) -> tuple[bool, str]:
        flow = (
            InstitutionalFlow.objects.filter(instrument=instrument)
            .order_by("-trade_date")
            .first()
        )
        if not flow:
            return False, ""

        net = flow.three_institutions_net_volume
        if abs(net) >= rule.threshold_value:
            direction = "buy" if net > 0 else "sell"
            return True, f"3-institution net {direction} {abs(net):,} shares"

        return False, ""

    def _check_margin_short(self, rule: AlertRule, instrument: Instrument) -> tuple[bool, str]:
        balances = list(
            MarginShortBalance.objects.filter(instrument=instrument)
            .order_by("-trade_date")[:2]
        )
        if len(balances) < 2:
            return False, ""

        current = balances[0]
        previous = balances[1]

        margin_change = current.margin_balance - previous.margin_balance
        short_change = current.short_balance - previous.short_balance

        if abs(margin_change) >= rule.threshold_value:
            direction = "increased" if margin_change > 0 else "decreased"
            return True, f"Margin balance {direction} by {abs(margin_change):,}"

        if abs(short_change) >= rule.threshold_value:
            direction = "increased" if short_change > 0 else "decreased"
            return True, f"Short balance {direction} by {abs(short_change):,}"

        return False, ""

    def _format_message(self, rule: AlertRule, instrument: Instrument, trigger_message: str) -> str:
        return (
            f"🔔 **{rule.name}**\n"
            f"**{instrument.market}:{instrument.symbol}** {instrument.name_zh}\n"
            f"{trigger_message}"
        )
