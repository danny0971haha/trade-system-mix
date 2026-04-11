from django.urls import path

from apps.tw_symbol.views import symbol_detail

app_name = "tw_symbol"

urlpatterns = [
    path("<str:symbol>/", symbol_detail, name="symbol_detail"),
]
