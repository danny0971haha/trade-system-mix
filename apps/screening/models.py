from django.db import models

from apps.instruments.models import Instrument


class ScreeningOperator(models.TextChoices):
    GT = "gt", "Greater Than"
    GTE = "gte", "Greater Than or Equal"
    LT = "lt", "Less Than"
    LTE = "lte", "Less Than or Equal"
    EQ = "eq", "Equal"
    NEQ = "neq", "Not Equal"


class ScreeningField(models.TextChoices):
    PE_RATIO = "pe_ratio", "P/E Ratio"
    PB_RATIO = "pb_ratio", "P/B Ratio"
    DIVIDEND_YIELD = "dividend_yield", "Dividend Yield"
    MARKET_CAP = "market_cap", "Market Cap"
    LAST_PRICE = "last_price", "Last Price"
    PRICE_CHANGE_1D = "price_change_1d", "Price Change 1D (%)"
    VOLUME = "volume", "Volume"
    RSI_14 = "rsi_14", "RSI (14)"
    SMA_20 = "sma_20", "SMA (20)"
    SMA_60 = "sma_60", "SMA (60)"


class ScreeningRule(models.Model):
    name = models.CharField(max_length=128, unique=True)
    description = models.TextField(blank=True, default="")
    market = models.CharField(max_length=8, choices=[
        ("TWSE", "Taiwan Stock Exchange"),
        ("TPEX", "Taipei Exchange"),
        ("NYSE", "New York Stock Exchange"),
        ("NASDAQ", "NASDAQ"),
        ("ALL", "All Markets"),
    ], default="ALL")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "screening_rule"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class ScreeningCondition(models.Model):
    rule = models.ForeignKey(ScreeningRule, on_delete=models.CASCADE, related_name="conditions")
    field = models.CharField(max_length=32, choices=ScreeningField.choices)
    operator = models.CharField(max_length=4, choices=ScreeningOperator.choices)
    value = models.DecimalField(max_digits=18, decimal_places=4)

    class Meta:
        db_table = "screening_condition"
        ordering = ["id"]

    def __str__(self) -> str:
        return f"{self.field} {self.operator} {self.value}"


class ScreeningResult(models.Model):
    rule = models.ForeignKey(ScreeningRule, on_delete=models.CASCADE, related_name="results")
    instrument = models.ForeignKey(Instrument, on_delete=models.CASCADE, related_name="screening_results")
    matched_at = models.DateTimeField(auto_now_add=True)
    matched_values = models.JSONField(default=dict)

    class Meta:
        db_table = "screening_result"
        ordering = ["-matched_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["rule", "instrument"],
                name="uniq_screening_result_rule_instrument",
            )
        ]

    def __str__(self) -> str:
        return f"{self.rule}:{self.instrument}"
