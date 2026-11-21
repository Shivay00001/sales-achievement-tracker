# Sales Achievement Tracker

Built by [VisionQuantech](https://visionquantech.com) — AI agents, apps & tools for small businesses.

Track achievement % vs target over months -> per-month %, best / worst month, trend, and an on-pace projection for the current month.

## Run

```bash
python3 app.py            # http://localhost:8000
PORT=9001 python3 app.py  # custom port
```

Stdlib only. No keys, no sign-in, nothing uploaded.

## Tests

```bash
python3 test_sim.py    # engine tests, no server
python3 test_live.py   # live-server HTTP tests
```

## Rules

- Achievement % = actual / target x 100 per month; overall % uses summed totals; average % is the mean of monthly %.
- Trend = second-half average % minus first-half average % (percentage points).
- On-pace projection (when days_elapsed / days_in_month are given for the last month): projected = actual / days_elapsed x days_in_month — assumes sales continue at the same daily rate; an assumption, not a forecast.