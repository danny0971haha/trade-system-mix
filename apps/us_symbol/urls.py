from django.urls import path

from apps.us_symbol.views import symbol_detail

app_name = "us_symbol"

urlpatterns = [
    path("<str:symbol>/", symbol_detail, name="symbol_detail"),
]
