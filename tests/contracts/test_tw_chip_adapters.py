from datetime import datetime, timezone as dt_timezone
from pathlib import Path
import io

from apps.instruments.models import InstrumentMarket
from apps.tw_chip.adapters import (
    TPEX_3INSTI_DAILY_TRADING_URL,
    TPEX_MAINBOARD_MARGIN_BALANCE_URL,
    TWSE_MI_MARGN_URL,
    TWSE_T86_URL,
    TpexInstitutionalFlowAdapter,
    TpexMarginShortBalanceAdapter,
    TwseInstitutionalFlowAdapter,
    TwseMarginShortBalanceAdapter,
)


FIXTURES_DIR = Path(__file__).resolve().parents[1] / "fixtures"


def _fixture_response(name: str):
    return io.StringIO((FIXTURES_DIR / name).read_text(encoding="utf-8"))


def test_twse_institutional_flow_adapter_normalizes_three_major_institutions(monkeypatch):
    fixed_now = datetime(2026, 4, 10, 5, 35, 0, tzinfo=dt_timezone.utc)

    def fake_urlopen(url, timeout):
        assert url.startswith(TWSE_T86_URL)
        assert "date=20260410" in url
        assert timeout == 30
        return _fixture_response("twse_t86_20260410.json")

    monkeypatch.setattr("apps.tw_chip.adapters.urlopen", fake_urlopen)

    records = TwseInstitutionalFlowAdapter(clock=lambda: fixed_now).fetch_normalized_records(lookback_days=1)
    records_by_symbol = {record.symbol: record for record in records}

    assert len(records) == 2
    tsmc_record = records_by_symbol["2330"]
    assert tsmc_record.market == InstrumentMarket.TWSE
    assert tsmc_record.trade_date.isoformat() == "2026-04-10"
    assert tsmc_record.foreign_buy_volume == 34485923
    assert tsmc_record.foreign_sell_volume == 16092438
    assert tsmc_record.foreign_net_volume == 18393485
    assert tsmc_record.investment_trust_buy_volume == 561553
    assert tsmc_record.investment_trust_sell_volume == 109894
    assert tsmc_record.investment_trust_net_volume == 451659
    assert tsmc_record.dealer_buy_volume == 2145776
    assert tsmc_record.dealer_sell_volume == 434545
    assert tsmc_record.dealer_net_volume == 1711231
    assert tsmc_record.three_institutions_net_volume == 20556375


def test_twse_margin_short_adapter_normalizes_balance_rows(monkeypatch):
    fixed_now = datetime(2026, 4, 10, 5, 35, 0, tzinfo=dt_timezone.utc)

    def fake_urlopen(url, timeout):
        assert url.startswith(TWSE_MI_MARGN_URL)
        assert "date=20260410" in url
        assert timeout == 30
        return _fixture_response("twse_mi_margn_20260410.json")

    monkeypatch.setattr("apps.tw_chip.adapters.urlopen", fake_urlopen)

    records = TwseMarginShortBalanceAdapter(clock=lambda: fixed_now).fetch_normalized_records(lookback_days=1)
    records_by_symbol = {record.symbol: record for record in records}

    assert len(records) == 2
    tsmc_record = records_by_symbol["2330"]
    assert tsmc_record.market == InstrumentMarket.TWSE
    assert tsmc_record.trade_date.isoformat() == "2026-04-10"
    assert tsmc_record.margin_purchase_volume == 2882
    assert tsmc_record.margin_sale_volume == 2057
    assert tsmc_record.cash_redemption_volume == 28
    assert tsmc_record.margin_balance_previous == 26000
    assert tsmc_record.margin_balance == 26797
    assert tsmc_record.margin_quota == 6483131
    assert tsmc_record.short_sale_volume == 1
    assert tsmc_record.short_covering_volume == 21
    assert tsmc_record.stock_redemption_volume == 0
    assert tsmc_record.short_balance_previous == 19
    assert tsmc_record.short_balance == 39
    assert tsmc_record.short_quota == 6483131
    assert tsmc_record.offsetting_volume == 0


def test_tpex_institutional_flow_adapter_normalizes_three_major_institutions(monkeypatch):
    fixed_now = datetime(2026, 4, 10, 5, 35, 0, tzinfo=dt_timezone.utc)

    def fake_urlopen(url, timeout):
        assert url == TPEX_3INSTI_DAILY_TRADING_URL
        assert timeout == 30
        return _fixture_response("tpex_3insti_daily_trading.json")

    monkeypatch.setattr("apps.tw_chip.adapters.urlopen", fake_urlopen)

    records = TpexInstitutionalFlowAdapter(clock=lambda: fixed_now).fetch_normalized_records()
    records_by_symbol = {record.symbol: record for record in records}

    assert len(records) == 2
    record = records_by_symbol["6488"]
    assert record.market == InstrumentMarket.TPEX
    assert record.trade_date.isoformat() == "2026-04-09"
    assert record.foreign_buy_volume == 1700718
    assert record.foreign_sell_volume == 958982
    assert record.foreign_net_volume == 741736
    assert record.investment_trust_buy_volume == 654049
    assert record.investment_trust_sell_volume == 10000
    assert record.investment_trust_net_volume == 644049
    assert record.dealer_buy_volume == 51283
    assert record.dealer_sell_volume == 198068
    assert record.dealer_net_volume == -146785
    assert record.three_institutions_net_volume == 1239000


def test_tpex_margin_short_adapter_normalizes_balance_rows(monkeypatch):
    fixed_now = datetime(2026, 4, 10, 5, 35, 0, tzinfo=dt_timezone.utc)

    def fake_urlopen(url, timeout):
        assert url == TPEX_MAINBOARD_MARGIN_BALANCE_URL
        assert timeout == 30
        return _fixture_response("tpex_mainboard_margin_balance.json")

    monkeypatch.setattr("apps.tw_chip.adapters.urlopen", fake_urlopen)

    records = TpexMarginShortBalanceAdapter(clock=lambda: fixed_now).fetch_normalized_records()
    records_by_symbol = {record.symbol: record for record in records}

    assert len(records) == 2
    record = records_by_symbol["6488"]
    assert record.market == InstrumentMarket.TPEX
    assert record.trade_date.isoformat() == "2026-04-09"
    assert record.margin_purchase_volume == 53
    assert record.margin_sale_volume == 281
    assert record.cash_redemption_volume == 0
    assert record.margin_balance_previous == 4034
    assert record.margin_balance == 3806
    assert record.margin_quota == 119528
    assert record.short_sale_volume == 5
    assert record.short_covering_volume == 4
    assert record.stock_redemption_volume == 0
    assert record.short_balance_previous == 49
    assert record.short_balance == 50
    assert record.short_quota == 119528
    assert record.offsetting_volume == 1
