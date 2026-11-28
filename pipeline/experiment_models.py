import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor, ExtraTreesRegressor, HistGradientBoostingRegressor

d = pd.read_csv("data/clean/daily_clean_final.csv", parse_dates=["date_ist"])
w = d[d["variable"] == "pm25"].pivot(index="date_ist", columns="station", values="clean_value").asfreq("D")
parts = {"today": w, "yesterday": w.shift(1), "mean_7d": w.rolling(7, min_periods=4).mean(), "target": w.shift(-1)}
rows = pd.DataFrame({k: v.unstack() for k, v in parts.items()}).dropna().reset_index()
rows["target_date"] = rows["date_ist"] + pd.Timedelta(days=1)
rows = rows[rows["target_date"] <= "2026-06-29"]  # July onwards is not used
inputs = ["today", "yesterday", "mean_7d"]

models = {
    "linear": LinearRegression(),
    "forest": RandomForestRegressor(n_estimators=100, random_state=42),
    "forest_tuned": RandomForestRegressor(n_estimators=200, min_samples_leaf=20, random_state=42),
    "extra_trees": ExtraTreesRegressor(n_estimators=200, min_samples_leaf=20, random_state=42),
    "boost": HistGradientBoostingRegressor(learning_rate=0.03, max_iter=200, max_depth=3, random_state=42),
    "boost_mae": HistGradientBoostingRegressor(loss="absolute_error", learning_rate=0.03, max_iter=200, max_depth=3, random_state=42),
}

results = []
for month in pd.period_range("2025-11", "2026-06", freq="M"):
    train = rows[rows["target_date"] < month.start_time]
    test = rows[rows["target_date"].dt.to_period("M") == month]
    print(month, "| train rows:", len(train), "| test rows:", len(test))
    out = pd.DataFrame({"month": str(month), "actual": test["target"], "baseline": test["today"]})
    for name, model in models.items():
        out[name] = model.fit(train[inputs], train["target"]).predict(test[inputs])
    results.append(out)
r = pd.concat(results)

names = ["baseline"] + list(models)
errors = r[names].sub(r["actual"], axis=0)
score = pd.DataFrame({"MAE": errors.abs().mean(), "RMSE": np.sqrt((errors ** 2).mean())})
monthly = errors.abs().groupby(r["month"]).mean()
score["months_better"] = monthly.lt(monthly["baseline"], axis=0).sum()
score["pass"] = [
    n not in ("baseline", "linear") and score.loc[n, "months_better"] >= 6
    and all(score.loc[n, c] < score.loc[ref, c] for c in ["MAE", "RMSE"] for ref in ["baseline", "linear"])
    for n in score.index
]
print(score.round(2))
