from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Iterable, Sequence


INDICATOR_PRECISION = Decimal("0.000001")


@dataclass(frozen=True)
class DailyClosePoint:
    trade_date: date
    adjusted_close: Decimal


@dataclass(frozen=True)
class IndicatorValuePoint:
    trade_date: date
    value: Decimal | None


@dataclass(frozen=True)
class MacdPoint:
    trade_date: date
    macd_line: Decimal | None
    signal_line: Decimal | None
    histogram: Decimal | None


@dataclass(frozen=True)
class SmaSeries:
    period: int
    points: list[IndicatorValuePoint]


@dataclass(frozen=True)
class EmaSeries:
    period: int
    points: list[IndicatorValuePoint]


@dataclass(frozen=True)
class RsiSeries:
    period: int
    points: list[IndicatorValuePoint]


@dataclass(frozen=True)
class MacdSeries:
    fast_period: int
    slow_period: int
    signal_period: int
    points: list[MacdPoint]


def calculate_sma(points: Sequence[DailyClosePoint], period: int) -> SmaSeries:
    _validate_period(period)
    closes = _to_decimal_tuple(point.adjusted_close for point in points)
    trade_dates = tuple(point.trade_date for point in points)

    result: list[IndicatorValuePoint] = []
    for index, trade_date in enumerate(trade_dates):
        if index + 1 < period:
            result.append(IndicatorValuePoint(trade_date=trade_date, value=None))
            continue
        window = closes[index + 1 - period : index + 1]
        result.append(
            IndicatorValuePoint(
                trade_date=trade_date,
                value=_quantize(sum(window) / Decimal(period)),
            )
        )
    return SmaSeries(period=period, points=result)


def calculate_ema(points: Sequence[DailyClosePoint], period: int) -> EmaSeries:
    _validate_period(period)
    closes = _to_decimal_tuple(point.adjusted_close for point in points)
    trade_dates = tuple(point.trade_date for point in points)
    return EmaSeries(period=period, points=_ema_points(trade_dates, closes, period))


def calculate_rsi(points: Sequence[DailyClosePoint], period: int = 14) -> RsiSeries:
    _validate_period(period)
    closes = _to_decimal_tuple(point.adjusted_close for point in points)
    trade_dates = tuple(point.trade_date for point in points)

    result: list[IndicatorValuePoint] = [
        IndicatorValuePoint(trade_date=trade_date, value=None) for trade_date in trade_dates
    ]
    if len(closes) <= period:
        return RsiSeries(period=period, points=result)

    gains, losses = _gains_and_losses(closes)
    average_gain = sum(gains[:period]) / Decimal(period)
    average_loss = sum(losses[:period]) / Decimal(period)

    result[period] = IndicatorValuePoint(
        trade_date=trade_dates[period],
        value=_quantize(_rsi_from_averages(average_gain, average_loss)),
    )

    for index in range(period + 1, len(closes)):
        gain = gains[index - 1]
        loss = losses[index - 1]
        average_gain = ((average_gain * Decimal(period - 1)) + gain) / Decimal(period)
        average_loss = ((average_loss * Decimal(period - 1)) + loss) / Decimal(period)
        result[index] = IndicatorValuePoint(
            trade_date=trade_dates[index],
            value=_quantize(_rsi_from_averages(average_gain, average_loss)),
        )

    return RsiSeries(period=period, points=result)


def calculate_macd(
    points: Sequence[DailyClosePoint],
    fast_period: int = 12,
    slow_period: int = 26,
    signal_period: int = 9,
) -> MacdSeries:
    _validate_period(fast_period)
    _validate_period(slow_period)
    _validate_period(signal_period)
    if fast_period >= slow_period:
        raise ValueError("fast_period must be smaller than slow_period")

    closes = _to_decimal_tuple(point.adjusted_close for point in points)
    trade_dates = tuple(point.trade_date for point in points)
    fast_ema = _ema_raw(closes, fast_period)
    slow_ema = _ema_raw(closes, slow_period)

    macd_values: list[Decimal | None] = []
    for fast_value, slow_value in zip(fast_ema, slow_ema):
        if fast_value is None or slow_value is None:
            macd_values.append(None)
        else:
            macd_values.append(_quantize(fast_value - slow_value))

    signal_values = _ema_on_sparse_series(macd_values, signal_period)

    result: list[MacdPoint] = []
    for trade_date, macd_value, signal_value in zip(trade_dates, macd_values, signal_values):
        histogram = None
        if macd_value is not None and signal_value is not None:
            histogram = _quantize(macd_value - signal_value)
        result.append(
            MacdPoint(
                trade_date=trade_date,
                macd_line=macd_value,
                signal_line=signal_value,
                histogram=histogram,
            )
        )

    return MacdSeries(
        fast_period=fast_period,
        slow_period=slow_period,
        signal_period=signal_period,
        points=result,
    )


def _ema_points(
    trade_dates: Sequence[date],
    closes: Sequence[Decimal],
    period: int,
) -> list[IndicatorValuePoint]:
    raw_values = _ema_raw(closes, period)
    return [
        IndicatorValuePoint(trade_date=trade_date, value=value)
        for trade_date, value in zip(trade_dates, raw_values)
    ]


def _ema_raw(closes: Sequence[Decimal], period: int) -> list[Decimal | None]:
    result: list[Decimal | None] = [None] * len(closes)
    if len(closes) < period:
        return result

    multiplier = Decimal(2) / Decimal(period + 1)
    ema = sum(closes[:period]) / Decimal(period)
    result[period - 1] = _quantize(ema)

    for index in range(period, len(closes)):
        ema = ((closes[index] - ema) * multiplier) + ema
        result[index] = _quantize(ema)

    return result


def _ema_on_sparse_series(values: Sequence[Decimal | None], period: int) -> list[Decimal | None]:
    result: list[Decimal | None] = [None] * len(values)
    available = [value for value in values if value is not None]
    if len(available) < period:
        return result

    multiplier = Decimal(2) / Decimal(period + 1)
    signal = sum(available[:period]) / Decimal(period)
    first_signal_index = next(index for index, value in enumerate(values) if value is not None)
    for index in range(first_signal_index, len(values)):
        current = values[index]
        if current is None:
            continue
        if index == first_signal_index + period - 1:
            result[index] = _quantize(signal)
            continue
        if index < first_signal_index + period - 1:
            continue
        signal = ((current - signal) * multiplier) + signal
        result[index] = _quantize(signal)

    return result


def _gains_and_losses(closes: Sequence[Decimal]) -> tuple[list[Decimal], list[Decimal]]:
    gains: list[Decimal] = []
    losses: list[Decimal] = []
    for previous, current in zip(closes, closes[1:]):
        change = current - previous
        gains.append(change if change > 0 else Decimal("0"))
        losses.append((-change) if change < 0 else Decimal("0"))
    return gains, losses


def _rsi_from_averages(average_gain: Decimal, average_loss: Decimal) -> Decimal:
    if average_gain == 0 and average_loss == 0:
        return Decimal("50")
    if average_loss == 0:
        return Decimal("100")
    if average_gain == 0:
        return Decimal("0")

    rs = average_gain / average_loss
    return Decimal("100") - (Decimal("100") / (Decimal("1") + rs))


def _to_decimal_tuple(values: Iterable[Decimal | int | float]) -> tuple[Decimal, ...]:
    return tuple(value if isinstance(value, Decimal) else Decimal(str(value)) for value in values)


def _quantize(value: Decimal) -> Decimal:
    return value.quantize(INDICATOR_PRECISION)


def _validate_period(period: int) -> None:
    if period <= 0:
        raise ValueError("period must be positive")
