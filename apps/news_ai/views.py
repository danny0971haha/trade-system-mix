from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import render

from apps.instruments.models import Instrument
from apps.news_ai.services import NewsService, AIService


def news_list(request: HttpRequest, symbol: str) -> HttpResponse:
    try:
        instrument = Instrument.objects.get(symbol=symbol, market__in=["TWSE", "TPEX", "NYSE", "NASDAQ"])
    except Instrument.DoesNotExist:
        raise Http404(f"Symbol {symbol} not found")

    news_service = NewsService()
    articles = news_service.get_recent_news(symbol)
    ai_service = AIService()
    summaries = ai_service.get_recent_summaries(symbol)

    return render(
        request,
        "news_ai/news_list.html",
        {
            "instrument": instrument,
            "articles": articles,
            "summaries": summaries,
        },
    )
