from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time
from decimal import Decimal
import json
from typing import Any, Callable
from urllib.request import urlopen

from django.utils import timezone

from apps.instruments.models import InstrumentMarket
from apps.market_data.utils import (
    NormalizedDailyBarRecord,
    NormalizedQuoteSnapshotRecord,
    classify_tw_snapshot_freshness,
)


YAHOO_CHART_URL = "https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"


def fetch_json(url: str) -> dict[str, Any]:
    request = __import__("urllib.request").request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0"},
    )
    with urlopen(request, timeout=30) as response:
        return json.load(response)


def derive_market(symbol: str) -> str:
    if symbol.endswith(".TO"):
        return InstrumentMarket.NYSE
    if "." in symbol:
        suffix = symbol.split(".")[-1].upper()
        if suffix == "L":
            return InstrumentMarket.NYSE
    return InstrumentMarket.NASDAQ


def derive_asset_type(symbol: str) -> str:
    common_etfs = {
        "SPY", "QQQ", "VTI", "VOO", "IVV", "IWM", "EFA", "VWO", "BND", "TLT",
        "GLD", "SLV", "XLF", "XLK", "XLE", "XLV", "XLI", "XLB", "XLU", "XLRE",
        "DIA", "ARKK", "ARKG", "ARKW", "ARKF", "SCHD", "VIG", "DVY",
    }
    return "etf" if symbol.upper() in common_etfs else "stock"


@dataclass
class YahooInstrumentAdapter:
    fetcher: Callable[[str], dict[str, Any]] = fetch_json
    clock: Callable[[], datetime] = timezone.now

    def fetch_normalized_records(self, symbols: list[str]) -> list[NormalizedInstrumentRecord]:
        fetched_at = self.clock()
        today = fetched_at.astimezone(timezone.utc).date()
        records = []

        for symbol in symbols:
            try:
                record = self._fetch_one(symbol, fetched_at, today)
                if record:
                    records.append(record)
            except Exception:
                continue

        return records

    def _fetch_one(
        self, symbol: str, fetched_at: datetime, effective_date: date
    ) -> NormalizedInstrumentRecord | None:
        url = YAHOO_CHART_URL.format(symbol=symbol) + "?range=1d&interval=1d"
        payload = self.fetcher(url)

        chart = (payload.get("chart") or {}).get("result")
        if not chart:
            return None

        meta = chart[0].get("meta", {})
        short_name = meta.get("shortName") or meta.get("symbol") or symbol
        full_name = meta.get("longName") or short_name

        return NormalizedInstrumentRecord(
            symbol=symbol.upper(),
            name_zh=short_name,
            market=derive_market(symbol),
            asset_type=derive_asset_type(symbol),
            pe_ratio=None,
            pb_ratio=None,
            dividend_yield=None,
            source="yahoo_finance",
            fetched_at=fetched_at,
            effective_date=effective_date,
            name_en=full_name,
        )


@dataclass
class YahooDailyBarAdapter:
    fetcher: Callable[[str], dict[str, Any]] = fetch_json
    clock: Callable[[], datetime] = timezone.now

    def fetch_normalized_records(self, symbol: str, years: int = 3) -> list[NormalizedDailyBarRecord]:
        fetched_at = self.clock()
        url = YAHOO_CHART_URL.format(symbol=symbol) + f"?range={years}y&interval=1d"
        payload = self.fetcher(url)

        chart = (payload.get("chart") or {}).get("result")
        if not chart:
            return []

        result = chart[0]
        timestamps = result.get("timestamp") or []
        indicators = (result.get("indicators") or {}).get("quote") or [{}]
        quote_data = indicators[0] if indicators else {}

        opens = quote_data.get("open") or []
        highs = quote_data.get("high") or []
        lows = quote_data.get("low") or []
        closes = quote_data.get("close") or []
        volumes = quote_data.get("volume") or []

        records = []
        for i, ts in enumerate(timestamps):
            if i >= len(closes) or closes[i] is None:
                continue
            records.append(
                NormalizedDailyBarRecord(
                    symbol=symbol.upper(),
                    market=derive_market(symbol),
                    trade_date=datetime.utcfromtimestamp(ts).date(),
                    open_price=Decimal(str(opens[i] if i < len(opens) and opens[i] is not None else closes[i])),
                    high_price=Decimal(str(highs[i] if i < len(highs) and highs[i] is not None else closes[i])),
                    low_price=Decimal(str(lows[i] if i < len(lows) and lows[i] is not None else closes[i])),
                    close_price=Decimal(str(closes[i])),
                    volume=int(volumes[i] if i < len(volumes) and volumes[i] is not None else 0),
                    turnover_value=0,
                    source="yahoo_finance",
                    fetched_at=fetched_at,
                )
            )

        return sorted(records, key=lambda r: r.trade_date)


