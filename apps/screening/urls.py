from django.urls import path

from apps.screening import views

app_name = "screening"

urlpatterns = [
    path("", views.rule_list, name="rule_list"),
    path("<int:rule_id>/results/", views.rule_results, name="rule_results"),
]
