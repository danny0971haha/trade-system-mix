from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True

    dependencies = [("instruments", "0001_initial")]

    operations = [
        migrations.CreateModel(
            name="ScreeningRule",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=128, unique=True)),
                ("description", models.TextField(blank=True, default="")),
                (
                    "market",
                    models.CharField(
                        choices=[
                            ("TWSE", "Taiwan Stock Exchange"),
                            ("TPEX", "Taipei Exchange"),
                            ("NYSE", "New York Stock Exchange"),
                            ("NASDAQ", "NASDAQ"),
                            ("ALL", "All Markets"),
                        ],
                        default="ALL",
                        max_length=8,
                    ),
                ),
                ("is_active", models.BooleanField(default=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={"db_table": "screening_rule", "ordering": ["name"]},
        ),
        migrations.CreateModel(
            name="ScreeningCondition",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                (
                    "field",
                    models.CharField(
                        choices=[
                            ("pe_ratio", "P/E Ratio"),
                            ("pb_ratio", "P/B Ratio"),
                            ("dividend_yield", "Dividend Yield"),
                            ("market_cap", "Market Cap"),
                            ("last_price", "Last Price"),
                            ("price_change_1d", "Price Change 1D (%)"),
                            ("volume", "Volume"),
                            ("rsi_14", "RSI (14)"),
                            ("sma_20", "SMA (20)"),
                            ("sma_60", "SMA (60)"),
                        ],
                        max_length=32,
                    ),
                ),
                (
                    "operator",
                    models.CharField(
                        choices=[
                            ("gt", "Greater Than"),
                            ("gte", "Greater Than or Equal"),
                            ("lt", "Less Than"),
                            ("lte", "Less Than or Equal"),
                            ("eq", "Equal"),
                            ("neq", "Not Equal"),
                        ],
                        max_length=4,
                    ),
                ),
                ("value", models.DecimalField(decimal_places=4, max_digits=18)),
                (
                    "rule",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="conditions",
                        to="screening.screeningrule",
                    ),
                ),
            ],
            options={"db_table": "screening_condition", "ordering": ["id"]},
        ),
        migrations.CreateModel(
            name="ScreeningResult",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("matched_at", models.DateTimeField(auto_now_add=True)),
                ("matched_values", models.JSONField(default=dict)),
                (
                    "instrument",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="screening_results",
                        to="instruments.instrument",
                    ),
                ),
                (
                    "rule",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="results",
                        to="screening.screeningrule",
                    ),
                ),
            ],
            options={"db_table": "screening_result", "ordering": ["-matched_at"]},
        ),
        migrations.AddConstraint(
            model_name="screeningresult",
            constraint=models.UniqueConstraint(
                fields=("rule", "instrument"),
                name="uniq_screening_result_rule_instrument",
            ),
        ),
    ]
