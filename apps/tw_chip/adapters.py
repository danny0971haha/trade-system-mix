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
    NormalizedInstitutionalFlowRecord,
    NormalizedMarginShortBalanceRecord,
    iter_recent_dates,
    parse_optional_int,
    parse_required_int,
    parse_trade_date,
    taiwan_market_date,
)


TWSE_T86_URL = "https://www.twse.com.tw/rwd/zh/fund/T86"
TWSE_MI_MARGN_URL = "https://www.twse.com.tw/exchangeReport/MI_MARGN"
TPEX_3INSTI_DAILY_TRADING_URL = "https://www.tpex.org.tw/openapi/v1/tpex_3insti_daily_trading"
TPEX_MAINBOARD_MARGIN_BALANCE_URL = "https://www.tpex.org.tw/openapi/v1/tpex_mainboard_margin_balance"


def fetch_json(url: str) -> dict[str, Any] | list[dict[str, Any]]:
    with urlopen(url, timeout=30) as response:
        return json.load(response)


def build_twse_t86_url(trade_date: date) -> str:
    return f"{TWSE_T86_URL}?{urlencode({'response': 'json', 'date': trade_date.strftime('%Y%m%d'), 'selectType': 'ALLBUT0999'})}"


def build_twse_margin_url(trade_date: date) -> str:
    return f"{TWSE_MI_MARGN_URL}?{urlencode({'response': 'json', 'date': trade_date.strftime('%Y%m%d'), 'selectType': 'ALL'})}"


def _field_index_map(fields: list[str]) -> dict[str, int]:
    return {field: index for index, field in enumerate(fields)}


