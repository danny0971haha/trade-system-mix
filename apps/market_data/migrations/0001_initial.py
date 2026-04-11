from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True

    dependencies = [("instruments", "0001_initial")]

    operations = [
        migrations.CreateModel(
            name="DailyBar",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("trade_date", models.DateField()),
                ("open_price", models.DecimalField(decimal_places=4, max_digits=12)),
                ("high_price", models.DecimalField(decimal_places=4, max_digits=12)),
                ("low_price", models.DecimalField(decimal_places=4, max_digits=12)),
                ("close_price", models.DecimalField(decimal_places=4, max_digits=12)),
                ("volume", models.BigIntegerField()),
                ("turnover_value", models.BigIntegerField()),
                ("source", models.CharField(max_length=64)),
                ("fetched_at", models.DateTimeField()),
                (
                    "adjustment_basis",
                    models.CharField(
                        choices=[("none", "Unadjusted")],
                        default="none",
                        max_length=16,
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "instrument",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="daily_bars",
                        to="instruments.instrument",
                    ),
                ),
            ],
            options={
                "db_table": "market_data_daily_bar",
                "ordering": ["instrument_id", "trade_date"],
            },
        ),
        migrations.AddConstraint(
            model_name="dailybar",
            constraint=models.UniqueConstraint(
                fields=("instrument", "trade_date"),
                name="uniq_daily_bar_instrument_trade_date",
            ),
        ),
    ]
