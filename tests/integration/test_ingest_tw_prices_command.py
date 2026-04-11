from pathlib import Path
from urllib.parse import parse_qs, urlparse
import io

import pytest
from django.core.management import call_command
from django.utils import timezone

from apps.instruments.models import Instrument, InstrumentAssetType, InstrumentMarket
from apps.market_data.models import DailyBar
from tests.support import fixture_response


def _fixture_name_from_url(url: str) -> str:
    query = parse_qs(urlparse(url).query)
    request_date = query["date"][0]
    if request_date == "20260401":
        return "twse_stock_day_2330_202604.json"
    if request_date == "20260301":
        return "twse_stock_day_2330_202603.json"
    return "twse_stock_day_empty.json"


@pytest.mark.django_db
def test_ingest_tw_prices_dry_run_prints_counts_and_samples(monkeypatch, capsys):
    Instrument.objects.create(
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
        assert "stockNo=2330" in url
        return fixture_response(_fixture_name_from_url(url))

    def fail_if_persisted(*args, **kwargs):
        raise AssertionError("Dry-run should not persist data")

    monkeypatch.setattr("apps.market_data.adapters.urlopen", fake_urlopen)
    monkeypatch.setattr(
        "apps.market_data.management.commands.ingest_tw_prices.Command._persist_records",
        fail_if_persisted,
    )

    call_command("ingest_tw_prices", "--symbol", "2330", "--dry-run")

    output = capsys.readouterr().out
    assert "TWSE normalized daily bar count for 2330: 4" in output
    assert "Symbol: TWSE:2330" in output
    assert "Sample normalized daily bars:" in output
    assert '"trade_date": "2026-03-03"' in output
    assert '"trade_date": "2026-03-04"' in output
    assert '"trade_date": "2026-04-01"' in output
    assert "Dry-run mode enabled; no database writes were performed." in output
    assert DailyBar.objects.count() == 0


@pytest.mark.django_db
def test_ingest_tw_prices_persists_idempotently(monkeypatch, capsys):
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
        return fixture_response(_fixture_name_from_url(url))

    monkeypatch.setattr("apps.market_data.adapters.urlopen", fake_urlopen)

    call_command("ingest_tw_prices", "--symbol", "2330")
    call_command("ingest_tw_prices", "--symbol", "2330")

    output = capsys.readouterr().out
    assert "Persisted 4 daily bars for 2330." in output
    assert DailyBar.objects.count() == 4

    first_bar = DailyBar.objects.get(instrument=instrument, trade_date="2026-03-03")
    assert str(first_bar.close_price) == "1010.0000"
    assert first_bar.volume == 45234567
