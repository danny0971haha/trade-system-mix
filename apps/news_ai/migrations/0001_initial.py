from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True

    dependencies = [("instruments", "0001_initial")]

    operations = [
        migrations.CreateModel(
            name="NewsArticle",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("title", models.CharField(max_length=512)),
                ("url", models.URLField(max_length=1024)),
                ("source", models.CharField(max_length=128)),
                ("published_at", models.DateTimeField(blank=True, null=True)),
                ("description", models.TextField(blank=True, default="")),
                ("image_url", models.URLField(blank=True, default="", max_length=1024)),
                ("api_source", models.CharField(default="brave", max_length=64)),
                ("fetched_at", models.DateTimeField(auto_now_add=True)),
                (
                    "instrument",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="news_articles",
                        to="instruments.instrument",
                    ),
                ),
            ],
            options={"db_table": "news_ai_article", "ordering": ["-published_at"]},
        ),
        migrations.CreateModel(
            name="AISummary",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("prompt", models.TextField()),
                ("result", models.TextField()),
                ("model_name", models.CharField(default="mimo-v2-pro", max_length=64)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                (
                    "instrument",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="ai_summaries",
                        to="instruments.instrument",
                    ),
                ),
                (
                    "news_articles",
                    models.ManyToManyField(blank=True, related_name="ai_summaries", to="news_ai.newsarticle"),
                ),
            ],
            options={"db_table": "news_ai_summary", "ordering": ["-created_at"]},
        ),
        migrations.AddConstraint(
            model_name="newsarticle",
            constraint=models.UniqueConstraint(fields=("instrument", "url"), name="uniq_news_article_instrument_url"),
        ),
    ]
