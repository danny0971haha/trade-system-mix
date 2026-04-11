from django.db import models

from apps.instruments.models import Instrument


class BacktestStrategyType(models.TextChoices):
    SMA_CROSSOVER = "sma_crossover", "SMA Crossover"
    RSI_OVERSOLD = "rsi_oversold", "RSI Oversold"
    MACD_SIGNAL = "macd_signal", "MACD Signal"
    CUSTOM = "custom", "Custom"


class BacktestStrategy(models.Model):
    name = models.CharField(max_length=128, unique=True)
    strategy_type = models.CharField(max_length=32, choices=BacktestStrategyType.choices)
    description = models.TextField(blank=True, default="")
    parameters = models.JSONField(default=dict)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "backtesting_strategy"
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.name} ({self.strategy_type})"


class BacktestRun(models.Model):
    strategy = models.ForeignKey(BacktestStrategy, on_delete=models.CASCADE, related_name="runs")
    instrument = models.ForeignKey(Instrument, on_delete=models.CASCADE, related_name="backtest_runs")
    start_date = models.DateField()
    end_date = models.DateField()
    initial_capital = models.DecimalField(max_digits=18, decimal_places=2)
    final_capital = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    total_return_pct = models.DecimalField(max_digits=10, decimal_places=4, null=True, blank=True)
    max_drawdown_pct = models.DecimalField(max_digits=10, decimal_places=4, null=True, blank=True)
    sharpe_ratio = models.DecimalField(max_digits=8, decimal_places=4, null=True, blank=True)
    total_trades = models.PositiveIntegerField(default=0)
    win_rate = models.DecimalField(max_digits=6, decimal_places=4, null=True, blank=True)
    status = models.CharField(
        max_length=16,
        choices=[("pending", "Pending"), ("running", "Running"), ("completed", "Completed"), ("failed", "Failed")],
        default="pending",
    )
    error_message = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "backtesting_run"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.strategy}:{self.instrument} {self.start_date}→{self.end_date}"


class BacktestTrade(models.Model):
    run = models.ForeignKey(BacktestRun, on_delete=models.CASCADE, related_name="trades")
    entry_date = models.DateField()
    exit_date = models.DateField(null=True, blank=True)
    entry_price = models.DecimalField(max_digits=12, decimal_places=4)
    exit_price = models.DecimalField(max_digits=12, decimal_places=4, null=True, blank=True)
    quantity = models.PositiveIntegerField()
    side = models.CharField(max_length=4, choices=[("buy", "Buy"), ("sell", "Sell")])
    pnl = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    pnl_pct = models.DecimalField(max_digits=10, decimal_places=4, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "backtesting_trade"
        ordering = ["entry_date"]

    def __str__(self) -> str:
        return f"{self.run}:{self.side} {self.entry_date} {self.quantity}@{self.entry_price}"
