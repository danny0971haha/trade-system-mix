from __future__ import annotations

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.instruments.models import Instrument
from apps.market_data.adapters import TwseSnapshotAdapter
from apps.market_data.models import QuoteSnapshot
from apps.market_data.utils import NormalizedQuoteSnapshotRecord, quote_snapshot_record_to_json


def _parse_symbols(raw_symbols: str) -> list[str]:
    seen_symbols: set[str] = set()
    symbols: list[str] = []

    for value in raw_symbols.split(","):
        symbol = value.strip()
        if symbol and symbol not in seen_symbols:
            symbols.append(symbol)
            seen_symbols.add(symbol)

    return symbols


class Command(BaseCommand):
    help = "Ingest Taiwan delayed quote snapshots for TWSE and TPEx symbols"

    def add_arguments(self, parser) -> None:
        parser.add_argument("--symbols", required=True, help="Comma-separated Taiwan symbols to ingest")
        parser.add_argument("--dry-run", action="store_true", help="Normalize snapshot payloads without writing data")

    def handle(self, *args, **options):
        symbols = _parse_symbols(options["symbols"])
        if not symbols:
            raise CommandError("At least one Taiwan symbol is required.")

        dry_run = options["dry_run"]
        records = TwseSnapshotAdapter().fetch_normalized_records(symbols=symbols)

        self.stdout.write(self.style.SUCCESS(f"Normalized Taiwan snapshot count: {len(records)}"))
        self.stdout.write("Market counts:")
        for market, count in self._market_counts(records).items():
            self.stdout.write(f"{market}: {count}")

        self.stdout.write("Sample normalized snapshots:")
        for record in records[:3]:
            self.stdout.write(quote_snapshot_record_to_json(record))

        if dry_run:
            self.stdout.write(self.style.WARNING("Dry-run mode enabled; no database writes were performed."))
            return

        instruments_by_key = self._get_instruments(records)
        persisted_count = self._persist_records(records=records, instruments_by_key=instruments_by_key)
        self.stdout.write(self.style.SUCCESS(f"Persisted {persisted_count} Taiwan snapshots."))

    def _market_counts(self, records: list[NormalizedQuoteSnapshotRecord]) -> dict[str, int]:
        counts: dict[str, int] = {}
        for record in records:
            counts[record.market] = counts.get(record.market, 0) + 1
        return counts

    def _get_instruments(self, records: list[NormalizedQuoteSnapshotRecord]) -> dict[tuple[str, str], Instrument]:
        requested_keys = {(record.market, record.symbol) for record in records}
        instruments = Instrument.objects.filter(symbol__in={symbol for _, symbol in requested_keys})
        instruments_by_key = {(instrument.market, instrument.symbol): instrument for instrument in instruments}

        missing_keys = sorted(requested_keys - set(instruments_by_key))
        if missing_keys:
            missing_text = ", ".join(f"{market}:{symbol}" for market, symbol in missing_keys)
            raise CommandError(f"Instrument records not found for: {missing_text}")

        return instruments_by_key

    @transaction.atomic
    def _persist_records(
        self,
        *,
        records: list[NormalizedQuoteSnapshotRecord],
        instruments_by_key: dict[tuple[str, str], Instrument],
    ) -> int:
        for record in records:
            instrument = instruments_by_key[(record.market, record.symbol)]
            QuoteSnapshot.objects.update_or_create(
                instrument=instrument,
                source=record.source,
                defaults={
                    "last_price": record.last_price,
                    "open_price": record.open_price,
                    "high_price": record.high_price,
                    "low_price": record.low_price,
                    "volume": record.volume,
                    "quote_date": record.quote_date,
                    "quote_time": record.quote_time,
                    "fetched_at": record.fetched_at,
                    "freshness_status": record.freshness_status,
                },
            )

        return len(records)
