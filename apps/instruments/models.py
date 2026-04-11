from django.db import models


class InstrumentMarket(models.TextChoices):
    TWSE = "TWSE", "Taiwan Stock Exchange"
    TPEX = "TPEX", "Taipei Exchange"
    NYSE = "NYSE", "New York Stock Exchange"
    NASDAQ = "NASDAQ", "NASDAQ"


class InstrumentAssetType(models.TextChoices):
    STOCK = "stock", "Stock"
    ETF = "etf", "ETF"


class Instrument(models.Model):
    symbol = models.CharField(max_length=16)
    name_zh = models.CharField(max_length=128)
    market = models.CharField(max_length=8, choices=InstrumentMarket.choices)
    asset_type = models.CharField(max_length=16, choices=InstrumentAssetType.choices)
    pe_ratio = models.DecimalField(max_digits=10, decimal_places=4, null=True, blank=True)
    pb_ratio = models.DecimalField(max_digits=10, decimal_places=4, null=True, blank=True)
    dividend_yield = models.DecimalField(max_digits=10, decimal_places=4, null=True, blank=True)
    source = models.CharField(max_length=64)
    fetched_at = models.DateTimeField()
    effective_date = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "instruments_instrument"
        constraints = [
            models.UniqueConstraint(fields=["symbol", "market"], name="uniq_instrument_symbol_market")
        ]
        ordering = ["market", "symbol"]

    def __str__(self) -> str:
        return f"{self.market}:{self.symbol} {self.name_zh}"
