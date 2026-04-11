from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True

    dependencies = [("instruments", "0001_initial")]

    operations = [
        migrations.CreateModel(
            name="Watchlist",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=64, unique=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "instruments",
                    models.ManyToManyField(blank=True, related_name="watchlists", to="instruments.instrument"),
                ),
            ],
            options={"db_table": "alerts_watchlist", "ordering": ["name"]},
        ),
        migrations.CreateModel(
            name="AlertRule",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=128)),
                (
                    "rule_type",
                    models.CharField(
                        choices=[
                            ("price_threshold", "Price Threshold"),
                            ("price_change", "Price Change (%)"),
                            ("institutional_flow", "Institutional Flow (Net Volume)"),
                            ("margin_short", "Margin/Short Balance Change"),
                        ],
                        max_length=32,
                    ),
                ),
                ("threshold_value", models.DecimalField(decimal_places=4, max_digits=12)),
                ("is_active", models.BooleanField(default=True)),
                (
                    "cooldown_minutes",
                    models.PositiveIntegerField(
                        default=60,
                        help_text="Minimum minutes between repeated alerts for the same instrument+rule.",
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "watchlist",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="alert_rules",
                        to="alerts.watchlist",
                    ),
                ),
            ],
            options={"db_table": "alerts_alert_rule", "ordering": ["name"]},
        ),
        migrations.CreateModel(
            name="AlertDeliveryLog",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("message", models.TextField()),
                ("webhook_url_hash", models.CharField(max_length=64)),
                ("status", models.CharField(choices=[("sent", "Sent"), ("failed", "Failed")], max_length=16)),
                ("error_message", models.TextField(blank=True, default="")),
                ("delivered_at", models.DateTimeField(auto_now_add=True)),
                (
                    "alert_rule",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="delivery_logs",
                        to="alerts.alertrule",
                    ),
                ),
                (
                    "instrument",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="alert_delivery_logs",
                        to="instruments.instrument",
                    ),
                ),
            ],
            options={"db_table": "alerts_delivery_log", "ordering": ["-delivered_at"]},
        ),
        migrations.AddIndex(
            model_name="alertdeliverylog",
            index=models.Index(
                fields=["alert_rule", "instrument", "delivered_at"],
                name="alerts_delivery_log_lookup_idx",
            ),
        ),
    ]
