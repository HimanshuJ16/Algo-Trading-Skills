"""Read a delayed daily attention series without mistaking old data for today's.

``assess_series`` is vendor neutral. ``fetch_series`` reads the AssetFeed chart
data API and needs ASSETFEED_API_KEY in the environment.

    python delayed_daily_attention_series.py AAPL --asset-class stock
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass
from datetime import date, datetime, timezone
from typing import Callable, Optional, Sequence

API_URL = "https://api.assetfeed.com/api/v2/get_chart_data"
ASSET_CLASSES = ("stock", "etf", "crypto", "forex", "commodity")


class SeriesError(ValueError):
    """The series cannot be trusted. The message never contains the API key."""


@dataclass(frozen=True)
class Assessment:
    status: str  # "OK", "STALE", "SHORT_HISTORY" or "NO_DATA"
    latest_date: Optional[str]
    age_days: Optional[int]
    latest_value: Optional[float]
    baseline_mean: Optional[float]
    ratio: Optional[float]  # latest_value / baseline_mean, only when status is "OK"
    baseline_points: int
    missing_days: int  # calendar days absent between the first and last point


def assess_series(
    points: Sequence[tuple],
    as_of: date,
    max_age_days: int = 3,
    min_baseline_points: int = 4,
) -> Assessment:
    """``points`` is [(date, value)]; ``as_of`` is the day the decision is made."""
    if max_age_days < 0 or min_baseline_points < 1:
        raise SeriesError("max_age_days must be >= 0 and min_baseline_points >= 1")
    seen: dict = {}
    for day, value in points:
        if day in seen:
            raise SeriesError(f"duplicate date {day.isoformat()}")
        if day > as_of:
            raise SeriesError(f"point dated {day.isoformat()} is after as_of {as_of.isoformat()}")
        number = float(value)
        if not math.isfinite(number) or number < 0:
            raise SeriesError(f"value for {day.isoformat()} is not a non-negative number")
        seen[day] = number
    if not seen:
        return Assessment("NO_DATA", None, None, None, None, None, 0, 0)

    days = sorted(seen)
    latest = days[-1]
    earlier = [seen[day] for day in days[:-1]]
    age = (as_of - latest).days
    mean = sum(earlier) / len(earlier) if earlier else None
    if age > max_age_days:
        status = "STALE"
    elif len(earlier) < min_baseline_points or not mean:
        status = "SHORT_HISTORY"
    else:
        status = "OK"
    return Assessment(
        status=status,
        latest_date=latest.isoformat(),
        age_days=age,
        latest_value=seen[latest],
        baseline_mean=mean,
        ratio=seen[latest] / mean if status == "OK" else None,
        baseline_points=len(earlier),
        missing_days=(latest - days[0]).days + 1 - len(days),
    )


def fetch_series(
    identifier: str,
    asset_class: str,
    api_key: str,
    days: int = 7,
    opener: Callable = urllib.request.urlopen,
) -> list:
    """Daily mention counts as [(date, value)]; empty when the symbol is not covered."""
    if asset_class not in ASSET_CLASSES:
        raise SeriesError(f"asset_class must be one of {', '.join(ASSET_CLASSES)}")
    if not api_key:
        raise SeriesError("ASSETFEED_API_KEY is not set")
    query = urllib.parse.urlencode(
        {"class": asset_class, "identifier": identifier, "kind": "mentions", "days": days}
    )
    request = urllib.request.Request(
        f"{API_URL}?{query}",
        headers={"Authorization": f"Bearer {api_key}", "Accept": "application/json"},
    )
    try:
        with opener(request, timeout=15) as response:
            payload = json.load(response)
        if payload["success"] is not True:
            raise SeriesError("the response does not report success")
        return [
            (date.fromisoformat(str(point["date"])[:10]), float(point["value"]))
            for point in payload["data"]["series"]
            if point["value"] is not None
        ]
    except urllib.error.HTTPError as error:
        if error.code == 422:
            return []
        raise SeriesError(f"the API answered HTTP {error.code}") from None
    except (urllib.error.URLError, TimeoutError):
        raise SeriesError("could not reach the API") from None
    except (KeyError, TypeError, json.JSONDecodeError):
        raise SeriesError("the response has an unexpected shape") from None


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Assess a delayed daily mention series.")
    parser.add_argument("identifier")
    parser.add_argument("--asset-class", default="stock", choices=ASSET_CLASSES)
    parser.add_argument("--days", type=int, default=7)
    parser.add_argument("--max-age-days", type=int, default=3)
    args = parser.parse_args(argv)
    try:
        points = fetch_series(
            args.identifier,
            args.asset_class,
            os.environ.get("ASSETFEED_API_KEY", "").strip(),
            args.days,
        )
        result = assess_series(points, datetime.now(timezone.utc).date(), args.max_age_days)
    except SeriesError as error:
        print(error, file=sys.stderr)
        return 1
    print(json.dumps(asdict(result), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
