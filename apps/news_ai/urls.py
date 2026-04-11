from django.urls import path

from apps.news_ai import views

app_name = "news_ai"

urlpatterns = [
    path("<str:symbol>/", views.news_list, name="news_list"),
]
