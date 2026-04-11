from datetime import datetime
from decimal import Decimal
import io
import json

from django.utils import timezone

from apps.instruments.adapters import TWSE_BWIBBU_D_URL, TwseInstrumentAdapter
from apps.instruments.models import InstrumentAssetType, InstrumentMarket
from tests.support import fixture_response


def test_twse_adapter_normalizes_master_and_valuation_fields(monkeypatch):
    fixed_now = timezone.make_aware(datetime(2026, 4, 10, 12, 0, 0))

    def fake_urlopen(url, timeout):
        assert url == TWSE_BWIBBU_D_URL
        assert timeout == 30
        return fixture_response("twse_bwibbu_d.json")

    monkeypatch.setattr("apps.instruments.adapters.urlopen", fake_urlopen)

    records = TwseInstrumentAdapter(clock=lambda: fixed_now).fetch_normalized_records()

    assert len(records) == 2

    tsmc_record = records[0]
    assert tsmc_record.symbol == "2330"
    assert tsmc_record.name_zh == "台積電"
    assert tsmc_record.market == InstrumentMarket.TWSE
    assert tsmc_record.asset_type == InstrumentAssetType.STOCK
    assert tsmc_record.pe_ratio == Decimal("18.50")
    assert tsmc_record.pb_ratio == Decimal("5.12")
    assert tsmc_record.dividend_yield == Decimal("1.75")
    assert tsmc_record.effective_date.isoformat() == "2025-04-09"
    assert tsmc_record.fetched_at == fixed_now

    etf_record = records[1]
    assert etf_record.symbol == "0050"
    assert etf_record.asset_type == InstrumentAssetType.ETF
    assert etf_record.pe_ratio is None
    assert etf_record.pb_ratio is None
    assert etf_record.dividend_yield == Decimal("3.21")
