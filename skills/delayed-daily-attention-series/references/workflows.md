# Procedure

1. Fetch the mention series for one symbol. An HTTP 422 means the symbol is not covered and yields an empty list; other HTTP errors raise `SeriesError`.
2. Call `assess_series(points, as_of)` with the date of the decision in UTC, the same calendar the caller logs.
3. Store `latest_date`, `age_days`, `status` and `missing_days` next to any use of `ratio`, so a later review can see what was known.
4. Alert on a run of `STALE` results across many symbols: that is a feed problem, not a market one.

## Command line

```bash
python skills/delayed-daily-attention-series/scripts/delayed_daily_attention_series.py AAPL --asset-class stock
```

## Tests

```bash
python -m unittest discover -s skills/delayed-daily-attention-series/scripts
```
