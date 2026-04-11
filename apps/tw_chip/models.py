from django.db import models

from apps.instruments.models import Instrument


class InstitutionalFlow(models.Model):
    instrument = models.ForeignKey(Instrument, on_delete=models.CASCADE, related_name="institutional_flows")
    trade_date = models.DateField()
    foreign_buy_volume = models.BigIntegerField()
    foreign_sell_volume = models.BigIntegerField()
    foreign_net_volume = models.BigIntegerField()
    investment_trust_buy_volume = models.BigIntegerField()
    investment_trust_sell_volume = models.BigIntegerField()
    investment_trust_net_volume = models.BigIntegerField()
    dealer_buy_volume = models.BigIntegerField()
    dealer_sell_volume = models.BigIntegerField()
    dealer_net_volume = models.BigIntegerField()
    three_institutions_net_volume = models.BigIntegerField()
    source = models.CharField(max_length=64)
    fetched_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "tw_chip_institutional_flow"
        ordering = ["instrument_id", "trade_date"]
        constraints = [
            models.UniqueConstraint(
                fields=["instrument", "trade_date"],
                name="uniq_tw_chip_flow_instrument_trade_date",
            )
        ]

    def __str__(self) -> str:
        return f"{self.instrument.market}:{self.instrument.symbol} institutional {self.trade_date.isoformat()}"


class MarginShortBalance(models.Model):
    instrument = models.ForeignKey(Instrument, on_delete=models.CASCADE, related_name="margin_short_balances")
    trade_date = models.DateField()
    margin_purchase_volume = models.BigIntegerField()
    margin_sale_volume = models.BigIntegerField()
    cash_redemption_volume = models.BigIntegerField()
    margin_balance_previous = models.BigIntegerField()
    margin_balance = models.BigIntegerField()
    margin_quota = models.BigIntegerField()
    short_sale_volume = models.BigIntegerField()
    short_covering_volume = models.BigIntegerField()
    stock_redemption_volume = models.BigIntegerField()
    short_balance_previous = models.BigIntegerField()
    short_balance = models.BigIntegerField()
    short_quota = models.BigIntegerField()
    offsetting_volume = models.BigIntegerField(default=0)
    source = models.CharField(max_length=64)
    fetched_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "tw_chip_margin_short_balance"
        ordering = ["instrument_id", "trade_date"]
        constraints = [
            models.UniqueConstraint(
                fields=["instrument", "trade_date"],
                name="uniq_tw_chip_margin_instrument_trade_date",
            )
        ]

    def __str__(self) -> str:
        return f"{self.instrument.market}:{self.instrument.symbol} margin {self.trade_date.isoformat()}"
