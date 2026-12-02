"""Streaming indicator calculations and pullback decisions."""

from collections import deque
from dataclasses import dataclass
from enum import IntEnum
from math import fsum, isfinite


@dataclass(frozen=True)
class Settings:
    ma: str = "SMA"
    length: int = 30
    trend_length: int | None = None
    rising: bool = False
    bullish: bool = False
    atr_length: int = 14
    max_atr: float | None = None

    def __post_init__(self):
        if self.ma not in ("SMA", "EMA"):
            raise ValueError("MA must be SMA or EMA")
        for value in (self.length, self.trend_length, self.atr_length):
            if value is not None and not 1 <= value <= 500:
                raise ValueError("lookback lengths must be between 1 and 500")
        if self.max_atr is not None and (
            not isfinite(self.max_atr) or self.max_atr < 0
        ):
            raise ValueError("maximum ATR distance must be finite and nonnegative")


@dataclass(frozen=True)
class Bar:
    open: float
    high: float
    low: float
    close: float

    def __post_init__(self):
        if not all(map(isfinite, (self.open, self.high, self.low, self.close))):
            raise ValueError("OHLC values must be finite")
        if self.low > min(self.open, self.close) or self.high < max(self.open, self.close):
            raise ValueError("high and low must contain the open and close")


class Decision(IntEnum):
    SIGNAL = 0
    WARMUP = 1
    NOT_FROM_ABOVE = 2
    NO_TOUCH = 3
    NO_RECLAIM = 4
    TREND = 5
    SLOPE = 6
    CANDLE = 7
    DISTANCE = 8


@dataclass(frozen=True)
class Result:
    reference: float | None
    trend: float | None
    atr: float | None
    decision: Decision

    @property
    def signal(self) -> bool:
        return self.decision == Decision.SIGNAL


class Average:
    def __init__(self, length: int, alpha: float | None = None, first_seed=False):
        self.window = deque(maxlen=length)
        self.alpha = alpha
        self.first_seed = first_seed
        self.value = None

    def add(self, value: float) -> float | None:
        if self.alpha is not None and self.value is not None:
            self.value = self.alpha * value + (1 - self.alpha) * self.value
        elif self.first_seed:
            self.value = value
        else:
            self.window.append(value)
            if len(self.window) == self.window.maxlen:
                self.value = fsum(self.window) / len(self.window)
        return self.value


class Detector:
    """Feed finalized bars in chronological order, one row at a time."""

    def __init__(self, settings: Settings = Settings()):
        self.settings = settings
        ema = settings.ma == "EMA"
        self.reference = Average(settings.length, 2 / (settings.length + 1) if ema else None, ema)
        self.trend = Average(settings.trend_length) if settings.trend_length else None
        self.atr = Average(settings.atr_length, 1 / settings.atr_length)
        self.previous_reference = None
        self.previous_close = None

    def add(self, bar: Bar) -> Result:
        true_range = bar.high - bar.low
        if self.previous_close is not None:
            true_range = max(true_range, abs(bar.high - self.previous_close), abs(bar.low - self.previous_close))
        reference = self.reference.add(bar.close)
        trend = self.trend.add(bar.close) if self.trend else None
        atr = self.atr.add(true_range)
        decision = self._decide(bar, reference, trend, atr)
        self.previous_close = bar.close
        self.previous_reference = reference
        return Result(reference, trend, atr, decision)

    def _decide(self, bar, reference, trend, atr) -> Decision:
        settings = self.settings
        previous = self.previous_reference
        if reference is None or previous is None or (
            self.trend is not None and trend is None
        ) or (settings.max_atr is not None and atr is None):
            return Decision.WARMUP
        if self.previous_close <= previous:
            return Decision.NOT_FROM_ABOVE
        if bar.low > reference:
            return Decision.NO_TOUCH
        if bar.close <= reference:
            return Decision.NO_RECLAIM
        if trend is not None and bar.close <= trend:
            return Decision.TREND
        if settings.rising and reference <= previous:
            return Decision.SLOPE
        if settings.bullish and bar.close <= bar.open:
            return Decision.CANDLE
        if settings.max_atr is not None and bar.close - reference > settings.max_atr * atr:
            return Decision.DISTANCE
        return Decision.SIGNAL
