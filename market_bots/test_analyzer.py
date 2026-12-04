import unittest

from market_bots.analyzer import analyze_prices


class AnalyzePricesTests(unittest.TestCase):
    def test_computes_averages_and_overbought_alert_for_rising_prices(self):
        result = analyze_prices(list(range(1, 101)))

        self.assertEqual(result.last_price, 100.0)
        self.assertEqual(result.sma20, 90.5)
        self.assertEqual(result.sma50, 75.5)
        self.assertEqual(result.rsi14, 100.0)
        self.assertIn("above both", result.trend)
        self.assertEqual(len(result.alerts), 1)
        self.assertIn("70", result.alerts[0])

    def test_flat_prices_have_neutral_rsi_and_no_alerts(self):
        result = analyze_prices([10.0] * 50)

        self.assertEqual(result.rsi14, 50.0)
        self.assertEqual(result.alerts, ())

    def test_falling_prices_raise_low_rsi_watch_alert(self):
        result = analyze_prices(list(range(100, 0, -1)))

        self.assertEqual(result.rsi14, 0.0)
        self.assertIn("30", result.alerts[0])

    def test_insufficient_history_omits_indicators(self):
        result = analyze_prices([1.0] * 14)

        self.assertIsNone(result.sma20)
        self.assertIsNone(result.sma50)
        self.assertIsNone(result.rsi14)
        self.assertEqual(result.alerts, ())

    def test_rejects_empty_or_invalid_prices(self):
        for prices in ([], [0.0], [-1.0], [float("nan")], [float("inf")]):
            with self.subTest(prices=prices):
                with self.assertRaises(ValueError):
                    analyze_prices(prices)


if __name__ == "__main__":
    unittest.main()
