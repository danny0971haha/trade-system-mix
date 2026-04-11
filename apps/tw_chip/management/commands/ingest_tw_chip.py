from __future__ import annotations

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.instruments.models import Instrument
from apps.tw_chip.adapters import (
    TpexInstitutionalFlowAdapter,
    TpexMarginShortBalanceAdapter,
    TwseInstitutionalFlowAdapter,
    TwseMarginShortBalanceAdapter,
)
from apps.tw_chip.models import InstitutionalFlow, MarginShortBalance
from apps.tw_chip.utils import (
    NormalizedInstitutionalFlowRecord,
    NormalizedMarginShortBalanceRecord,
    institutional_flow_record_to_json,
    margin_short_balance_record_to_json,
)


class Command(BaseCommand):
    help = "Ingest Taiwan institutional flow and margin/short balance for a single symbol"

    def add_arguments(self, parser) -> None:
        parser.add_argument("--symbol", required=True, help="Taiwan symbol to ingest")
        parser.add_argument("--dry-run", action="store_true", help="Normalize source payloads without writing data")

    def handle(self, *args, **options):
        symbol = options["symbol"].strip()
        if not symbol:
            raise CommandError("A Taiwan symbol is required.")

        dry_run = options["dry_run"]
        institutional_records = self._records_for_symbol(symbol, self._fetch_institutional_records())
        margin_records = self._records_for_symbol(symbol, self._fetch_margin_records())

        if not institutional_records and not margin_records:
            raise CommandError(f"No Taiwan chip data found for symbol {symbol}.")

        self.stdout.write(
            self.style.SUCCESS(f"Institutional flow normalized count for {symbol}: {len(institutional_records)}")
        )
        self.stdout.write(self.style.SUCCESS(f"Margin/short normalized count for {symbol}: {len(margin_records)}"))
        self.stdout.write("Institutional flow samples:")
        for record in institutional_records[:3]:
            self.stdout.write(institutional_flow_record_to_json(record))
        self.stdout.write("Margin/short samples:")
        for record in margin_records[:3]:
            self.stdout.write(margin_short_balance_record_to_json(record))

        if dry_run:
            self.stdout.write(self.style.WARNING("Dry-run mode enabled; no database writes were performed."))
            return

        instruments_by_key = self._get_instruments(institutional_records=institutional_records, margin_records=margin_records)
        persisted_institutional_count = self._persist_institutional_records(
            records=institutional_records,
            instruments_by_key=instruments_by_key,
        )
        persisted_margin_count = self._persist_margin_records(
            records=margin_records,
            instruments_by_key=instruments_by_key,
        )
        self.stdout.write(
            self.style.SUCCESS(
                f"Persisted {persisted_institutional_count} institutional flow rows and "
                f"{persisted_margin_count} margin/short rows for {symbol}."
            )
        )

    def _fetch_institutional_records(self) -> list[NormalizedInstitutionalFlowRecord]:
        return TwseInstitutionalFlowAdapter().fetch_normalized_records() + TpexInstitutionalFlowAdapter().fetch_normalized_records()

    def _fetch_margin_records(self) -> list[NormalizedMarginShortBalanceRecord]:
        return TwseMarginShortBalanceAdapter().fetch_normalized_records() + TpexMarginShortBalanceAdapter().fetch_normalized_records()

    def _records_for_symbol(self, symbol: str, records: list[NormalizedInstitutionalFlowRecord | NormalizedMarginShortBalanceRecord]):
        return [record for record in records if record.symbol == symbol]

    def _get_instruments(
        self,
        *,
        institutional_records: list[NormalizedInstitutionalFlowRecord],
        margin_records: list[NormalizedMarginShortBalanceRecord],
    ) -> dict[tuple[str, str], Instrument]:
        requested_keys = {
            (record.market, record.symbol)
            for record in [*institutional_records, *margin_records]
        }
        instruments = Instrument.objects.filter(symbol__in={symbol for _, symbol in requested_keys})
        instruments_by_key = {(instrument.market, instrument.symbol): instrument for instrument in instruments}
        missing_keys = sorted(requested_keys - set(instruments_by_key))
        if missing_keys:
            missing_text = ", ".join(f"{market}:{symbol}" for market, symbol in missing_keys)
            raise CommandError(f"Instrument records not found for: {missing_text}")
        return instruments_by_key

    @transaction.atomic
    def _persist_institutional_records(
        self,
        *,
        records: list[NormalizedInstitutionalFlowRecord],
        instruments_by_key: dict[tuple[str, str], Instrument],
    ) -> int:
        for record in records:
            InstitutionalFlow.objects.update_or_create(
                instrument=instruments_by_key[(record.market, record.symbol)],
                trade_date=record.trade_date,
                defaults={
                    "foreign_buy_volume": record.foreign_buy_volume,
                    "foreign_sell_volume": record.foreign_sell_volume,
                    "foreign_net_volume": record.foreign_net_volume,
                    "investment_trust_buy_volume": record.investment_trust_buy_volume,
                    "investment_trust_sell_volume": record.investment_trust_sell_volume,
                    "investment_trust_net_volume": record.investment_trust_net_volume,
                    "dealer_buy_volume": record.dealer_buy_volume,
                    "dealer_sell_volume": record.dealer_sell_volume,
                    "dealer_net_volume": record.dealer_net_volume,
                    "three_institutions_net_volume": record.three_institutions_net_volume,
                    "source": record.source,
                    "fetched_at": record.fetched_at,
                },
            )
        return len(records)

    @transaction.atomic
    def _persist_margin_records(
        self,
        *,
        records: list[NormalizedMarginShortBalanceRecord],
        instruments_by_key: dict[tuple[str, str], Instrument],
    ) -> int:
        for record in records:
            MarginShortBalance.objects.update_or_create(
                instrument=instruments_by_key[(record.market, record.symbol)],
                trade_date=record.trade_date,
                defaults={
                    "margin_purchase_volume": record.margin_purchase_volume,
                    "margin_sale_volume": record.margin_sale_volume,
                    "cash_redemption_volume": record.cash_redemption_volume,
                    "margin_balance_previous": record.margin_balance_previous,
                    "margin_balance": record.margin_balance,
                    "margin_quota": record.margin_quota,
                    "short_sale_volume": record.short_sale_volume,
                    "short_covering_volume": record.short_covering_volume,
                    "stock_redemption_volume": record.stock_redemption_volume,
                    "short_balance_previous": record.short_balance_previous,
                    "short_balance": record.short_balance,
                    "short_quota": record.short_quota,
                    "offsetting_volume": record.offsetting_volume,
                    "source": record.source,
                    "fetched_at": record.fetched_at,
                },
            )
        return len(records)
