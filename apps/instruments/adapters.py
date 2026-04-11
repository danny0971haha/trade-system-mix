from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import json
from typing import Any, Callable
from urllib.request import urlopen

from django.utils import timezone

from .utils import NormalizedInstrumentRecord, parse_decimal, parse_roc_date


TWSE_BWIBBU_D_URL = "https://openapi.twse.com.tw/v1/exchangeReport/BWIBBU_d"
TPEX_SECURITIES_URL = "https://www.tpex.org.tw/openapi/v1/tpex_securities"
TPEX_MAINBOARD_PERATIO_ANALYSIS_URL = "https://www.tpex.org.tw/openapi/v1/tpex_mainboard_peratio_analysis"


def derive_asset_type(symbol: str) -> str:
    return "etf" if symbol.startswith("00") else "stock"


def fetch_json(url: str) -> list[dict[str, Any]]:
    with urlopen(url, timeout=30) as response:
        return json.load(response)


@dataclass
class TwseInstrumentAdapter:
    fetcher: Callable[[str], list[dict[str, Any]]] = fetch_json
    clock: Callable[[], datetime] = timezone.now

    def fetch_normalized_records(self) -> list[NormalizedInstrumentRecord]:
        fetched_at = self.clock()
        payload = self.fetcher(TWSE_BWIBBU_D_URL)
        return [self._normalize_record(item, fetched_at) for item in payload]

    def _normalize_record(self, item: dict[str, Any], fetched_at: datetime) -> NormalizedInstrumentRecord:
        symbol = str(item["Code"]).strip()
        return NormalizedInstrumentRecord(
            symbol=symbol,
            name_zh=str(item["Name"]).strip(),
            market="TWSE",
            asset_type=derive_asset_type(symbol),
            pe_ratio=parse_decimal(item.get("PEratio")),
            pb_ratio=parse_decimal(item.get("PBratio")),
            dividend_yield=parse_decimal(item.get("DividendYield")),
            source="twse_bwibbu_d",
            fetched_at=fetched_at,
            effective_date=parse_roc_date(item["Date"]),
        )


@dataclass
class TpexInstrumentAdapter:
    fetcher: Callable[[str], list[dict[str, Any]]] = fetch_json
    clock: Callable[[], datetime] = timezone.now

    def fetch_normalized_records(self) -> list[NormalizedInstrumentRecord]:
        fetched_at = self.clock()
        securities = self.fetcher(TPEX_SECURITIES_URL)
        valuations = self.fetcher(TPEX_MAINBOARD_PERATIO_ANALYSIS_URL)
        valuations_by_symbol = {
            str(item["SecuritiesCompanyCode"]).strip(): item for item in valuations
        }

        return [
            self._normalize_record(item, valuations_by_symbol.get(str(item["證券代號"]).strip()), fetched_at)
            for item in securities
        ]

    def _normalize_record(
        self,
        security_item: dict[str, Any],
        valuation_item: dict[str, Any] | None,
        fetched_at: datetime,
    ) -> NormalizedInstrumentRecord:
        symbol = str(security_item["證券代號"]).strip()
        effective_date_value = security_item.get("資料日期")
        if valuation_item and valuation_item.get("Date"):
            effective_date_value = valuation_item["Date"]

        return NormalizedInstrumentRecord(
            symbol=symbol,
            name_zh=str(security_item["證券名稱"]).strip(),
            market="TPEX",
            asset_type=derive_asset_type(symbol),
            pe_ratio=parse_decimal(valuation_item.get("PriceEarningRatio")) if valuation_item else None,
            pb_ratio=parse_decimal(valuation_item.get("PriceBookRatio")) if valuation_item else None,
            dividend_yield=parse_decimal(valuation_item.get("YieldRatio")) if valuation_item else None,
            source="tpex_securities+tpex_mainboard_peratio_analysis",
            fetched_at=fetched_at,
            effective_date=parse_roc_date(effective_date_value),
        )
