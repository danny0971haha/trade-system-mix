from datetime import date, timedelta
from decimal import Decimal

import pytest

from apps.analysis.indicators import (
    DailyClosePoint,
    calculate_ema,
    calculate_macd,
    calculate_rsi,
    calculate_sma,
)


def test_sma_on_monotonic_series_returns_expected_values():
    points = _build_points([10, 11, 12, 13, 14])

    result = calculate_sma(points, period=3)

    assert [point.value for point in result.points] == [None, None, Decimal("11.000000"), Decimal("12.000000"), Decimal("13.000000")]


def test_ema_on_simple_series_uses_standard_seed_and_recursion():
    points = _build_points([10, 11, 12, 13, 14])

    result = calculate_ema(points, period=3)

    assert [point.value for point in result.points] == [
        None,
        None,
        Decimal("11.000000"),
        Decimal("12.000000"),
        Decimal("13.000000"),
    ]


def test_rsi_handles_rising_falling_and_flat_series():
    rising = calculate_rsi(_build_points([1, 2, 3, 4, 5]), period=3)
    falling = calculate_rsi(_build_points([5, 4, 3, 2, 1]), period=3)
    flat = calculate_rsi(_build_points([7, 7, 7, 7, 7]), period=3)

    assert rising.points[3].value == Decimal("100.000000")
    assert falling.points[3].value == Decimal("0.000000")
    assert flat.points[3].value == Decimal("50.000000")


def test_macd_returns_line_signal_and_histogram_for_basic_uptrend():
    points = _build_points(list(range(1, 40)))

    result = calculate_macd(points, fast_period=3, slow_period=6, signal_period=3)

    macd_values = [point.macd_line for point in result.points]
    signal_values = [point.signal_line for point in result.points]
    histogram_values = [point.histogram for point in result.points]

    assert macd_values[:5] == [None, None, None, None, None]
    assert macd_values[5] == Decimal("1.500000")
    assert signal_values[5] is None
    assert signal_values[7] == Decimal("1.500000")
    assert histogram_values[7] == Decimal("0.000000")


def test_indicator_services_handle_empty_input_cleanly():
    assert calculate_sma([], period=3).points == []
    assert calculate_ema([], period=3).points == []
    assert calculate_rsi([], period=3).points == []
    assert calculate_macd([], fast_period=3, slow_period=6, signal_period=3).points == []


def test_indicator_services_reject_invalid_periods():
    points = _build_points([1, 2, 3])

    with pytest.raises(ValueError):
        calculate_sma(points, period=0)
    with pytest.raises(ValueError):
        calculate_ema(points, period=-1)
    with pytest.raises(ValueError):
        calculate_rsi(points, period=0)
    with pytest.raises(ValueError):
        calculate_macd(points, fast_period=6, slow_period=3, signal_period=3)


def _build_points(values: list[int]) -> list[DailyClosePoint]:
    return [
        DailyClosePoint(trade_date=date(2026, 1, 1) + timedelta(days=index), adjusted_close=Decimal(str(value)))
        for index, value in enumerate(values)
    ]
