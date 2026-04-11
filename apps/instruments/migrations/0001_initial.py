from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="Instrument",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("symbol", models.CharField(max_length=16)),
                ("name_zh", models.CharField(max_length=128)),
                (
                    "market",
                    models.CharField(
                        choices=[("TWSE", "Taiwan Stock Exchange"), ("TPEX", "Taipei Exchange")],
                        max_length=8,
                    ),
                ),
                ("asset_type", models.CharField(choices=[("stock", "Stock"), ("etf", "ETF")], max_length=16)),
                ("pe_ratio", models.DecimalField(blank=True, decimal_places=4, max_digits=10, null=True)),
                ("pb_ratio", models.DecimalField(blank=True, decimal_places=4, max_digits=10, null=True)),
                ("dividend_yield", models.DecimalField(blank=True, decimal_places=4, max_digits=10, null=True)),
                ("source", models.CharField(max_length=64)),
                ("fetched_at", models.DateTimeField()),
                ("effective_date", models.DateField()),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={
                "db_table": "instruments_instrument",
                "ordering": ["market", "symbol"],
            },
        ),
        migrations.AddConstraint(
            model_name="instrument",
            constraint=models.UniqueConstraint(fields=("symbol", "market"), name="uniq_instrument_symbol_market"),
        ),
    ]
