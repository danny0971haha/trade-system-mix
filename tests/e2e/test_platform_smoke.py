import pytest
from django.urls import reverse
from playwright.sync_api import sync_playwright


pytestmark = pytest.mark.e2e


@pytest.mark.e2e
@pytest.mark.django_db(transaction=True)
def test_home_page(live_server):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        try:
            page.goto(live_server.url + reverse("platform:home"))

            heading = page.locator("h1")
            assert heading.inner_text() == "Welcome to Trade System"

            assert page.locator(".nav-brand").is_visible()

            assert page.locator('input[name="q"]').is_visible()
            assert page.locator('button[type="submit"]').is_visible()
        finally:
            browser.close()


@pytest.mark.e2e
@pytest.mark.django_db(transaction=True)
def test_invalid_search_shows_not_found(live_server):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        try:
            page.goto(live_server.url + reverse("platform:home"))

            page.locator('input[name="q"]').fill("INVALIDXYZ")
            page.locator('button[type="submit"]').click()

            assert page.locator("h1").inner_text() == "Search Results"
            assert page.locator("h2").inner_text() == "Symbol Not Found"
            assert "INVALIDXYZ" in page.locator("body").inner_text()
        finally:
            browser.close()