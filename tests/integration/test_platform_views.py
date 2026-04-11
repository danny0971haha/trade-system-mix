import pytest
from django.urls import reverse

from apps.instruments.models import Instrument, InstrumentMarket


@pytest.mark.django_db
def test_homepage_renders_successfully(client):
    response = client.get(reverse("platform:home"))
    assert response.status_code == 200
    assert b"Welcome to Trade System" in response.content


@pytest.mark.django_db
def test_search_empty_query_returns_error(client):
    response = client.get(reverse("platform:search"))
    assert response.status_code == 200
    assert b"Please enter a symbol to search" in response.content


@pytest.mark.django_db
def test_search_unknown_symbol_returns_error(client):
    response = client.get(reverse("platform:search"), {"q": "UNKNOWN"})
    assert response.status_code == 200
    assert b"Symbol &#x27;UNKNOWN&#x27; not found" in response.content or b"UNKNOWN" in response.content


@pytest.mark.django_db
def test_search_twse_symbol_redirects_to_tw_detail(client):
    instrument = Instrument.objects.create(
        symbol="2330",
        name_zh="台積電",
        market=InstrumentMarket.TWSE,
        asset_type="stock",
        source="test",
        fetched_at="2024-01-01T00:00:00Z",
        effective_date="2024-01-01",
    )
    
    response = client.get(reverse("platform:search"), {"q": "2330"})
    assert response.status_code == 302
    assert response.url == reverse("tw_symbol:symbol_detail", kwargs={"symbol": "2330"})


@pytest.mark.django_db
def test_search_tpex_symbol_redirects_to_tw_detail(client):
    instrument = Instrument.objects.create(
        symbol="1234",
        name_zh="Test Stock",
        market=InstrumentMarket.TPEX,
        asset_type="stock",
        source="test",
        fetched_at="2024-01-01T00:00:00Z",
        effective_date="2024-01-01",
    )
    
    response = client.get(reverse("platform:search"), {"q": "1234"})
    assert response.status_code == 302
    assert response.url == reverse("tw_symbol:symbol_detail", kwargs={"symbol": "1234"})


@pytest.mark.django_db
def test_search_nyse_symbol_redirects_to_us_detail(client):
    instrument = Instrument.objects.create(
        symbol="AAPL",
        name_zh="Apple Inc.",
        market=InstrumentMarket.NYSE,
        asset_type="stock",
        source="test",
        fetched_at="2024-01-01T00:00:00Z",
        effective_date="2024-01-01",
    )
    
    response = client.get(reverse("platform:search"), {"q": "AAPL"})
    assert response.status_code == 302
    assert response.url == reverse("us_symbol:symbol_detail", kwargs={"symbol": "AAPL"})


@pytest.mark.django_db
def test_search_nasdaq_symbol_redirects_to_us_detail(client):
    instrument = Instrument.objects.create(
        symbol="MSFT",
        name_zh="Microsoft",
        market=InstrumentMarket.NASDAQ,
        asset_type="stock",
        source="test",
        fetched_at="2024-01-01T00:00:00Z",
        effective_date="2024-01-01",
    )
    
    response = client.get(reverse("platform:search"), {"q": "MSFT"})
    assert response.status_code == 302
    assert response.url == reverse("us_symbol:symbol_detail", kwargs={"symbol": "MSFT"})


@pytest.mark.django_db
def test_search_is_case_insensitive(client):
    instrument = Instrument.objects.create(
        symbol="AAPL",
        name_zh="Apple Inc.",
        market=InstrumentMarket.NASDAQ,
        asset_type="stock",
        source="test",
        fetched_at="2024-01-01T00:00:00Z",
        effective_date="2024-01-01",
    )
    
    response = client.get(reverse("platform:search"), {"q": "aapl"})
    assert response.status_code == 302
    assert response.url == reverse("us_symbol:symbol_detail", kwargs={"symbol": "AAPL"})


@pytest.mark.django_db
def test_healthcheck_returns_platform_status(client):
    response = client.get(reverse("platform:healthcheck"))
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["app"] == "platform"