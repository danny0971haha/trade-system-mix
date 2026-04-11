from datetime import datetime, timezone as dt_timezone
from pathlib import Path
from urllib.parse import parse_qs, urlparse
import io

import pytest
from django.core.management import call_command
from django.utils import timezone

from apps.instruments.models import Instrument, InstrumentAssetType, InstrumentMarket
from apps.market_data.adapters import TwseSnapshotAdapter as RealTwseSnapshotAdapter
from apps.market_data.models import QuoteSnapshot


FIXTURES_DIR = Path(__file__).resolve().parents[1] / "fixtures"


def _fixture_response(name: str):
    return io.StringIO((FIXTURES_DIR / name).read_text(encoding="utf-8"))


@pytest.mark.django_db
def test_ingest_tw_snapshots_dry_run_prints_counts_and_samples(monkeypatch, capsys):
    fixed_now = datetime(2026, 4, 10, 5, 35, 0, tzinfo=dt_timezone.utc)

    def fake_urlopen(url, timeout):
        assert timeout == 30
        query = parse_qs(urlparse(url).query)
        assert set(query["ex_ch"][0].split("|")) == {
            "tse_2330.tw",
            "otc_2330.tw",
            "tse_6488.tw",
            "otc_6488.tw",
        }
        return _fixture_response("twse_mis_snapshot_2330_6488.json")

    def fail_if_persisted(*args, **kwargs):
        raise AssertionError("Dry-run should not persist data")

    monkeypatch.setattr("apps.market_data.adapters.urlopen", fake_urlopen)
    monkeypatch.setattr(
        "apps.market_data.management.commands.ingest_tw_snapshots.TwseSnapshotAdapter",
        lambda: RealTwseSnapshotAdapter(clock=lambda: fixed_now),
    )
    monkeypatch.setattr(
        "apps.market_data.management.commands.ingest_tw_snapshots.Command._persist_records",
        fail_if_persisted,
    )

    call_command("ingest_tw_snapshots", "--symbols", "2330,6488", "--dry-run")

    output = capsys.readouterr().out
    assert "Normalized Taiwan snapshot count: 2" in output
    assert "Market counts:" in output
    assert "TWSE: 1" in output
    assert "TPEX: 1" in output
    assert "Sample normalized snapshots:" in output
    assert '"symbol": "6488"' in output
    assert '"symbol": "2330"' in output
    assert '"freshness_status": "fresh"' in output
    assert '"freshness_status": "delayed"' in output
    assert "Dry-run mode enabled; no database writes were performed." in output
    assert QuoteSnapshot.objects.count() == 0


@pytest.mark.django_db
def test_ingest_tw_snapshots_persists_idempotently(monkeypatch, capsys):
    fixed_now = datetime(2026, 4, 10, 5, 35, 0, tzinfo=dt_timezone.utc)

    twse_instrument = Instrument.objects.create(
        symbol="2330",
        name_zh="台積電",
        market=InstrumentMarket.TWSE,
        asset_type=InstrumentAssetType.STOCK,
        source="fixture",
        fetched_at=timezone.now(),
        effective_date=timezone.localdate(),
    )
    tpex_instrument = Instrument.objects.create(
        symbol="6488",
        name_zh="環球晶",
        market=InstrumentMarket.TPEX,
        asset_type=InstrumentAssetType.STOCK,
        source="fixture",
        fetched_at=timezone.now(),
        effective_date=timezone.localdate(),
    )

    def fake_urlopen(url, timeout):
        assert timeout == 30
        return _fixture_response("twse_mis_snapshot_2330_6488.json")

    monkeypatch.setattr("apps.market_data.adapters.urlopen", fake_urlopen)
    monkeypatch.setattr(
        "apps.market_data.management.commands.ingest_tw_snapshots.TwseSnapshotAdapter",
        lambda: RealTwseSnapshotAdapter(clock=lambda: fixed_now),
    )

    call_command("ingest_tw_snapshots", "--symbols", "2330,6488")
    call_command("ingest_tw_snapshots", "--symbols", "2330,6488")

    output = capsys.readouterr().out
    assert "Persisted 2 Taiwan snapshots." in output
    assert QuoteSnapshot.objects.count() == 2

    twse_snapshot = QuoteSnapshot.objects.get(instrument=twse_instrument, source="twse_mis_snapshot")
    assert str(twse_snapshot.last_price) == "952.0000"
    assert twse_snapshot.freshness_status == "fresh"

    tpex_snapshot = QuoteSnapshot.objects.get(instrument=tpex_instrument, source="twse_mis_snapshot")
    assert tpex_snapshot.last_price is None
    assert tpex_snapshot.freshness_status == "delayed"
