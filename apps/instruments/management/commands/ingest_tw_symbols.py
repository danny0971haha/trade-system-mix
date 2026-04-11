from __future__ import annotations

from django.core.management.base import BaseCommand
from django.db import transaction

from apps.instruments.adapters import TpexInstrumentAdapter, TwseInstrumentAdapter
from apps.instruments.models import Instrument
from apps.instruments.utils import NormalizedInstrumentRecord, instrument_record_to_json


class Command(BaseCommand):
    help = "Ingest Taiwan TWSE and TPEx instrument master data"

    def add_arguments(self, parser) -> None:
        parser.add_argument("--dry-run", action="store_true", help="Normalize provider payloads without writing data")

    def handle(self, *args, **options):
        dry_run = options["dry_run"]
        twse_records = TwseInstrumentAdapter().fetch_normalized_records()
        tpex_records = TpexInstrumentAdapter().fetch_normalized_records()

        self.stdout.write(self.style.SUCCESS(f"TWSE normalized count: {len(twse_records)}"))
        self.stdout.write(self.style.SUCCESS(f"TPEx normalized count: {len(tpex_records)}"))

        for label, records in (("TWSE", twse_records), ("TPEx", tpex_records)):
            self._write_samples(label, records)

        if dry_run:
            self.stdout.write(self.style.WARNING("Dry-run mode enabled; no database writes were performed."))
            return

        persisted_count = self._persist_records(twse_records + tpex_records)
        self.stdout.write(self.style.SUCCESS(f"Persisted {persisted_count} instruments."))

    def _write_samples(self, label: str, records: list[NormalizedInstrumentRecord]) -> None:
        self.stdout.write(f"{label} sample records:")
        for record in records[:3]:
            self.stdout.write(instrument_record_to_json(record))

    @transaction.atomic
    def _persist_records(self, records: list[NormalizedInstrumentRecord]) -> int:
        for record in records:
            Instrument.objects.update_or_create(
                symbol=record.symbol,
                market=record.market,
                defaults={
                    "name_zh": record.name_zh,
                    "asset_type": record.asset_type,
                    "pe_ratio": record.pe_ratio,
                    "pb_ratio": record.pb_ratio,
                    "dividend_yield": record.dividend_yield,
                    "source": record.source,
                    "fetched_at": record.fetched_at,
                    "effective_date": record.effective_date,
                },
            )
        return len(records)
