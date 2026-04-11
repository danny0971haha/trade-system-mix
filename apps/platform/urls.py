from django.urls import path

from .views import healthcheck, home, search


app_name = "platform"

urlpatterns = [
    path("", home, name="home"),
    path("search/", search, name="search"),
    path("health/", healthcheck, name="healthcheck"),
]
