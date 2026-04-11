from django.db import models

from apps.instruments.models import Instrument


class Watchlist(models.Model):
    name = models.CharField(max_length=64, unique=True)
    instruments = models.ManyToManyField(Instrument, related_name="watchlists", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "alerts_watchlist"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class AlertRuleType(models.TextChoices):
    PRICE_THRESHOLD = "price_threshold", "Price Threshold"
    PRICE_CHANGE = "price_change", "Price Change (%)"
    INSTITUTIONAL_FLOW = "institutional_flow", "Institutional Flow (Net Volume)"
    MARGIN_SHORT = "margin_short", "Margin/Short Balance Change"


class AlertRule(models.Model):
    name = models.CharField(max_length=128)
    watchlist = models.ForeignKey(Watchlist, on_delete=models.CASCADE, related_name="alert_rules")
    rule_type = models.CharField(max_length=32, choices=AlertRuleType.choices)
    threshold_value = models.DecimalField(max_digits=12, decimal_places=4)
    is_active = models.BooleanField(default=True)
    cooldown_minutes = models.PositiveIntegerField(
        default=60,
        help_text="Minimum minutes between repeated alerts for the same instrument+rule.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "alerts_alert_rule"
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.name} ({self.rule_type})"


class AlertDeliveryLog(models.Model):
    alert_rule = models.ForeignKey(
        AlertRule, on_delete=models.CASCADE, related_name="delivery_logs"
    )
    instrument = models.ForeignKey(Instrument, on_delete=models.CASCADE, related_name="alert_delivery_logs")
    message = models.TextField()
    webhook_url_hash = models.CharField(max_length=64)
    status = models.CharField(max_length=16, choices=[("sent", "Sent"), ("failed", "Failed")])
    error_message = models.TextField(blank=True, default="")
    delivered_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "alerts_delivery_log"
        ordering = ["-delivered_at"]
        indexes = [
            models.Index(
                fields=["alert_rule", "instrument", "delivered_at"],
                name="alerts_delivery_log_lookup_idx",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.instrument}:{self.alert_rule} @ {self.delivered_at:%Y-%m-%d %H:%M}"
