from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
import json
from typing import Any, Callable
from urllib.parse import urlencode
from urllib.request import urlopen

from django.utils import timezone

from apps.instruments.models import InstrumentMarket

from .utils import (
    NormalizedQuoteSnapshotRecord,
    classify_tw_snapshot_freshness,
    NormalizedDailyBarRecord,
    iter_month_starts,
    parse_twse_snapshot_date,
    parse_twse_snapshot_decimal,
    parse_twse_snapshot_int,
    parse_twse_snapshot_time,
    parse_twse_decimal,
    parse_twse_int,
    parse_twse_trade_date,
)


TWSE_STOCK_DAY_URL = "https://www.twse.com.tw/exchangeReport/STOCK_DAY"
TWSE_MIS_SNAPSHOT_URL = "https://mis.twse.com.tw/stock/api/getStockInfo.jsp"
SNAPSHOT_CHANNEL_PREFIX_BY_MARKET = {
    InstrumentMarket.TWSE: "tse",
    InstrumentMarket.TPEX: "otc",
}
MARKET_BY_SNAPSHOT_EXCHANGE_CODE = {
    "tse": InstrumentMarket.TWSE,
    "otc": InstrumentMarket.TPEX,
}


def fetch_json(url: str) -> dict[str, Any]:
    with urlopen(url, timeout=30) as response:
        return json.load(response)


def build_twse_stock_day_url(symbol: str, month: date) -> str:
    return f"{TWSE_STOCK_DAY_URL}?{urlencode({'response': 'json', 'date': month.strftime('%Y%m%d'), 'stockNo': symbol})}"


def build_twse_snapshot_channel(symbol: str, market: str) -> str:
    try:
        channel_prefix = SNAPSHOT_CHANNEL_PREFIX_BY_MARKET[market]
    except KeyError as exc:
        raise ValueError(f"Unsupported Taiwan market for snapshot channel mapping: {market!r}") from exc
    return f"{channel_prefix}_{symbol}.tw"


def build_twse_snapshot_channels(
    symbols: list[str],
    market_by_symbol: dict[str, str] | None = None,
) -> list[str]:
    channels: list[str] = []
    seen_channels: set[str] = set()

    for raw_symbol in symbols:
        symbol = raw_symbol.strip()
        if not symbol:
            continue

        markets = [market_by_symbol[symbol]] if market_by_symbol and symbol in market_by_symbol else [
            InstrumentMarket.TWSE,
            InstrumentMarket.TPEX,
        ]

        for market in markets:
            channel = build_twse_snapshot_channel(symbol, market)
            if channel not in seen_channels:
                channels.append(channel)
                seen_channels.add(channel)

    return channels


def build_twse_snapshot_url(channels: list[str]) -> str:
    return f"{TWSE_MIS_SNAPSHOT_URL}?{urlencode({'ex_ch': '|'.join(channels), 'json': 1, 'delay': 0})}"


def _field_index_map(fields: list[str]) -> dict[str, int]:
    return {field: index for index, field in enumerate(fields)}


def normalize_twse_daily_bar_rows(
    payload: dict[str, Any],
    *,
    symbol: str,
    fetched_at: datetime,
) -> list[NormalizedDailyBarRecord]:
    fields = payload.get("fields") or []
    rows = payload.get("data") or []
    index = _field_index_map(fields)
    required_fields = ["日期", "成交股數", "成交金額", "開盤價", "最高價", "最低價", "收盤價"]
    missing_fields = [field for field in required_fields if field not in index]
    if missing_fields:
        raise ValueError(f"TWSE daily-bar payload missing fields: {missing_fields}")

    normalized_records = [
        NormalizedDailyBarRecord(
            symbol=symbol,
            market=InstrumentMarket.TWSE,
            trade_date=parse_twse_trade_date(row[index["日期"]]),
            volume=parse_twse_int(row[index["成交股數"]]),
            turnover_value=parse_twse_int(row[index["成交金額"]]),
            open_price=parse_twse_decimal(row[index["開盤價"]]),
            high_price=parse_twse_decimal(row[index["最高價"]]),
            low_price=parse_twse_decimal(row[index["最低價"]]),
            close_price=parse_twse_decimal(row[index["收盤價"]]),
            source="twse_stock_day",
            fetched_at=fetched_at,
        )
        for row in rows
    ]
    return sorted(normalized_records, key=lambda record: record.trade_date)


