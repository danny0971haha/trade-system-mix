from __future__ import annotations

from datetime import timedelta
from decimal import Decimal
from typing import Any

from django.db.models import QuerySet
from django.utils import timezone

from apps.analysis.indicators import DailyClosePoint, calculate_rsi
from apps.instruments.models import Instrument
from apps.market_data.models import DailyBar, QuoteSnapshot
from apps.screening.models import ScreeningCondition, ScreeningField, ScreeningOperator, ScreeningResult, ScreeningRule


OPERATORS = {
    ScreeningOperator.GT: lambda field_value, threshold: field_value > threshold,
    ScreeningOperator.GTE: lambda field_value, threshold: field_value >= threshold,
    ScreeningOperator.LT: lambda field_value, threshold: field_value < threshold,
    ScreeningOperator.LTE: lambda field_value, threshold: field_value <= threshold,
    ScreeningOperator.EQ: lambda field_value, threshold: field_value == threshold,
    ScreeningOperator.NEQ: lambda field_value, threshold: field_value != threshold,
}


class ScreeningService:
    def run_screen(self, rule_id: int, *, save_results: bool = True) -> list[dict[str, Any]]:
        rule = ScreeningRule.objects.get(id=rule_id, is_active=True)
        conditions = list(rule.conditions.all())

        if not conditions:
            return []

        instruments = self._get_instruments(rule.market)
        matched = []

        for instrument in instruments:
            matches, values = self._evaluate_conditions(instrument, conditions)
            if matches:
                matched.append({
                    "instrument": instrument,
                    "matched_values": values,
                })

        if save_results:
            self._save_results(rule, matched)

        return matched

    def _get_instruments(self, market: str) -> QuerySet[Instrument]:
        if market == "ALL":
            return Instrument.objects.all()
        return Instrument.objects.filter(market=market)

    def _evaluate_conditions(
        self,
        instrument: Instrument,
        conditions: list[ScreeningCondition],
    ) -> tuple[bool, dict[str, Any]]:
        matched_values = {}

        for condition in conditions:
            field_value = self._get_field_value(instrument, condition.field)
            if field_value is None:
                return False, {}

            threshold = condition.value
            operator_fn = OPERATORS.get(condition.operator)
            if not operator_fn:
                return False, {}

            if not operator_fn(field_value, threshold):
                return False, {}

            matched_values[condition.field] = float(field_value)

        return True, matched_values

    def _get_field_value(self, instrument: Instrument, field: str) -> Decimal | None:
        if field == ScreeningField.PE_RATIO:
            return self._get_fundamental_field(instrument, "pe_ratio")
        elif field == ScreeningField.PB_RATIO:
            return self._get_fundamental_field(instrument, "pb_ratio")
        elif field == ScreeningField.DIVIDEND_YIELD:
            return self._get_fundamental_field(instrument, "dividend_yield")
        elif field == ScreeningField.LAST_PRICE:
            return self._get_last_price(instrument)
        elif field == ScreeningField.PRICE_CHANGE_1D:
            return self._get_price_change_1d(instrument)
        elif field == ScreeningField.VOLUME:
            return self._get_volume(instrument)
        elif field == ScreeningField.RSI_14:
            return self._get_rsi(instrument)
        elif field == ScreeningField.SMA_20:
            return self._get_sma(instrument, 20)
        elif field == ScreeningField.SMA_60:
            return self._get_sma(instrument, 60)
        return None

    def _get_fundamental_field(self, instrument: Instrument, field: str) -> Decimal | None:
        latest = instrument.fundamental_reports.order_by("-report_date").first()
        if not latest:
            return None
        return getattr(latest, field, None)

    def _get_last_price(self, instrument: Instrument) -> Decimal | None:
        quote = QuoteSnapshot.objects.filter(instrument=instrument).order_by("-fetched_at").first()
        return quote.last_price if quote else None

    def _get_price_change_1d(self, instrument: Instrument) -> Decimal | None:
        bars = list(DailyBar.objects.filter(instrument=instrument).order_by("-trade_date")[:2])
        if len(bars) < 2:
            return None
        current = bars[0].close_price
        previous = bars[1].close_price
        if previous == 0:
            return None
        return ((current - previous) / previous) * Decimal("100")

    def _get_volume(self, instrument: Instrument) -> Decimal | None:
        quote = QuoteSnapshot.objects.filter(instrument=instrument).order_by("-fetched_at").first()
        if quote and quote.volume is not None:
            return Decimal(str(quote.volume))
        return None

    def _get_rsi(self, instrument: Instrument) -> Decimal | None:
        bars = list(
            DailyBar.objects.filter(instrument=instrument)
            .order_by("-trade_date")[:60]
        )
        if len(bars) < 15:
            return None

        bars_asc = list(reversed(bars))
        daily_close_points = [
            DailyClosePoint(trade_date=bar.trade_date, adjusted_close=bar.close_price)
            for bar in bars_asc
        ]

        rsi_series = calculate_rsi(daily_close_points, period=14)
        last_point = rsi_series.points[-1]
        return last_point.value

    def _get_sma(self, instrument: Instrument, period: int) -> Decimal | None:
        bars = list(
            DailyBar.objects.filter(instrument=instrument)
            .order_by("-trade_date")[:period]
        )
        if len(bars) < period:
            return None

        total = sum(bar.close_price for bar in bars)
        return total / Decimal(str(period))

    def _save_results(self, rule: ScreeningRule, matched: list[dict[str, Any]]) -> None:
        matched_instrument_ids = {item["instrument"].id for item in matched}

        ScreeningResult.objects.filter(rule=rule).exclude(
            instrument_id__in=matched_instrument_ids
        ).delete()

        for item in matched:
            ScreeningResult.objects.update_or_create(
                rule=rule,
                instrument=item["instrument"],
                defaults={"matched_values": item["matched_values"]},
            )
