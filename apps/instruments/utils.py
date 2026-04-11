from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
import json
from typing import Any


ROC_YEAR_OFFSET = 1911
EMPTY_VALUE_MARKERS = {"", "-", "--", "---", "N/A", "n/a", "NA", "na", "除息", "不適用"}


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

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _normalize_string(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def parse_roc_date(value: Any) -> date:
    normalized = _normalize_string(value)
    if not normalized:
        raise ValueError("ROC date value is required")

    separators = ("/", "-", ".")
    for separator in separators:
        if separator in normalized:
            year_text, month_text, day_text = normalized.split(separator)
            year = int(year_text)
            if year < 1911:
                year += ROC_YEAR_OFFSET
            return date(year, int(month_text), int(day_text))

    if normalized.isdigit() and len(normalized) in {7, 8}:
        if len(normalized) == 7:
            return date(
                int(normalized[:3]) + ROC_YEAR_OFFSET,
                int(normalized[3:5]),
                int(normalized[5:7]),
            )
        return date(int(normalized[:4]), int(normalized[4:6]), int(normalized[6:8]))

    raise ValueError(f"Unsupported ROC date format: {value!r}")


def parse_decimal(value: Any) -> Decimal | None:
    normalized = _normalize_string(value).replace(",", "")
    if normalized in EMPTY_VALUE_MARKERS:
        return None

    if normalized.endswith("%"):
        normalized = normalized[:-1]

    try:
        return Decimal(normalized)
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(f"Unsupported numeric value: {value!r}") from exc


def instrument_record_to_json(record: NormalizedInstrumentRecord) -> str:
    return json.dumps(record.to_dict(), ensure_ascii=False, default=str, sort_keys=True)
