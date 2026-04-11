from datetime import datetime
from decimal import Decimal
from pathlib import Path
import io

from django.utils import timezone

from apps.instruments.adapters import (
    TPEX_MAINBOARD_PERATIO_ANALYSIS_URL,
    TPEX_SECURITIES_URL,
    TpexInstrumentAdapter,
)
from apps.instruments.models import InstrumentAssetType, InstrumentMarket


FIXTURES_DIR = Path(__file__).resolve().parents[1] / "fixtures"


def _fixture_response(name: str):
    return io.StringIO((FIXTURES_DIR / name).read_text(encoding="utf-8"))


def test_tpex_adapter_joins_symbol_master_with_valuation(monkeypatch):
    fixed_now = timezone.make_aware(datetime(2026, 4, 10, 12, 30, 0))

    def fake_urlopen(url, timeout):
        assert timeout == 30
        if url == TPEX_SECURITIES_URL:
            return _fixture_response("tpex_securities.json")
        if url == TPEX_MAINBOARD_PERATIO_ANALYSIS_URL:
            return _fixture_response("tpex_mainboard_peratio_analysis.json")
        raise AssertionError(f"Unexpected URL: {url}")

    monkeypatch.setattr("apps.instruments.adapters.urlopen", fake_urlopen)

    records = TpexInstrumentAdapter(clock=lambda: fixed_now).fetch_normalized_records()

    assert len(records) == 2

    stock_record = records[0]
    assert stock_record.symbol == "6488"
    assert stock_record.name_zh == "環球晶"
    assert stock_record.market == InstrumentMarket.TPEX
    assert stock_record.asset_type == InstrumentAssetType.STOCK
    assert stock_record.pe_ratio == Decimal("13.20")
    assert stock_record.pb_ratio == Decimal("2.80")
    assert stock_record.dividend_yield == Decimal("2.10")
    assert stock_record.effective_date.isoformat() == "2025-04-09"
    assert stock_record.fetched_at == fixed_now

    etf_record = records[1]
    assert etf_record.symbol == "006201"
    assert etf_record.asset_type == InstrumentAssetType.ETF
    assert etf_record.pe_ratio is None
    assert etf_record.pb_ratio is None
    assert etf_record.dividend_yield is None
    assert etf_record.effective_date.isoformat() == "2025-04-09"
