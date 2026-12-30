import io
import json
import unittest
import urllib.error
from datetime import date

from delayed_daily_attention_series import SeriesError, assess_series, fetch_series

AS_OF = date(2026, 3, 10)


def week(values, last_day=8):
    """Consecutive days ending on ``last_day`` March (two days before AS_OF by default)."""
    first = last_day - len(values) + 1
    return [(date(2026, 3, first + i), v) for i, v in enumerate(values)]


def opener_for(answer, seen=None):
    def opener(request, timeout):
        if seen is not None:
            seen.append(request)
        if isinstance(answer, int):
            raise urllib.error.HTTPError(request.full_url, answer, "error", {}, None)
        return io.BytesIO(json.dumps(answer).encode())

    return opener


class AssessSeriesTest(unittest.TestCase):
    def test_seven_points_ending_two_days_ago(self):
        result = assess_series(week([10, 10, 10, 10, 10, 10, 30]), AS_OF)
        self.assertEqual((result.status, result.age_days, result.ratio), ("OK", 2, 3.0))
        self.assertEqual((result.latest_date, result.baseline_points), ("2026-03-08", 6))

    def test_old_series_is_stale_and_has_no_ratio(self):
        result = assess_series(week([10] * 7), date(2026, 3, 20))
        self.assertEqual((result.status, result.age_days, result.ratio), ("STALE", 12, None))

    def test_short_or_all_zero_history_has_no_ratio(self):
        self.assertEqual(assess_series(week([5, 50]), AS_OF).status, "SHORT_HISTORY")
        self.assertEqual(assess_series(week([0] * 6 + [4]), AS_OF).status, "SHORT_HISTORY")

    def test_missing_days_are_counted_not_filled(self):
        points = week([10] * 7)
        del points[2]
        result = assess_series(points, AS_OF)
        self.assertEqual((result.missing_days, result.baseline_points), (1, 5))

    def test_empty_series(self):
        self.assertEqual(assess_series([], AS_OF).status, "NO_DATA")

    def test_future_duplicate_and_bad_values_raise(self):
        for points in (
            week([1] * 7, last_day=11),
            week([1, 2]) + week([3]),
            week([1, float("nan")]),
            week([1, -1]),
        ):
            with self.assertRaises(SeriesError):
                assess_series(points, AS_OF)


class FetchSeriesTest(unittest.TestCase):
    def test_sends_seven_days_and_parses_points(self):
        seen = []
        body = {"success": True, "data": {"series": [{"date": "2026-03-08", "value": 12}]}}
        points = fetch_series("AAPL", "stock", "test-key", opener=opener_for(body, seen))
        self.assertEqual(points, [(date(2026, 3, 8), 12.0)])
        self.assertIn("days=7", seen[0].full_url)
        self.assertEqual(seen[0].get_header("Authorization"), "Bearer test-key")

    def test_uncovered_symbol_is_empty(self):
        self.assertEqual(fetch_series("NOPE", "stock", "test-key", opener=opener_for(422)), [])

    def test_errors_do_not_leak_the_key(self):
        for answer in (401, 402, 403, 429, {"success": True}, {"success": False}):
            with self.assertRaises(SeriesError) as caught:
                fetch_series("AAPL", "stock", "secret-value", opener=opener_for(answer))
            self.assertNotIn("secret-value", str(caught.exception))

    def test_missing_key_and_unknown_class_make_no_request(self):
        seen = []
        for asset_class, key in (("stock", ""), ("bond", "test-key")):
            with self.assertRaises(SeriesError):
                fetch_series("AAPL", asset_class, key, opener=opener_for(200, seen))
        self.assertEqual(seen, [])


if __name__ == "__main__":
    unittest.main()
