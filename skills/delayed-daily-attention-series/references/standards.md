# Standards and sources

| Item | Source | What it supports |
|---|---|---|
| Endpoint `GET /api/v2/get_chart_data` with `class`, `identifier`, `kind`, `days`; bearer key; `data.series[]` of `date` and `value` | [AssetFeed API documentation](https://assetfeed.com/market-data/api?utm_source=github&utm_medium=pr&utm_campaign=integrations&utm_content=Algo-Trading-Skills) | `fetch_series` |
| `max_age_days = 3`, `min_baseline_points = 4` | None. Configurable house defaults | `assess_series` |

No exchange or regulatory rule governs these thresholds. Confirm that the data licence permits your use before building on a feed.
