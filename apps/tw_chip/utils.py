from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date, datetime, timedelta
import json
from typing import Any
from zoneinfo import ZoneInfo

from apps.instruments.utils import parse_decimal, parse_roc_date


TAIWAN_MARKET_TZ = ZoneInfo("Asia/Taipei")


@dataclass(frozen=True)
class NormalizedInstitutionalFlowRecord:
    symbol: str
    market: str
    trade_date: date
    foreign_buy_volume: int
    foreign_sell_volume: int
    foreign_net_volume: int
    investment_trust_buy_volume: int
    investment_trust_sell_volume: int
    investment_trust_net_volume: int
    dealer_buy_volume: int
    dealer_sell_volume: int
    dealer_net_volume: int
    three_institutions_net_volume: int
    source: str
    fetched_at: datetime

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class NormalizedMarginShortBalanceRecord:
    symbol: str
    market: str
    trade_date: date
    margin_purchase_volume: int
    margin_sale_volume: int
    cash_redemption_volume: int
    margin_balance_previous: int
    margin_balance: int
    margin_quota: int
    short_sale_volume: int
    short_covering_volume: int
    stock_redemption_volume: int
    short_balance_previous: int
    short_balance: int
    short_quota: int
    offsetting_volume: int
    source: str
    fetched_at: datetime

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def parse_required_int(value: Any) -> int:
    parsed = parse_decimal(value)
    if parsed is None:
        raise ValueError(f"Required integer value is missing: {value!r}")
    return int(parsed)


def parse_optional_int(value: Any) -> int:
    parsed = parse_decimal(value)
    if parsed is None:
        return 0
    return int(parsed)


def taiwan_market_date(value: datetime) -> date:
    localized = value.astimezone(TAIWAN_MARKET_TZ) if value.tzinfo else value.replace(tzinfo=TAIWAN_MARKET_TZ)
    return localized.date()


def iter_recent_dates(anchor: date, count: int) -> list[date]:
    return [anchor - timedelta(days=offset) for offset in range(count)]


def parse_trade_date(value: Any):
    return parse_roc_date(value)


def institutional_flow_record_to_json(record: NormalizedInstitutionalFlowRecord) -> str:
    return json.dumps(record.to_dict(), ensure_ascii=False, default=str, sort_keys=True)


def margin_short_balance_record_to_json(record: NormalizedMarginShortBalanceRecord) -> str:
    return json.dumps(record.to_dict(), ensure_ascii=False, default=str, sort_keys=True)
