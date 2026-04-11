from datetime import date, datetime

import pytest
from django.test import TestCase, Client
from zoneinfo import ZoneInfo

from apps.instruments.models import Instrument
from apps.screening.models import ScreeningRule


@pytest.mark.django_db
class TestScreeningViews(TestCase):
    def setUp(self):
        self.client = Client()

    def test_rule_list_returns_200(self):
        ScreeningRule.objects.create(name="Test Rule", market="TWSE")

        response = self.client.get("/screening/")

        self.assertEqual(response.status_code, 200)
        self.assertIn("Test Rule", response.content.decode())

    def test_rule_list_context_contains_rules(self):
        rule1 = ScreeningRule.objects.create(name="Rule 1", market="TWSE")
        rule2 = ScreeningRule.objects.create(name="Rule 2", market="ALL")

        response = self.client.get("/screening/")

        self.assertIn("rules", response.context)
        self.assertEqual(list(response.context["rules"]), [rule1, rule2])

    def test_rule_results_returns_404_for_unknown_rule(self):
        response = self.client.get("/screening/99999/results/")

        self.assertEqual(response.status_code, 404)

    def test_rule_results_returns_200_for_valid_rule(self):
        rule = ScreeningRule.objects.create(name="Test Rule", market="TWSE")

        response = self.client.get(f"/screening/{rule.id}/results/")

        self.assertEqual(response.status_code, 200)

    def test_rule_results_context_contains_rule(self):
        rule = ScreeningRule.objects.create(name="Test Rule", market="TWSE")

        response = self.client.get(f"/screening/{rule.id}/results/")

        self.assertIn("rule", response.context)
        self.assertEqual(response.context["rule"], rule)

    def test_rule_results_context_contains_results(self):
        rule = ScreeningRule.objects.create(name="Test Rule", market="TWSE")
        instrument = Instrument.objects.create(
            symbol="2330",
            name_zh="台積電",
            market="TWSE",
            asset_type="stock",
            source="test",
            fetched_at=datetime(2026, 1, 1, tzinfo=ZoneInfo("UTC")),
            effective_date=date(2026, 1, 1),
        )

        from apps.screening.models import ScreeningResult
        ScreeningResult.objects.create(
            rule=rule,
            instrument=instrument,
            matched_values={"last_price": 600.0},
        )

        response = self.client.get(f"/screening/{rule.id}/results/")

        self.assertIn("results", response.context)
        self.assertEqual(response.context["results"].count(), 1)
