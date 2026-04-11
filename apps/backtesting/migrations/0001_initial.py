from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True

    dependencies = [("instruments", "0001_initial")]

    operations = [
        migrations.CreateModel(
            name="BacktestStrategy",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=128, unique=True)),
                (
                    "strategy_type",
                    models.CharField(
                        choices=[
                            ("sma_crossover", "SMA Crossover"),
                            ("rsi_oversold", "RSI Oversold"),
                            ("macd_signal", "MACD Signal"),
                            ("custom", "Custom"),
                        ],
                        max_length=32,
                    ),
                ),
                ("description", models.TextField(blank=True, default="")),
                ("parameters", models.JSONField(default=dict)),
                ("is_active", models.BooleanField(default=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={"db_table": "backtesting_strategy", "ordering": ["name"]},
        ),
        migrations.CreateModel(
            name="BacktestRun",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("start_date", models.DateField()),
                ("end_date", models.DateField()),
                ("initial_capital", models.DecimalField(decimal_places=2, max_digits=18)),
                ("final_capital", models.DecimalField(blank=True, decimal_places=2, max_digits=18, null=True)),
                ("total_return_pct", models.DecimalField(blank=True, decimal_places=4, max_digits=10, null=True)),
                ("max_drawdown_pct", models.DecimalField(blank=True, decimal_places=4, max_digits=10, null=True)),
                ("sharpe_ratio", models.DecimalField(blank=True, decimal_places=4, max_digits=8, null=True)),
                ("total_trades", models.PositiveIntegerField(default=0)),
                ("win_rate", models.DecimalField(blank=True, decimal_places=4, max_digits=6, null=True)),
                (
                    "status",
                    models.CharField(
                        choices=[
                            ("pending", "Pending"),
                            ("running", "Running"),
                            ("completed", "Completed"),
                            ("failed", "Failed"),
                        ],
                        default="pending",
                        max_length=16,
                    ),
                ),
                ("error_message", models.TextField(blank=True, default="")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("completed_at", models.DateTimeField(blank=True, null=True)),
                (
                    "instrument",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="backtest_runs",
                        to="instruments.instrument",
                    ),
                ),
                (
                    "strategy",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="runs",
                        to="backtesting.backteststrategy",
                    ),
                ),
            ],
            options={"db_table": "backtesting_run", "ordering": ["-created_at"]},
        ),
        migrations.CreateModel(
            name="BacktestTrade",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("entry_date", models.DateField()),
                ("exit_date", models.DateField(blank=True, null=True)),
                ("entry_price", models.DecimalField(decimal_places=4, max_digits=12)),
                ("exit_price", models.DecimalField(blank=True, decimal_places=4, max_digits=12, null=True)),
                ("quantity", models.PositiveIntegerField()),
                ("side", models.CharField(choices=[("buy", "Buy"), ("sell", "Sell")], max_length=4)),
                ("pnl", models.DecimalField(blank=True, decimal_places=2, max_digits=18, null=True)),
                ("pnl_pct", models.DecimalField(blank=True, decimal_places=4, max_digits=10, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                (
                    "run",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="trades",
                        to="backtesting.backtestrun",
                    ),
                ),
            ],
            options={"db_table": "backtesting_trade", "ordering": ["entry_date"]},
        ),
    ]
