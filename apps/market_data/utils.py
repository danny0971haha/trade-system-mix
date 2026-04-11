from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date, datetime, time, timedelta
from decimal import Decimal
import json
from typing import Any
from zoneinfo import ZoneInfo

from django.utils import timezone

from apps.instruments.utils import parse_decimal, parse_roc_date


@dataclass(frozen=True)
class NormalizedDailyBarRecord:
    symbol: str
    market: str
    trade_date: date
    open_price: Decimal
    high_price: Decimal
    low_price: Decimal
    close_price: Decimal
    volume: int
    turnover_value: int
    source: str
    fetched_at: datetime
    adjustment_basis: str = "none"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class NormalizedQuoteSnapshotRecord:
    symbol: str
    market: str
    name_zh: str
    full_name_zh: str
    last_price: Decimal | None
    open_price: Decimal | None
    high_price: Decimal | None
    low_price: Decimal | None
    volume: int | None
    quote_date: date | None
    quote_time: time | None
    source: str
    fetched_at: datetime
    freshness_status: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


TAIWAN_MARKET_TZ = ZoneInfo("Asia/Taipei")
TW_SNAPSHOT_DELAY_THRESHOLD = timedelta(minutes=20)


def parse_twse_trade_date(value: Any) -> date:
    return parse_roc_date(value)


def parse_twse_decimal(value: Any) -> Decimal:
    parsed = parse_decimal(value)
    if parsed is None:
        raise ValueError(f"Required decimal value is missing: {value!r}")
    return parsed


def parse_twse_int(value: Any) -> int:
    return int(parse_twse_decimal(value))


def parse_twse_snapshot_decimal(value: Any) -> Decimal | None:
    return parse_decimal(value)


def parse_twse_snapshot_int(value: Any) -> int | None:
    parsed = parse_twse_snapshot_decimal(value)
    if parsed is None:
        return None
    return int(parsed)


def parse_twse_snapshot_date(value: Any) -> date | None:
    if value is None:
        return None

    normalized = str(value).strip()
    if not normalized or normalized in {"-", "--", "---"}:
        return None

    if normalized.isdigit() and len(normalized) == 8:
        return date(int(normalized[:4]), int(normalized[4:6]), int(normalized[6:8]))

    return parse_roc_date(normalized)


def parse_twse_snapshot_time(value: Any) -> time | None:
    if value is None:
        return None

    normalized = str(value).strip()
    if not normalized or normalized in {"-", "--", "---"}:
        return None

    if ":" in normalized:
        segments = normalized.split(":")
        if len(segments) == 2:
            hour_text, minute_text = segments
            second_text = "00"
        elif len(segments) == 3:
            hour_text, minute_text, second_text = segments
        else:
            raise ValueError(f"Unsupported quote time format: {value!r}")
        return time(int(hour_text), int(minute_text), int(second_text))

    if normalized.isdigit() and len(normalized) == 6:
        return time(int(normalized[:2]), int(normalized[2:4]), int(normalized[4:6]))

    raise ValueError(f"Unsupported quote time format: {value!r}")


def classify_tw_snapshot_freshness(
    *,
    quote_date: date | None,
    quote_time: time | None,
    fetched_at: datetime,
    delay_threshold: timedelta = TW_SNAPSHOT_DELAY_THRESHOLD,
) -> str:
    if quote_date is None or quote_time is None:
        return "stale"

    fetched_local = fetched_at.astimezone(TAIWAN_MARKET_TZ) if timezone.is_aware(fetched_at) else fetched_at.replace(
        tzinfo=TAIWAN_MARKET_TZ
    )
    quote_timestamp = datetime.combine(quote_date, quote_time, tzinfo=TAIWAN_MARKET_TZ)

    if quote_timestamp.date() != fetched_local.date() or quote_timestamp > fetched_local:
        return "stale"

    if fetched_local - quote_timestamp <= delay_threshold:
        return "fresh"

    return "delayed"


def month_start(value: date) -> date:
    return value.replace(day=1)


def shift_month(value: date, months: int) -> date:
    month_index = (value.year * 12 + (value.month - 1)) + months
    year = month_index // 12
    month = month_index % 12 + 1
    return date(year, month, 1)


def iter_month_starts(anchor: date, count: int) -> list[date]:
    first_month = month_start(anchor)
    return [shift_month(first_month, -offset) for offset in range(count)]


def daily_bar_record_to_json(record: NormalizedDailyBarRecord) -> str:
    return json.dumps(record.to_dict(), ensure_ascii=False, default=str, sort_keys=True)


def quote_snapshot_record_to_json(record: NormalizedQuoteSnapshotRecord) -> str:
    return json.dumps(record.to_dict(), ensure_ascii=False, default=str, sort_keys=True)
