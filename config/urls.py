from django.contrib import admin
from django.urls import include, path


urlpatterns = [
    path("", include("apps.platform.urls")),
    path("admin/", admin.site.urls),
    path("tw/", include("apps.tw_symbol.urls")),
    path("us/", include("apps.us_symbol.urls")),
    path("screening/", include("apps.screening.urls")),
    path("news/", include("apps.news_ai.urls")),
]
