from django.db import models

from apps.instruments.models import Instrument


class NewsArticle(models.Model):
    instrument = models.ForeignKey(Instrument, on_delete=models.CASCADE, related_name="news_articles")
    title = models.CharField(max_length=512)
    url = models.URLField(max_length=1024)
    source = models.CharField(max_length=128)
    published_at = models.DateTimeField(null=True, blank=True)
    description = models.TextField(blank=True, default="")
    image_url = models.URLField(max_length=1024, blank=True, default="")
    api_source = models.CharField(max_length=64, default="brave")
    fetched_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "news_ai_article"
        ordering = ["-published_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["instrument", "url"],
                name="uniq_news_article_instrument_url",
            )
        ]

    def __str__(self) -> str:
        return f"{self.instrument}:{self.title[:50]}"


class AISummary(models.Model):
    instrument = models.ForeignKey(Instrument, on_delete=models.CASCADE, related_name="ai_summaries")
    prompt = models.TextField()
    result = models.TextField()
    model_name = models.CharField(max_length=64, default="mimo-v2-pro")
    news_articles = models.ManyToManyField(NewsArticle, related_name="ai_summaries", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "news_ai_summary"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.instrument}:AI:{self.created_at:%Y-%m-%d %H:%M}"
