from __future__ import annotations

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.instruments.models import Instrument, InstrumentMarket
from apps.market_data.adapters import TwseDailyBarAdapter
from apps.market_data.models import DailyBar
from apps.market_data.utils import NormalizedDailyBarRecord, daily_bar_record_to_json


class Command(BaseCommand):
    help = "Ingest Taiwan TWSE daily historical bars for a single symbol"

    def add_arguments(self, parser) -> None:
        parser.add_argument("--symbol", required=True, help="Taiwan symbol to ingest from TWSE daily bars")
        parser.add_argument("--dry-run", action="store_true", help="Normalize monthly payloads without writing data")

    def handle(self, *args, **options):
        symbol = options["symbol"].strip()
        dry_run = options["dry_run"]
        records = TwseDailyBarAdapter().fetch_normalized_records(symbol=symbol)

        self.stdout.write(self.style.SUCCESS(f"TWSE normalized daily bar count for {symbol}: {len(records)}"))
        self.stdout.write(f"Symbol: {InstrumentMarket.TWSE}:{symbol}")
        self.stdout.write("Sample normalized daily bars:")
        for record in records[:3]:
            self.stdout.write(daily_bar_record_to_json(record))

        if dry_run:
            self.stdout.write(self.style.WARNING("Dry-run mode enabled; no database writes were performed."))
            return

        instrument = self._get_instrument(symbol)
        persisted_count = self._persist_records(instrument=instrument, records=records)
        self.stdout.write(f"Instrument: {instrument.market}:{instrument.symbol} {instrument.name_zh}")
        self.stdout.write(self.style.SUCCESS(f"Persisted {persisted_count} daily bars for {symbol}."))

    def _get_instrument(self, symbol: str) -> Instrument:
        try:
            return Instrument.objects.get(symbol=symbol, market=InstrumentMarket.TWSE)
        except Instrument.DoesNotExist as exc:
            raise CommandError(f"TWSE instrument not found for symbol {symbol}.") from exc

    @transaction.atomic
    def _persist_records(self, *, instrument: Instrument, records: list[NormalizedDailyBarRecord]) -> int:
        for record in records:
            DailyBar.objects.update_or_create(
                instrument=instrument,
                trade_date=record.trade_date,
                defaults={
                    "open_price": record.open_price,
                    "high_price": record.high_price,
                    "low_price": record.low_price,
                    "close_price": record.close_price,
                    "volume": record.volume,
                    "turnover_value": record.turnover_value,
                    "source": record.source,
                    "fetched_at": record.fetched_at,
                    "adjustment_basis": record.adjustment_basis,
                },
            )
        return len(records)
