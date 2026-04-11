from django.db import models

from apps.instruments.models import Instrument


class AdjustmentBasis(models.TextChoices):
    NONE = "none", "Unadjusted"


class FreshnessStatus(models.TextChoices):
    FRESH = "fresh", "Fresh"
    DELAYED = "delayed", "Delayed"
    STALE = "stale", "Stale"


class DailyBar(models.Model):
    instrument = models.ForeignKey(Instrument, on_delete=models.CASCADE, related_name="daily_bars")
    trade_date = models.DateField()
    open_price = models.DecimalField(max_digits=12, decimal_places=4)
    high_price = models.DecimalField(max_digits=12, decimal_places=4)
    low_price = models.DecimalField(max_digits=12, decimal_places=4)
    close_price = models.DecimalField(max_digits=12, decimal_places=4)
    volume = models.BigIntegerField()
    turnover_value = models.BigIntegerField()
    source = models.CharField(max_length=64)
    fetched_at = models.DateTimeField()
    adjustment_basis = models.CharField(
        max_length=16,
        choices=AdjustmentBasis.choices,
        default=AdjustmentBasis.NONE,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "market_data_daily_bar"
        ordering = ["instrument_id", "trade_date"]
        constraints = [
            models.UniqueConstraint(fields=["instrument", "trade_date"], name="uniq_daily_bar_instrument_trade_date")
        ]

    def __str__(self) -> str:
        return f"{self.instrument.market}:{self.instrument.symbol} {self.trade_date.isoformat()}"


class QuoteSnapshot(models.Model):
    instrument = models.ForeignKey(Instrument, on_delete=models.CASCADE, related_name="quote_snapshots")
    last_price = models.DecimalField(max_digits=12, decimal_places=4, null=True, blank=True)
    open_price = models.DecimalField(max_digits=12, decimal_places=4, null=True, blank=True)
    high_price = models.DecimalField(max_digits=12, decimal_places=4, null=True, blank=True)
    low_price = models.DecimalField(max_digits=12, decimal_places=4, null=True, blank=True)
    volume = models.BigIntegerField(null=True, blank=True)
    quote_date = models.DateField(null=True, blank=True)
    quote_time = models.TimeField(null=True, blank=True)
    source = models.CharField(max_length=64)
    fetched_at = models.DateTimeField()
    freshness_status = models.CharField(max_length=16, choices=FreshnessStatus.choices)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "market_data_quote_snapshot"
        ordering = ["instrument_id"]
        constraints = [
            models.UniqueConstraint(
                fields=["instrument", "source"],
                name="uniq_quote_snapshot_instrument_source",
            )
        ]

    def __str__(self) -> str:
        return (
            f"{self.instrument.market}:{self.instrument.symbol} "
            f"{self.freshness_status}@{self.fetched_at.isoformat()}"
        )
