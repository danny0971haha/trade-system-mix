from datetime import datetime, timezone as dt_timezone
from pathlib import Path
import io

import pytest
from django.core.management import call_command
from django.utils import timezone

from apps.instruments.models import Instrument, InstrumentAssetType, InstrumentMarket
from apps.tw_chip.adapters import (
    TpexInstitutionalFlowAdapter as RealTpexInstitutionalFlowAdapter,
    TpexMarginShortBalanceAdapter as RealTpexMarginShortBalanceAdapter,
    TwseInstitutionalFlowAdapter as RealTwseInstitutionalFlowAdapter,
    TwseMarginShortBalanceAdapter as RealTwseMarginShortBalanceAdapter,
)
from apps.tw_chip.models import InstitutionalFlow, MarginShortBalance


FIXTURES_DIR = Path(__file__).resolve().parents[1] / "fixtures"


def _fixture_response(name: str):
    return io.StringIO((FIXTURES_DIR / name).read_text(encoding="utf-8"))


def _fixture_name_from_url(url: str) -> str:
    if "rwd/zh/fund/T86" in url:
        return "twse_t86_20260410.json"
    if "exchangeReport/MI_MARGN" in url:
        return "twse_mi_margn_20260410.json"
    if url.endswith("tpex_3insti_daily_trading"):
        return "tpex_3insti_daily_trading.json"
    if url.endswith("tpex_mainboard_margin_balance"):
        return "tpex_mainboard_margin_balance.json"
    raise AssertionError(f"Unexpected URL: {url}")


@pytest.mark.django_db
def test_ingest_tw_chip_dry_run_prints_counts_and_samples(monkeypatch, capsys):
    fixed_now = datetime(2026, 4, 10, 5, 35, 0, tzinfo=dt_timezone.utc)

    def fake_urlopen(url, timeout):
        assert timeout == 30
        return _fixture_response(_fixture_name_from_url(url))

    def fail_if_persisted(*args, **kwargs):
        raise AssertionError("Dry-run should not persist data")

    monkeypatch.setattr("apps.tw_chip.adapters.urlopen", fake_urlopen)
    monkeypatch.setattr(
        "apps.tw_chip.management.commands.ingest_tw_chip.TwseInstitutionalFlowAdapter",
        lambda: RealTwseInstitutionalFlowAdapter(clock=lambda: fixed_now),
    )
    monkeypatch.setattr(
        "apps.tw_chip.management.commands.ingest_tw_chip.TwseMarginShortBalanceAdapter",
        lambda: RealTwseMarginShortBalanceAdapter(clock=lambda: fixed_now),
    )
    monkeypatch.setattr(
        "apps.tw_chip.management.commands.ingest_tw_chip.TpexInstitutionalFlowAdapter",
        lambda: RealTpexInstitutionalFlowAdapter(clock=lambda: fixed_now),
    )
    monkeypatch.setattr(
        "apps.tw_chip.management.commands.ingest_tw_chip.TpexMarginShortBalanceAdapter",
        lambda: RealTpexMarginShortBalanceAdapter(clock=lambda: fixed_now),
    )
    monkeypatch.setattr(
        "apps.tw_chip.management.commands.ingest_tw_chip.Command._persist_institutional_records",
        fail_if_persisted,
    )
    monkeypatch.setattr(
        "apps.tw_chip.management.commands.ingest_tw_chip.Command._persist_margin_records",
        fail_if_persisted,
    )

    call_command("ingest_tw_chip", "--symbol", "2330", "--dry-run")

    output = capsys.readouterr().out
    assert "Institutional flow normalized count for 2330: 1" in output
    assert "Margin/short normalized count for 2330: 1" in output
    assert "Institutional flow samples:" in output
    assert '"symbol": "2330"' in output
    assert '"three_institutions_net_volume": 20556375' in output
    assert "Margin/short samples:" in output
    assert '"margin_balance": 26797' in output
    assert "Dry-run mode enabled; no database writes were performed." in output
    assert InstitutionalFlow.objects.count() == 0
    assert MarginShortBalance.objects.count() == 0


@pytest.mark.django_db
def test_ingest_tw_chip_persists_idempotently(monkeypatch, capsys):
    fixed_now = datetime(2026, 4, 10, 5, 35, 0, tzinfo=dt_timezone.utc)
    instrument = Instrument.objects.create(
        symbol="2330",
        name_zh="台積電",
        market=InstrumentMarket.TWSE,
        asset_type=InstrumentAssetType.STOCK,
        source="fixture",
        fetched_at=timezone.now(),
        effective_date=timezone.localdate(),
    )

    def fake_urlopen(url, timeout):
        assert timeout == 30
        return _fixture_response(_fixture_name_from_url(url))

    monkeypatch.setattr("apps.tw_chip.adapters.urlopen", fake_urlopen)
    monkeypatch.setattr(
        "apps.tw_chip.management.commands.ingest_tw_chip.TwseInstitutionalFlowAdapter",
        lambda: RealTwseInstitutionalFlowAdapter(clock=lambda: fixed_now),
    )
    monkeypatch.setattr(
        "apps.tw_chip.management.commands.ingest_tw_chip.TwseMarginShortBalanceAdapter",
        lambda: RealTwseMarginShortBalanceAdapter(clock=lambda: fixed_now),
    )
    monkeypatch.setattr(
        "apps.tw_chip.management.commands.ingest_tw_chip.TpexInstitutionalFlowAdapter",
        lambda: RealTpexInstitutionalFlowAdapter(clock=lambda: fixed_now),
    )
    monkeypatch.setattr(
        "apps.tw_chip.management.commands.ingest_tw_chip.TpexMarginShortBalanceAdapter",
        lambda: RealTpexMarginShortBalanceAdapter(clock=lambda: fixed_now),
    )

    call_command("ingest_tw_chip", "--symbol", "2330")
    call_command("ingest_tw_chip", "--symbol", "2330")

    output = capsys.readouterr().out
    assert "Persisted 1 institutional flow rows and 1 margin/short rows for 2330." in output
    assert InstitutionalFlow.objects.count() == 1
    assert MarginShortBalance.objects.count() == 1

    flow = InstitutionalFlow.objects.get(instrument=instrument, trade_date="2026-04-10")
    assert flow.foreign_net_volume == 18393485
    assert flow.three_institutions_net_volume == 20556375

    margin = MarginShortBalance.objects.get(instrument=instrument, trade_date="2026-04-10")
    assert margin.margin_balance == 26797
    assert margin.short_balance == 39
