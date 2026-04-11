from pathlib import Path

import io


FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"


def fixture_response(name: str):
    return io.StringIO((FIXTURES_DIR / name).read_text(encoding="utf-8"))