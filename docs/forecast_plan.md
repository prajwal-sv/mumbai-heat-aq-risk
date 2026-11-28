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