@dataclass
class YahooSnapshotAdapter:
    fetcher: Callable[[str], dict[str, Any]] = fetch_json
    clock: Callable[[], datetime] = timezone.now

    def fetch_normalized_records(self, symbols: list[str]) -> list[NormalizedQuoteSnapshotRecord]:
        fetched_at = self.clock()
        records = []

        for symbol in symbols:
            try:
                record = self._fetch_one(symbol, fetched_at)
                if record:
                    records.append(record)
            except Exception:
                continue

        return records

    def _fetch_one(self, symbol: str, fetched_at: datetime) -> NormalizedQuoteSnapshotRecord | None:
        url = YAHOO_CHART_URL.format(symbol=symbol) + "?range=1d&interval=1d"
        payload = self.fetcher(url)

        chart = (payload.get("chart") or {}).get("result")
        if not chart:
            return None

        result = chart[0]
        meta = result.get("meta", {})
        short_name = meta.get("shortName") or meta.get("symbol") or symbol
        full_name = meta.get("longName") or short_name

        previous_close = meta.get("chartPreviousClose")
        current_price = meta.get("regularMarketPrice")
        current_volume = meta.get("regularMarketVolume")

        last_price = Decimal(str(current_price)) if current_price is not None else None
        previous_decimal = Decimal(str(previous_close)) if previous_close is not None else None

        market_timestamp = meta.get("regularMarketTime")
        if market_timestamp:
            quote_datetime = datetime.utcfromtimestamp(market_timestamp)
            quote_date = quote_datetime.date()
            quote_time = quote_datetime.time()
        else:
            quote_date = fetched_at.date()
            quote_time = None

        freshness_status = classify_tw_snapshot_freshness(
            quote_date=quote_date,
            quote_time=quote_time,
            fetched_at=fetched_at,
        )

        return NormalizedQuoteSnapshotRecord(
            symbol=symbol.upper(),
            market=derive_market(symbol),
            name_zh=short_name,
            full_name_zh=full_name,
            last_price=last_price,
            open_price=Decimal(str(meta.get("regularMarketOpen", 0))) if meta.get("regularMarketOpen") else None,
            high_price=Decimal(str(meta.get("regularMarketDayHigh", 0))) if meta.get("regularMarketDayHigh") else None,
            low_price=Decimal(str(meta.get("regularMarketDayLow", 0))) if meta.get("regularMarketDayLow") else None,
            volume=current_volume if current_volume is not None else None,
            quote_date=quote_date,
            quote_time=quote_time,
            source="yahoo_finance",
            fetched_at=fetched_at,
            freshness_status=freshness_status,
        )


@dataclass(frozen=True)
class NormalizedInstrumentRecord:
    symbol: str
    name_zh: str
    market: str
    asset_type: str
    pe_ratio: Decimal | None
    pb_ratio: Decimal | None
    dividend_yield: Decimal | None
    source: str
    fetched_at: datetime
    effective_date: date
    name_en: str = ""
