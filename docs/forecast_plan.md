# Forecast final check (written 28 Nov 2026, before running it)

Practice result (target days Nov 2025 to 29 Jun 2026), MAE / RMSE:
baseline 8.41 / 16.03, linear 8.64 / 15.06, boost_mae 8.15 / 14.42.
boost_mae beat the baseline on MAE in 6 of 8 months. Six models were tried.

Frozen model: HistGradientBoostingRegressor(loss="absolute_error",
learning_rate=0.03, max_iter=200, max_depth=3, early_stopping=False, random_state=42)
Inputs: today, yesterday, mean_7d.

Final check, run once:
- Train on target days up to 12 Nov 2026.
- Test on target days 13 Nov 2026 to 31 Jan 2027.
- Pass: MAE and RMSE both lower than the baseline and Linear Regression on the same rows.
- If it fails, report that and show no forecast.

## Second candidate (added 28 Nov 2026, before any final check)

Tuning: 72 results on the same practice months, 38 passed. Best MAE / RMSE: 8.07 / 14.34.
HistGradientBoostingRegressor(loss="absolute_error", learning_rate=0.1, max_depth=3,
min_samples_leaf=20, max_iter=200, early_stopping=False, random_state=42)
Inputs: today, yesterday, mean_7d.
Training rows: the original 23 stations plus 5 Navi Mumbai stations (6943, 3409471,
3409475, 3409477, 3409487). Test rows: the original 23 stations only.

The first frozen model stays the primary one. The second is reported beside it,
and we do not switch the primary after seeing final results.

## Note (28 Nov 2026)

run_all.py was run after both candidates were recorded. Its pooled baseline, linear and
forest scores included some target days after 12 Nov. The boosting candidates were not
scored on those days. Candidate settings and the final test rule were not changed.

Final check test stations: the 23 listed in docs/stations_config_23.json.
