from django.conf import settings
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import redirect, render

from apps.instruments.models import Instrument, InstrumentMarket


def healthcheck(request):
    return JsonResponse(
        {
            "status": "ok",
            "app": "platform",
            "debug": settings.DEBUG,
            "database_engine": settings.DATABASES["default"]["ENGINE"],
        }
    )


def home(request: HttpRequest) -> HttpResponse:
    return render(request, "platform/home.html")


def search(request: HttpRequest) -> HttpResponse:
    query = request.GET.get("q", "").strip().upper()
    
    if not query:
        return render(request, "platform/search_results.html", {"error": "Please enter a symbol to search"})
    
    try:
        instrument = Instrument.objects.filter(symbol=query).first()
        
        if not instrument:
            return render(
                request, 
                "platform/search_results.html", 
                {
                    "error": f"Symbol '{query}' not found",
                    "query": query
                }
            )
        
        if instrument.market in [InstrumentMarket.TWSE, InstrumentMarket.TPEX]:
            return redirect("tw_symbol:symbol_detail", symbol=query)
        elif instrument.market in [InstrumentMarket.NYSE, InstrumentMarket.NASDAQ]:
            return redirect("us_symbol:symbol_detail", symbol=query)
        else:
            return render(
                request,
                "platform/search_results.html",
                {
                    "error": f"Unknown market for symbol '{query}'",
                    "query": query
                }
            )
    except Exception as e:
        return render(
            request,
            "platform/search_results.html",
            {
                "error": f"Error searching for symbol '{query}'",
                "query": query
            }
        )
