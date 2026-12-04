"""Pure price-series analysis shared by the market bot and its tests."""

from dataclasses import dataclass
import math
from typing import Sequence


@dataclass(frozen=True)
class Analysis:
    last_price: float
    sma20: float | None
    sma50: float | None
    rsi14: float | None
    trend: str
    alerts: tuple[str, ...]


def _rsi(prices: Sequence[float], period: int = 14) -> float | None:
    if len(prices) <= period:
        return None

    changes = [current - previous for previous, current in zip(prices, prices[1:])]
    gains = [max(change, 0.0) for change in changes]
    losses = [max(-change, 0.0) for change in changes]
    average_gain = sum(gains[:period]) / period
    average_loss = sum(losses[:period]) / period

    for gain, loss in zip(gains[period:], losses[period:]):
        average_gain = (average_gain * (period - 1) + gain) / period
        average_loss = (average_loss * (period - 1) + loss) / period

    if average_loss == 0:
        return 50.0 if average_gain == 0 else 100.0
    if average_gain == 0:
        return 0.0
    relative_strength = average_gain / average_loss
    return 100.0 - (100.0 / (1.0 + relative_strength))


def analyze_prices(prices: Sequence[float]) -> Analysis:
    """Analyze daily closing prices ordered from oldest to newest."""
    values = [float(price) for price in prices]
    if any(not math.isfinite(price) or price <= 0 for price in values):
        raise ValueError("Prices must be finite positive numbers.")
    if not values:
        raise ValueError("At least one closing price is required.")

    sma20 = sum(values[-20:]) / 20 if len(values) >= 20 else None
    sma50 = sum(values[-50:]) / 50 if len(values) >= 50 else None
    last_price = values[-1]

    if sma20 is not None and sma50 is not None:
        if last_price > sma20 and last_price > sma50:
            trend = "price is above both 20-day and 50-day averages"
        elif last_price < sma20 and last_price < sma50:
            trend = "price is below both 20-day and 50-day averages"
        else:
            trend = "price is mixed against the 20-day and 50-day averages"
    else:
        trend = "insufficient history for both moving averages"

    rsi14 = _rsi(values)
    alerts = []
    if rsi14 is not None and rsi14 <= 30:
        alerts.append(f"RSI is {rsi14:.1f} (at or below the 30 watch threshold)")
    elif rsi14 is not None and rsi14 >= 70:
        alerts.append(f"RSI is {rsi14:.1f} (at or above the 70 watch threshold)")

    return Analysis(
        last_price=last_price,
        sma20=sma20,
        sma50=sma50,
        rsi14=rsi14,
        trend=trend,
        alerts=tuple(alerts),
    )
