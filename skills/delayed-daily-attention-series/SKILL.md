---
name: delayed-daily-attention-series
description: >-
  Use when a bot reads a daily mention or attention series that arrives late, and must not treat
  the newest point as today's, fill missing days with zero or compare against too little history.
license: Apache-2.0
metadata:
  domain: algorithmic-trading
  subdomain: quant-research-alt-data
  tags: attention-data, publication-lag, staleness-gate, mention-counts, alternative-data
  brokers_frameworks: "AssetFeed chart data API; Python Standard Library"
  version: "1.0.0"
  author: algo-trading-skills-contributors
---

## When to Use

Use this skill when live code reads a daily count (mentions, posts, searches) from a source that publishes late. The last element of the array looks like "now" and often is not: it may be two days old, or much older after an outage. The helper turns the series into one of four states and returns a ratio only for the good one.

## When NOT to Use

- **For backtests over a revised history.** Availability lag in research belongs to `backtesting-alt-data-strategies-with-realistic-availability-lag`.
- **To screen raw posts for bots.** See `social-media-sentiment-signal-with-bot-filtering`.
- **As a trade trigger.** A ratio of counts says how much something is discussed, not which way a price will move.

## Prerequisites

- Python 3.10+, standard library only.
- For the bundled fetcher, `ASSETFEED_API_KEY` in the environment ([AssetFeed API](https://assetfeed.com/market-data/api?utm_source=github&utm_medium=pr&utm_campaign=integrations&utm_content=Algo-Trading-Skills)). `assess_series` works on any `[(date, value)]` list.

## Workflow

1. Request a short window; the fetcher asks for 7 days by default.
2. Pass the decision date as `as_of`. **Decision point: a point dated after `as_of` raises**, because it means the clocks or the join are wrong.
3. **Decision point: older than `max_age_days` is `STALE`** and gets no ratio. The default of 3 is a house choice that tolerates a two-day delay.
4. Compare the latest point with the mean of the earlier ones. **Decision point: fewer than `min_baseline_points`, or a zero mean, is `SHORT_HISTORY`.**
5. Report `missing_days`. Do not fill the gaps with zeros.
6. Branch on `status`. `NO_DATA`, `STALE` and `SHORT_HISTORY` mean "unknown", not "quiet".

> Full procedure: see `references/workflows.md`.
> Standards reference: see `references/standards.md`.
> Printable pre-flight checklist: see `assets/checklist.md`.

## Common Pitfalls

- **Reading `series[-1]` as today**: always carry its date with the value.
- **Filling an absent day with 0**: it lowers the baseline and manufactures a spike.
- **Including the latest point in its own baseline**: it shrinks every ratio towards 1.
- **Treating an uncovered symbol as zero attention**: the fetcher returns an empty list and the state is `NO_DATA`.
- **Printing the request on failure**: the header carries the key. Errors here report only the HTTP status.

## Verification

- Seven points `[10, 10, 10, 10, 10, 10, 30]` ending two days before `as_of` give `OK` with ratio 3.0.
- The same series read 12 days later gives `STALE` with no ratio.
- Removing one day reports `missing_days == 1`.
- Run `python -m unittest discover -s skills/delayed-daily-attention-series/scripts` and confirm a 100% pass rate.

## Related Skills

- `backtesting-alt-data-strategies-with-realistic-availability-lag`
- `social-media-sentiment-signal-with-bot-filtering`
- `lookahead-bias-elimination`
- `alternative-data-vendor-due-diligence-checklist`
