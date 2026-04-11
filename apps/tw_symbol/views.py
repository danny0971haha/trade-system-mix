import json

from django.http import Http404, HttpRequest, HttpResponse
from django.shortcuts import render

from apps.news_ai.services import AIService, NewsService
from apps.tw_symbol.services import SymbolDetailService


def symbol_detail(request: HttpRequest, symbol: str) -> HttpResponse:
    service = SymbolDetailService()
    try:
        context = service.get_detail(symbol)
    except Exception:
        raise Http404(f"Symbol {symbol} not found in TWSE/TPEX")

    chart_data = _build_chart_data(context)
    context["chart_data_json"] = chart_data
    _attach_news_ai_preview(context)

    return render(request, "tw_symbol/detail.html", context)


def _attach_news_ai_preview(context: dict) -> None:
    instrument_symbol = context["instrument"].symbol
    recent_news_articles = NewsService().get_recent_news(instrument_symbol)[:3]
    recent_summaries = AIService().get_recent_summaries(instrument_symbol, limit=1)

    context["recent_news_articles"] = recent_news_articles
    context["latest_ai_summary"] = recent_summaries[0] if recent_summaries else None


def _build_chart_data(detail: dict) -> str:
    bars = detail["bars"]
    indicators = detail["indicators"]

    bar_series = []
    for bar in bars:
        bar_series.append(
            {
                "time": bar.trade_date.isoformat(),
                "open": float(bar.open_price),
                "high": float(bar.high_price),
                "low": float(bar.low_price),
                "close": float(bar.close_price),
                "volume": bar.volume,
            }
        )

    indicator_series = {}
    if indicators.get("sma20"):
        indicator_series["sma20"] = _indicator_to_list(indicators["sma20"].points)
    if indicators.get("sma60"):
        indicator_series["sma60"] = _indicator_to_list(indicators["sma60"].points)
    if indicators.get("ema12"):
        indicator_series["ema12"] = _indicator_to_list(indicators["ema12"].points)
    if indicators.get("ema26"):
        indicator_series["ema26"] = _indicator_to_list(indicators["ema26"].points)
    if indicators.get("rsi14"):
        indicator_series["rsi14"] = _indicator_to_list(indicators["rsi14"].points)
    if indicators.get("macd"):
        macd_points = indicators["macd"].points
        indicator_series["macd_line"] = []
        indicator_series["macd_signal"] = []
        indicator_series["macd_histogram"] = []
        for p in macd_points:
            if p.macd_line is not None:
                indicator_series["macd_line"].append(
                    {"time": p.trade_date.isoformat(), "value": float(p.macd_line)}
                )
            if p.signal_line is not None:
                indicator_series["macd_signal"].append(
                    {"time": p.trade_date.isoformat(), "value": float(p.signal_line)}
                )
            if p.histogram is not None:
                indicator_series["macd_histogram"].append(
                    {"time": p.trade_date.isoformat(), "value": float(p.histogram)}
                )

    return json.dumps(
        {"bars": bar_series, "indicators": indicator_series},
        ensure_ascii=False,
        default=str,
    )


def _indicator_to_list(points: list) -> list[dict]:
    result = []
    for p in points:
        if p.value is not None:
            result.append({"time": p.trade_date.isoformat(), "value": float(p.value)})
    return result
