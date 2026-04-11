from datetime import datetime
from decimal import Decimal
from pathlib import Path
import io
import json

from django.utils import timezone

from apps.instruments.models import InstrumentMarket
from apps.market_data.adapters import TWSE_STOCK_DAY_URL, TwseDailyBarAdapter


FIXTURES_DIR = Path(__file__).resolve().parents[1] / "fixtures"


def _fixture_response(name: str):
    return io.StringIO((FIXTURES_DIR / name).read_text(encoding="utf-8"))


def test_twse_daily_bar_adapter_normalizes_monthly_payload(monkeypatch):
    fixed_now = timezone.make_aware(datetime(2026, 4, 10, 12, 0, 0))

    def fake_urlopen(url, timeout):
        assert url.startswith(TWSE_STOCK_DAY_URL)
        assert "response=json" in url
        assert "date=20260401" in url
        assert "stockNo=2330" in url
        assert timeout == 30
        return _fixture_response("twse_stock_day_2330_202604.json")

    monkeypatch.setattr("apps.market_data.adapters.urlopen", fake_urlopen)

    records = TwseDailyBarAdapter(clock=lambda: fixed_now).fetch_normalized_records(symbol="2330", months=1)

    assert len(records) == 2

    first_record = records[0]
    assert first_record.symbol == "2330"
    assert first_record.market == InstrumentMarket.TWSE
    assert first_record.trade_date.isoformat() == "2026-04-01"
    assert first_record.volume == 33700400
    assert first_record.turnover_value == 31491275577
    assert first_record.open_price == Decimal("929.00")
    assert first_record.high_price == Decimal("946.00")
    assert first_record.low_price == Decimal("925.00")
    assert first_record.close_price == Decimal("944.00")
    assert first_record.source == "twse_stock_day"
    assert first_record.fetched_at == fixed_now

    second_record = records[1]
    assert second_record.trade_date.isoformat() == "2026-04-02"
    assert second_record.close_price == Decimal("942.00")
