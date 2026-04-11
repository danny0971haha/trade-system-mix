from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True

    dependencies = [("instruments", "0001_initial")]

    operations = [
        migrations.CreateModel(
            name="FundamentalReport",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("report_date", models.DateField()),
                ("period_type", models.CharField(choices=[("Q", "Quarterly"), ("A", "Annual")], max_length=8)),
                (
                    "statement_type",
                    models.CharField(
                        choices=[
                            ("income", "Income Statement"),
                            ("balance", "Balance Sheet"),
                            ("cash_flow", "Cash Flow Statement"),
                        ],
                        max_length=16,
                    ),
                ),
                ("revenue", models.DecimalField(blank=True, decimal_places=2, max_digits=18, null=True)),
                ("net_income", models.DecimalField(blank=True, decimal_places=2, max_digits=18, null=True)),
                ("eps", models.DecimalField(blank=True, decimal_places=4, max_digits=12, null=True)),
                ("gross_margin", models.DecimalField(blank=True, decimal_places=4, max_digits=8, null=True)),
                ("operating_margin", models.DecimalField(blank=True, decimal_places=4, max_digits=8, null=True)),
                ("net_margin", models.DecimalField(blank=True, decimal_places=4, max_digits=8, null=True)),
                ("roe", models.DecimalField(blank=True, decimal_places=4, max_digits=8, null=True)),
                ("roa", models.DecimalField(blank=True, decimal_places=4, max_digits=8, null=True)),
                ("debt_to_equity", models.DecimalField(blank=True, decimal_places=4, max_digits=8, null=True)),
                ("current_ratio", models.DecimalField(blank=True, decimal_places=4, max_digits=8, null=True)),
                ("pe_ratio", models.DecimalField(blank=True, decimal_places=4, max_digits=10, null=True)),
                ("pb_ratio", models.DecimalField(blank=True, decimal_places=4, max_digits=10, null=True)),
                ("dividend_yield", models.DecimalField(blank=True, decimal_places=4, max_digits=8, null=True)),
                ("source", models.CharField(max_length=64)),
                ("fetched_at", models.DateTimeField()),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "instrument",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="fundamental_reports",
                        to="instruments.instrument",
                    ),
                ),
            ],
            options={"db_table": "fundamentals_report", "ordering": ["instrument_id", "report_date"]},
        ),
        migrations.AddConstraint(
            model_name="fundamentalreport",
            constraint=models.UniqueConstraint(
                fields=("instrument", "report_date", "period_type", "statement_type"),
                name="uniq_fundamental_report",
            ),
        ),
    ]