def normalize_twse_snapshot_payload(
    payload: dict[str, Any],
    *,
    fetched_at: datetime,
) -> list[NormalizedQuoteSnapshotRecord]:
    normalized_records: dict[tuple[str, str], NormalizedQuoteSnapshotRecord] = {}

    for item in payload.get("msgArray") or []:
        symbol = str(item.get("c", "")).strip()
        exchange_code = str(item.get("ex", "")).strip().lower()
        if not symbol:
            continue

        try:
            market = MARKET_BY_SNAPSHOT_EXCHANGE_CODE[exchange_code]
        except KeyError as exc:
            raise ValueError(f"Unsupported Taiwan snapshot exchange code: {exchange_code!r}") from exc

        quote_date = parse_twse_snapshot_date(item.get("d"))
        quote_time = parse_twse_snapshot_time(item.get("t"))
        normalized_records[(market, symbol)] = NormalizedQuoteSnapshotRecord(
            symbol=symbol,
            market=market,
            name_zh=str(item.get("n") or "").strip(),
            full_name_zh=str(item.get("nf") or "").strip(),
            last_price=parse_twse_snapshot_decimal(item.get("z")),
            open_price=parse_twse_snapshot_decimal(item.get("o")),
            high_price=parse_twse_snapshot_decimal(item.get("h")),
            low_price=parse_twse_snapshot_decimal(item.get("l")),
            volume=parse_twse_snapshot_int(item.get("tv")),
            quote_date=quote_date,
            quote_time=quote_time,
            source="twse_mis_snapshot",
            fetched_at=fetched_at,
            freshness_status=classify_tw_snapshot_freshness(
                quote_date=quote_date,
                quote_time=quote_time,
                fetched_at=fetched_at,
            ),
        )

    return [normalized_records[key] for key in sorted(normalized_records)]


@dataclass
class TwseDailyBarAdapter:
    fetcher: Callable[[str], dict[str, Any]] = fetch_json
    clock: Callable[[], datetime] = timezone.now

    def fetch_normalized_records(self, symbol: str, months: int = 36) -> list[NormalizedDailyBarRecord]:
        fetched_at = self.clock()
        anchor_month = timezone.localdate(fetched_at)
        records_by_date = {}

        for month in iter_month_starts(anchor_month, months):
            payload = self.fetch_monthly_payload(symbol=symbol, month=month)
            for record in normalize_twse_daily_bar_rows(payload, symbol=symbol, fetched_at=fetched_at):
                records_by_date[record.trade_date] = record

        return [records_by_date[trade_date] for trade_date in sorted(records_by_date)]

    def fetch_monthly_payload(self, *, symbol: str, month: date) -> dict[str, Any]:
        return self.fetcher(build_twse_stock_day_url(symbol, month))


@dataclass
class TwseSnapshotAdapter:
    fetcher: Callable[[str], dict[str, Any]] = fetch_json
    clock: Callable[[], datetime] = timezone.now

    def fetch_normalized_records(
        self,
        *,
        symbols: list[str],
        market_by_symbol: dict[str, str] | None = None,
    ) -> list[NormalizedQuoteSnapshotRecord]:
        channels = build_twse_snapshot_channels(symbols, market_by_symbol=market_by_symbol)
        if not channels:
            return []

        fetched_at = self.clock()
        payload = self.fetch_payload(channels=channels)
        return normalize_twse_snapshot_payload(payload, fetched_at=fetched_at)

    def fetch_payload(self, *, channels: list[str]) -> dict[str, Any]:
        return self.fetcher(build_twse_snapshot_url(channels))
