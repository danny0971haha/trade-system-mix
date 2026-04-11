from datetime import datetime
from decimal import Decimal
from pathlib import Path
from urllib.parse import parse_qs, urlparse
import io

from apps.market_data.adapters import TWSE_MIS_SNAPSHOT_URL, TwseSnapshotAdapter
from apps.market_data.utils import classify_tw_snapshot_freshness


FIXTURES_DIR = Path(__file__).resolve().parents[1] / "fixtures"


def _fixture_response(name: str):
    return io.StringIO((FIXTURES_DIR / name).read_text(encoding="utf-8"))


def test_tw_snapshot_adapter_normalizes_twse_and_tpex_symbols_with_channel_fallback(monkeypatch):
    fixed_now = datetime.fromisoformat("2026-04-10T13:35:00+08:00")

    def fake_urlopen(url, timeout):
        assert url.startswith(TWSE_MIS_SNAPSHOT_URL)
        query = parse_qs(urlparse(url).query)
        assert set(query["ex_ch"][0].split("|")) == {
            "tse_2330.tw",
            "otc_2330.tw",
            "tse_6488.tw",
            "otc_6488.tw",
            "tse_1101.tw",
            "otc_1101.tw",
        }
        assert query["json"] == ["1"]
        assert query["delay"] == ["0"]
        assert timeout == 30
        return _fixture_response("twse_mis_snapshot_mixed.json")

    monkeypatch.setattr("apps.market_data.adapters.urlopen", fake_urlopen)

    records = TwseSnapshotAdapter(clock=lambda: fixed_now).fetch_normalized_records(symbols=["2330", "6488", "1101"])
    records_by_key = {(record.market, record.symbol): record for record in records}

    assert len(records) == 3

    twse_record = records_by_key[("TWSE", "2330")]
    assert twse_record.name_zh == "台積電"
    assert twse_record.full_name_zh == "台灣積體電路製造股份有限公司"
    assert twse_record.last_price == Decimal("952.0")
    assert twse_record.open_price == Decimal("950.0")
    assert twse_record.high_price == Decimal("955.0")
    assert twse_record.low_price == Decimal("945.0")
    assert twse_record.volume == 123456
    assert twse_record.quote_date.isoformat() == "2026-04-10"
    assert twse_record.quote_time.isoformat() == "13:25:00"
    assert twse_record.freshness_status == "fresh"

    tpex_record = records_by_key[("TPEX", "6488")]
    assert tpex_record.name_zh == "環球晶"
    assert tpex_record.last_price is None
    assert tpex_record.volume is None
    assert tpex_record.freshness_status == "delayed"

    stale_record = records_by_key[("TWSE", "1101")]
    assert stale_record.last_price == Decimal("40.5")
    assert stale_record.freshness_status == "stale"


def test_classify_tw_snapshot_freshness_rules_cover_fresh_delayed_and_stale():
    fetched_at = datetime.fromisoformat("2026-04-10T13:35:00+08:00")

    assert (
        classify_tw_snapshot_freshness(
            quote_date=datetime(2026, 4, 10).date(),
            quote_time=datetime.strptime("13:20:00", "%H:%M:%S").time(),
            fetched_at=fetched_at,
        )
        == "fresh"
    )
    assert (
        classify_tw_snapshot_freshness(
            quote_date=datetime(2026, 4, 10).date(),
            quote_time=datetime.strptime("13:00:00", "%H:%M:%S").time(),
            fetched_at=fetched_at,
        )
        == "delayed"
    )
    assert (
        classify_tw_snapshot_freshness(
            quote_date=datetime(2026, 4, 9).date(),
            quote_time=datetime.strptime("13:00:00", "%H:%M:%S").time(),
            fetched_at=fetched_at,
        )
        == "stale"
    )
    assert classify_tw_snapshot_freshness(quote_date=None, quote_time=None, fetched_at=fetched_at) == "stale"
