from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal
from typing import Any

from django.utils import timezone

from apps.analysis.indicators import (
    DailyClosePoint,
    MacdSeries,
    calculate_ema,
    calculate_macd,
    calculate_rsi,
    calculate_sma,
)
from apps.instruments.models import Instrument
from apps.market_data.models import DailyBar, QuoteSnapshot
from apps.tw_chip.models import InstitutionalFlow, MarginShortBalance


class SymbolDetailService:
    def get_detail(self, symbol: str) -> dict[str, Any]:
        instrument = Instrument.objects.get(symbol=symbol, market__in=["TWSE", "TPEX"])

        quote = self._get_quote(instrument)
        bars = self._get_daily_bars(instrument)
        institutional_flows = self._get_institutional_flows(instrument)
        margin_short_balances = self._get_margin_short_balances(instrument)
        indicators = self._compute_indicators(bars)
        freshness = self._build_freshness(
            quote=quote,
            bars=bars,
            institutional_flows=institutional_flows,
            margin_short_balances=margin_short_balances,
        )

        return {
            "instrument": instrument,
            "quote": quote,
            "bars": bars,
            "institutional_flows": institutional_flows,
            "margin_short_balances": margin_short_balances,
            "indicators": indicators,
            "freshness": freshness,
        }

    def _get_quote(self, instrument: Instrument) -> QuoteSnapshot | None:
        return (
            QuoteSnapshot.objects.filter(instrument=instrument)
            .order_by("-fetched_at")
            .first()
        )

    def _get_daily_bars(self, instrument: Instrument) -> list[DailyBar]:
        three_years_ago = timezone.now().date() - timedelta(days=3 * 365)
        return list(
            DailyBar.objects.filter(instrument=instrument, trade_date__gte=three_years_ago)
            .order_by("trade_date")
        )

    def _get_institutional_flows(self, instrument: Instrument) -> list[InstitutionalFlow]:
        return list(
            InstitutionalFlow.objects.filter(instrument=instrument)
            .order_by("-trade_date")[:30]
        )

    def _get_margin_short_balances(self, instrument: Instrument) -> list[MarginShortBalance]:
        return list(
            MarginShortBalance.objects.filter(instrument=instrument)
            .order_by("-trade_date")[:30]
        )

    def _compute_indicators(self, bars: list[DailyBar]) -> dict[str, Any]:
        if not bars:
            return {
                "sma20": None,
                "sma60": None,
                "ema12": None,
                "ema26": None,
                "rsi14": None,
                "macd": None,
            }

        daily_close_points = [
            DailyClosePoint(
                trade_date=bar.trade_date,
                adjusted_close=bar.close_price,
            )
            for bar in bars
        ]

        return {
            "sma20": calculate_sma(daily_close_points, period=20),
            "sma60": calculate_sma(daily_close_points, period=60),
            "ema12": calculate_ema(daily_close_points, period=12),
            "ema26": calculate_ema(daily_close_points, period=26),
            "rsi14": calculate_rsi(daily_close_points, period=14),
            "macd": calculate_macd(daily_close_points),
        }

    def _build_freshness(
        self,
        *,
        quote: QuoteSnapshot | None,
        bars: list[DailyBar],
        institutional_flows: list[InstitutionalFlow],
        margin_short_balances: list[MarginShortBalance],
    ) -> dict[str, Any]:
        quote_freshness = quote.freshness_status if quote else "stale"
        quote_fetched_at = quote.fetched_at.isoformat() if quote else None
        bars_count = len(bars)
        latest_bar_date = bars[-1].trade_date.isoformat() if bars else None
        chip_dates = []
        if institutional_flows:
            chip_dates.append(institutional_flows[0].trade_date)
        if margin_short_balances:
            chip_dates.append(margin_short_balances[0].trade_date)
        chip_latest_date = max(chip_dates).isoformat() if chip_dates else None

        return {
            "quote_freshness": quote_freshness,
            "quote_fetched_at": quote_fetched_at,
            "bars_count": bars_count,
            "latest_bar_date": latest_bar_date,
            "chip_latest_date": chip_latest_date,
        }
