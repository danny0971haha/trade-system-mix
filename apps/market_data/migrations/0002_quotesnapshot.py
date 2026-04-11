from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [("instruments", "0001_initial"), ("market_data", "0001_initial")]

    operations = [
        migrations.CreateModel(
            name="QuoteSnapshot",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("last_price", models.DecimalField(blank=True, decimal_places=4, max_digits=12, null=True)),
                ("open_price", models.DecimalField(blank=True, decimal_places=4, max_digits=12, null=True)),
                ("high_price", models.DecimalField(blank=True, decimal_places=4, max_digits=12, null=True)),
                ("low_price", models.DecimalField(blank=True, decimal_places=4, max_digits=12, null=True)),
                ("volume", models.BigIntegerField(blank=True, null=True)),
                ("quote_date", models.DateField(blank=True, null=True)),
                ("quote_time", models.TimeField(blank=True, null=True)),
                ("source", models.CharField(max_length=64)),
                ("fetched_at", models.DateTimeField()),
                (
                    "freshness_status",
                    models.CharField(
                        choices=[("fresh", "Fresh"), ("delayed", "Delayed"), ("stale", "Stale")],
                        max_length=16,
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "instrument",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="quote_snapshots",
                        to="instruments.instrument",
                    ),
                ),
            ],
            options={"db_table": "market_data_quote_snapshot", "ordering": ["instrument_id"]},
        ),
        migrations.AddConstraint(
            model_name="quotesnapshot",
            constraint=models.UniqueConstraint(
                fields=("instrument", "source"),
                name="uniq_quote_snapshot_instrument_source",
            ),
        ),
    ]
