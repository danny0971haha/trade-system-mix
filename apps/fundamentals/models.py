from django.db import models

from apps.instruments.models import Instrument


class FinancialStatementType(models.TextChoices):
    INCOME_STATEMENT = "income", "Income Statement"
    BALANCE_SHEET = "balance", "Balance Sheet"
    CASH_FLOW = "cash_flow", "Cash Flow Statement"


class FundamentalReport(models.Model):
    instrument = models.ForeignKey(Instrument, on_delete=models.CASCADE, related_name="fundamental_reports")
    report_date = models.DateField()
    period_type = models.CharField(max_length=8, choices=[("Q", "Quarterly"), ("A", "Annual")])
    statement_type = models.CharField(max_length=16, choices=FinancialStatementType.choices)

    revenue = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    net_income = models.DecimalField(max_digits=18, decimal_places=2, null=True, blank=True)
    eps = models.DecimalField(max_digits=12, decimal_places=4, null=True, blank=True)
    gross_margin = models.DecimalField(max_digits=8, decimal_places=4, null=True, blank=True)
    operating_margin = models.DecimalField(max_digits=8, decimal_places=4, null=True, blank=True)
    net_margin = models.DecimalField(max_digits=8, decimal_places=4, null=True, blank=True)
    roe = models.DecimalField(max_digits=8, decimal_places=4, null=True, blank=True)
    roa = models.DecimalField(max_digits=8, decimal_places=4, null=True, blank=True)
    debt_to_equity = models.DecimalField(max_digits=8, decimal_places=4, null=True, blank=True)
    current_ratio = models.DecimalField(max_digits=8, decimal_places=4, null=True, blank=True)
    pe_ratio = models.DecimalField(max_digits=10, decimal_places=4, null=True, blank=True)
    pb_ratio = models.DecimalField(max_digits=10, decimal_places=4, null=True, blank=True)
    dividend_yield = models.DecimalField(max_digits=8, decimal_places=4, null=True, blank=True)

    source = models.CharField(max_length=64)
    fetched_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "fundamentals_report"
        ordering = ["instrument_id", "report_date"]
        constraints = [
            models.UniqueConstraint(
                fields=["instrument", "report_date", "period_type", "statement_type"],
                name="uniq_fundamental_report",
            )
        ]

    def __str__(self) -> str:
        return f"{self.instrument}:{self.report_date} {self.period_type} {self.statement_type}"
