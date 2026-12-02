import unittest

from ma_pullback.detector import Bar, Decision, Detector, Settings


BASE = [Bar(10, 11, 9, 10), Bar(11, 13, 11, 12), Bar(13, 15, 13, 14)]
TOUCH = Bar(13.2, 14, 13, 13.5)


def run(bars, **options):
    detector = Detector(Settings(length=3, **options))
    return [detector.add(bar) for bar in bars]


class DetectorTests(unittest.TestCase):
    def test_sma_signal_after_warmup(self):
        results = run(BASE + [TOUCH])
        self.assertEqual([x.decision for x in results],
                         [Decision.WARMUP] * 3 + [Decision.SIGNAL])
        self.assertAlmostEqual(results[-1].reference, 39.5 / 3)

    def test_ema_first_close_seed(self):
        self.assertEqual([x.reference for x in run(BASE, ma="EMA")], [10, 11, 12.5])

    def test_atr_wilder_and_gaps(self):
        results = run(BASE + [Bar(20, 22, 19, 21)], atr_length=3)
        self.assertIsNone(results[1].atr)
        self.assertAlmostEqual(results[2].atr, 8 / 3)
        self.assertAlmostEqual(results[3].atr, (8 / 3) * (2 / 3) + 8 / 3)

    def test_core_rejection_reasons(self):
        for bars, reason in [
            (BASE + [Bar(15, 16, 15, 16)], Decision.NO_TOUCH),
            (BASE + [Bar(13, 14, 12, 13)], Decision.NO_RECLAIM),
            (list(reversed(BASE)) + [TOUCH], Decision.NOT_FROM_ABOVE),
        ]:
            with self.subTest(reason=reason):
                self.assertEqual(run(bars)[-1].decision, reason)

    def test_exact_touch_is_inclusive_and_reclaim_is_strict(self):
        exact = [Bar(10, 10, 10, 10), Bar(11, 12, 11, 12), Bar(14, 15, 14, 15)]
        self.assertTrue(run(exact + [Bar(15, 16, 14, 15)])[-1].signal)
        self.assertEqual(run(exact + [Bar(13.5, 14, 13, 13.5)])[-1].decision,
                         Decision.NO_RECLAIM)

    def test_optional_filters(self):
        for bar, settings, reason in [
            (TOUCH, {"trend_length": 5}, Decision.WARMUP),
            (TOUCH, {"max_atr": 1}, Decision.WARMUP),
            (TOUCH, {"max_atr": 0, "atr_length": 3}, Decision.DISTANCE),
            (Bar(14, 15, 13, 13.5), {"bullish": True}, Decision.CANDLE),
            (TOUCH, {"trend_length": 4, "rising": True, "bullish": True,
                     "max_atr": 1, "atr_length": 3}, Decision.SIGNAL),
        ]:
            with self.subTest(reason=reason, settings=settings):
                self.assertEqual(run(BASE + [bar], **settings)[-1].decision, reason)

    def test_slope_and_trend_rejections(self):
        closes = [30, 10, 26, 20]
        bars = [Bar(c, c, c - 3, c) for c in closes]
        self.assertEqual(run(bars, rising=True)[-1].decision, Decision.SLOPE)
        bars = [Bar(100, 100, 99, 100)] + BASE + [TOUCH]
        self.assertEqual(run(bars, trend_length=5)[-1].decision, Decision.TREND)

    def test_future_bars_cannot_change_past_decisions(self):
        history = BASE + [TOUCH]
        future = [Bar(200, 201, 199, 200), Bar(1, 2, 0, 1)]
        for ma in ("EMA", "SMA"):
            self.assertEqual(run(history, ma=ma), run(history + future, ma=ma)[:len(history)])
