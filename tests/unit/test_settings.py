from django.conf import settings


def test_test_settings_module_is_loaded():
    assert settings.SETTINGS_MODULE == "config.settings.test"


def test_platform_foundation_settings_are_configured():
    assert "apps.instruments.apps.InstrumentsConfig" in settings.INSTALLED_APPS
    assert "apps.market_data.apps.MarketDataConfig" in settings.INSTALLED_APPS
    assert "apps.analysis.apps.AnalysisConfig" in settings.INSTALLED_APPS
    assert "apps.platform.apps.PlatformConfig" in settings.INSTALLED_APPS
    assert settings.DATABASES["default"]["ENGINE"] == "django.db.backends.sqlite3"
    assert settings.PLATFORM_ENABLE_SCHEDULER is False
