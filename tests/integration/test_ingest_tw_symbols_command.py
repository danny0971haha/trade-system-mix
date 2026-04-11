from pathlib import Path
import io

from django.core.management import call_command


FIXTURES_DIR = Path(__file__).resolve().parents[1] / "fixtures"


def _fixture_response(name: str):
    return io.StringIO((FIXTURES_DIR / name).read_text(encoding="utf-8"))


def test_ingest_tw_symbols_dry_run_prints_counts_and_samples(monkeypatch, capsys):
    def fake_urlopen(url, timeout):
        assert timeout == 30
        if url.endswith("BWIBBU_d"):
            return _fixture_response("twse_bwibbu_d.json")
        if url.endswith("tpex_securities"):
            return _fixture_response("tpex_securities.json")
        if url.endswith("tpex_mainboard_peratio_analysis"):
            return _fixture_response("tpex_mainboard_peratio_analysis.json")
        raise AssertionError(f"Unexpected URL: {url}")

    def fail_if_persisted(*args, **kwargs):
        raise AssertionError("Dry-run should not persist data")

    monkeypatch.setattr("apps.instruments.adapters.urlopen", fake_urlopen)
    monkeypatch.setattr(
        "apps.instruments.management.commands.ingest_tw_symbols.Command._persist_records",
        fail_if_persisted,
    )

    call_command("ingest_tw_symbols", "--dry-run")

    output = capsys.readouterr().out
    assert "TWSE normalized count: 2" in output
    assert "TPEx normalized count: 2" in output
    assert "TWSE sample records:" in output
    assert '"symbol": "2330"' in output
    assert "TPEx sample records:" in output
    assert '"symbol": "6488"' in output
    assert "Dry-run mode enabled; no database writes were performed." in output
