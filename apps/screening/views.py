from django.http import HttpRequest, HttpResponse
from django.shortcuts import render, get_object_or_404

from apps.screening.models import ScreeningRule
from apps.screening.services import ScreeningService


def rule_list(request: HttpRequest) -> HttpResponse:
    rules = ScreeningRule.objects.filter(is_active=True)
    return render(request, "screening/rule_list.html", {"rules": rules})


def rule_results(request: HttpRequest, rule_id: int) -> HttpResponse:
    rule = get_object_or_404(ScreeningRule, id=rule_id, is_active=True)
    results = rule.results.select_related("instrument").order_by("-matched_at")
    return render(request, "screening/rule_results.html", {"rule": rule, "results": results})