def _first_present(item: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        if key in item:
            return item[key]
    raise KeyError(f"Missing expected keys: {keys}")


def normalize_twse_institutional_flow_rows(
    payload: dict[str, Any],
    *,
    fetched_at: datetime,
) -> list[NormalizedInstitutionalFlowRecord]:
    fields = payload.get("fields") or []
    rows = payload.get("data") or []
    if not rows:
        return []

    index = _field_index_map(fields)
    required_fields = [
        "證券代號",
        "外陸資買進股數(不含外資自營商)",
        "外陸資賣出股數(不含外資自營商)",
        "外陸資買賣超股數(不含外資自營商)",
        "外資自營商買進股數",
        "外資自營商賣出股數",
        "外資自營商買賣超股數",
        "投信買進股數",
        "投信賣出股數",
        "投信買賣超股數",
        "自營商買進股數(自行買賣)",
        "自營商賣出股數(自行買賣)",
        "自營商買賣超股數(自行買賣)",
        "自營商買進股數(避險)",
        "自營商賣出股數(避險)",
        "自營商買賣超股數(避險)",
        "三大法人買賣超股數",
    ]
    missing_fields = [field for field in required_fields if field not in index]
    if missing_fields:
        raise ValueError(f"TWSE institutional payload missing fields: {missing_fields}")

    trade_date = parse_trade_date(payload["date"])
    normalized_records: list[NormalizedInstitutionalFlowRecord] = []

    for row in rows:
        foreign_buy = parse_optional_int(row[index["外陸資買進股數(不含外資自營商)"]]) + parse_optional_int(
            row[index["外資自營商買進股數"]]
        )
        foreign_sell = parse_optional_int(row[index["外陸資賣出股數(不含外資自營商)"]]) + parse_optional_int(
            row[index["外資自營商賣出股數"]]
        )
        foreign_net = parse_optional_int(row[index["外陸資買賣超股數(不含外資自營商)"]]) + parse_optional_int(
            row[index["外資自營商買賣超股數"]]
        )
        dealer_buy = parse_optional_int(row[index["自營商買進股數(自行買賣)"]]) + parse_optional_int(
            row[index["自營商買進股數(避險)"]]
        )
        dealer_sell = parse_optional_int(row[index["自營商賣出股數(自行買賣)"]]) + parse_optional_int(
            row[index["自營商賣出股數(避險)"]]
        )
        dealer_net = parse_optional_int(row[index["自營商買賣超股數(自行買賣)"]]) + parse_optional_int(
            row[index["自營商買賣超股數(避險)"]]
        )

        normalized_records.append(
            NormalizedInstitutionalFlowRecord(
                symbol=str(row[index["證券代號"]]).strip(),
                market=InstrumentMarket.TWSE,
                trade_date=trade_date,
                foreign_buy_volume=foreign_buy,
                foreign_sell_volume=foreign_sell,
                foreign_net_volume=foreign_net,
                investment_trust_buy_volume=parse_optional_int(row[index["投信買進股數"]]),
                investment_trust_sell_volume=parse_optional_int(row[index["投信賣出股數"]]),
                investment_trust_net_volume=parse_optional_int(row[index["投信買賣超股數"]]),
                dealer_buy_volume=dealer_buy,
                dealer_sell_volume=dealer_sell,
                dealer_net_volume=dealer_net,
                three_institutions_net_volume=parse_optional_int(row[index["三大法人買賣超股數"]]),
                source="twse_t86",
                fetched_at=fetched_at,
            )
        )

    return normalized_records


def _extract_twse_margin_detail_table(payload: dict[str, Any]) -> dict[str, Any] | None:
    if not payload.get("tables"):
        return None

    for table in payload.get("tables") or []:
        title = str(table.get("title") or "")
        if "融資融券彙總" in title:
            return table
    return None


def normalize_twse_margin_short_balance_rows(
    payload: dict[str, Any],
    *,
    fetched_at: datetime,
) -> list[NormalizedMarginShortBalanceRecord]:
    table = _extract_twse_margin_detail_table(payload)
    if table is None:
        return []

    rows = table.get("data") or []
    if not rows:
        return []

    trade_date = parse_trade_date(payload["date"])
    normalized_records: list[NormalizedMarginShortBalanceRecord] = []

    for row in rows:
        normalized_records.append(
            NormalizedMarginShortBalanceRecord(
                symbol=str(row[0]).strip(),
                market=InstrumentMarket.TWSE,
                trade_date=trade_date,
                margin_purchase_volume=parse_required_int(row[2]),
                margin_sale_volume=parse_required_int(row[3]),
                cash_redemption_volume=parse_required_int(row[4]),
                margin_balance_previous=parse_required_int(row[5]),
                margin_balance=parse_required_int(row[6]),
                margin_quota=parse_required_int(row[7]),
                short_sale_volume=parse_required_int(row[8]),
                short_covering_volume=parse_required_int(row[9]),
                stock_redemption_volume=parse_required_int(row[10]),
                short_balance_previous=parse_required_int(row[11]),
                short_balance=parse_required_int(row[12]),
                short_quota=parse_required_int(row[13]),
                offsetting_volume=parse_optional_int(row[14]),
                source="twse_mi_margn",
                fetched_at=fetched_at,
            )
        )

    return normalized_records


def normalize_tpex_institutional_flow_rows(
    payload: list[dict[str, Any]],
    *,
    fetched_at: datetime,
) -> list[NormalizedInstitutionalFlowRecord]:
    return [
        NormalizedInstitutionalFlowRecord(
            symbol=str(item["SecuritiesCompanyCode"]).strip(),
            market=InstrumentMarket.TPEX,
            trade_date=parse_trade_date(item["Date"]),
            foreign_buy_volume=parse_required_int(
                _first_present(item, "ForeignInvestorsIncludeMainlandAreaInvestors-TotalBuy")
            ),
            foreign_sell_volume=parse_required_int(
                _first_present(item, "ForeignInvestorsIncludeMainlandAreaInvestors-TotalSell")
            ),
            foreign_net_volume=parse_required_int(
                _first_present(
                    item,
                    "ForeignInvestorsInclude MainlandAreaInvestors-Difference",
                    "ForeignInvestorsIncludeMainlandAreaInvestors-Difference",
                )
            ),
            investment_trust_buy_volume=parse_required_int(item["SecuritiesInvestmentTrustCompanies-TotalBuy"]),
            investment_trust_sell_volume=parse_required_int(item["SecuritiesInvestmentTrustCompanies-TotalSell"]),
            investment_trust_net_volume=parse_required_int(item["SecuritiesInvestmentTrustCompanies-Difference"]),
            dealer_buy_volume=parse_required_int(item["Dealers-TotalBuy"]),
            dealer_sell_volume=parse_required_int(
                _first_present(item, "Dealers-TotalSell", "Dealers -TotalSell")
            ),
            dealer_net_volume=parse_required_int(item["Dealers-Difference"]),
            three_institutions_net_volume=parse_required_int(item["TotalDifference"]),
            source="tpex_3insti_daily_trading",
            fetched_at=fetched_at,
        )
        for item in payload
    ]


def normalize_tpex_margin_short_balance_rows(
    payload: list[dict[str, Any]],
    *,
    fetched_at: datetime,
) -> list[NormalizedMarginShortBalanceRecord]:
    return [
        NormalizedMarginShortBalanceRecord(
            symbol=str(item["SecuritiesCompanyCode"]).strip(),
            market=InstrumentMarket.TPEX,
            trade_date=parse_trade_date(item["Date"]),
            margin_purchase_volume=parse_required_int(item["MarginPurchase"]),
            margin_sale_volume=parse_required_int(item["MarginSales"]),
            cash_redemption_volume=parse_required_int(item["CashRedemption"]),
            margin_balance_previous=parse_required_int(item["MarginPurchaseBalancePreviousDay"]),
            margin_balance=parse_required_int(item["MarginPurchaseBalance"]),
            margin_quota=parse_required_int(item["MarginPurchaseQuota"]),
            short_sale_volume=parse_required_int(item["ShortSale"]),
            short_covering_volume=parse_required_int(item["ShortConvering"]),
            stock_redemption_volume=parse_required_int(item["StockRedemption"]),
            short_balance_previous=parse_required_int(item["ShortSaleBalancePreviousDay"]),
            short_balance=parse_required_int(item["ShortSaleBalance"]),
            short_quota=parse_required_int(item["ShortSaleQuota"]),
            offsetting_volume=parse_optional_int(item.get("Offsetting")),
            source="tpex_mainboard_margin_balance",
            fetched_at=fetched_at,
        )
        for item in payload
    ]


@dataclass
class TwseInstitutionalFlowAdapter:
    fetcher: Callable[[str], dict[str, Any] | list[dict[str, Any]]] = fetch_json
    clock: Callable[[], datetime] = timezone.now

    def fetch_normalized_records(self, lookback_days: int = 10) -> list[NormalizedInstitutionalFlowRecord]:
        fetched_at = self.clock()
        for trade_date in iter_recent_dates(taiwan_market_date(fetched_at), lookback_days):
            payload = self.fetch_payload(trade_date=trade_date)
            records = normalize_twse_institutional_flow_rows(payload, fetched_at=fetched_at)
            if records:
                return records
        raise ValueError("No recent TWSE institutional flow data was available")

    def fetch_payload(self, *, trade_date: date) -> dict[str, Any]:
        payload = self.fetcher(build_twse_t86_url(trade_date))
        if not isinstance(payload, dict):
            raise ValueError("TWSE institutional flow payload must be a JSON object")
        return payload


@dataclass
class TwseMarginShortBalanceAdapter:
    fetcher: Callable[[str], dict[str, Any] | list[dict[str, Any]]] = fetch_json
    clock: Callable[[], datetime] = timezone.now

    def fetch_normalized_records(self, lookback_days: int = 10) -> list[NormalizedMarginShortBalanceRecord]:
        fetched_at = self.clock()
        for trade_date in iter_recent_dates(taiwan_market_date(fetched_at), lookback_days):
            payload = self.fetch_payload(trade_date=trade_date)
            records = normalize_twse_margin_short_balance_rows(payload, fetched_at=fetched_at)
            if records:
                return records
        raise ValueError("No recent TWSE margin/short data was available")

    def fetch_payload(self, *, trade_date: date) -> dict[str, Any]:
        payload = self.fetcher(build_twse_margin_url(trade_date))
        if not isinstance(payload, dict):
            raise ValueError("TWSE margin payload must be a JSON object")
        return payload


@dataclass
class TpexInstitutionalFlowAdapter:
    fetcher: Callable[[str], dict[str, Any] | list[dict[str, Any]]] = fetch_json
    clock: Callable[[], datetime] = timezone.now

    def fetch_normalized_records(self) -> list[NormalizedInstitutionalFlowRecord]:
        fetched_at = self.clock()
        payload = self.fetcher(TPEX_3INSTI_DAILY_TRADING_URL)
        if not isinstance(payload, list):
            raise ValueError("TPEX institutional flow payload must be a JSON array")
        return normalize_tpex_institutional_flow_rows(payload, fetched_at=fetched_at)


@dataclass
class TpexMarginShortBalanceAdapter:
    fetcher: Callable[[str], dict[str, Any] | list[dict[str, Any]]] = fetch_json
    clock: Callable[[], datetime] = timezone.now

    def fetch_normalized_records(self) -> list[NormalizedMarginShortBalanceRecord]:
        fetched_at = self.clock()
        payload = self.fetcher(TPEX_MAINBOARD_MARGIN_BALANCE_URL)
        if not isinstance(payload, list):
            raise ValueError("TPEX margin payload must be a JSON array")
        return normalize_tpex_margin_short_balance_rows(payload, fetched_at=fetched_at)
