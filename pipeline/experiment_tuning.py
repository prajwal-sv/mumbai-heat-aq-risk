from itertools import product
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import HistGradientBoostingRegressor

def make_rows(path):
    d = pd.read_csv(path, parse_dates=["date_ist"])
    wide = lambda v: d[d["variable"] == v].pivot(index="date_ist", columns="station", values="clean_value").asfreq("D")
    pm = wide("pm25")
    like_pm = lambda v: wide(v).reindex(index=pm.index, columns=pm.columns)
    parts = {"today": pm, "yesterday": pm.shift(1), "mean_7d": pm.rolling(7, min_periods=4).mean(),
             "pm10": like_pm("pm10"), "temp": like_pm("temperature"), "target": pm.shift(-1)}
    rows = pd.DataFrame({k: v.unstack() for k, v in parts.items()}).reset_index()
    rows = rows.dropna(subset=["today", "yesterday", "mean_7d", "target"])  # pm10 and temp may be blank
    rows["target_date"] = rows["date_ist"] + pd.Timedelta(days=1)
    return rows[rows["target_date"] <= "2026-06-29"]

old = make_rows("data/clean/daily_clean_final.csv")
both = make_rows("data/experiment/daily_clean_final.csv")
navi = both[~both["station"].isin(old["station"])]
train_sets = {23: old, 28: pd.concat([old, navi])}
input_sets = {"pm25": ["today", "yesterday", "mean_7d"],
              "pm25+pm10+temp": ["today", "yesterday", "mean_7d", "pm10", "temp"]}
months = pd.period_range("2025-11", "2026-06", freq="M")

def score(model, train_rows, inputs):
    out = []
    for m in months:
        train = train_rows[train_rows["target_date"] < m.start_time]
        test = old[old["target_date"].dt.to_period("M") == m]   # same test rows every time
        pred = test["today"] if model is None else model.fit(train[inputs], train["target"]).predict(test[inputs])
        out.append(pd.DataFrame({"month": str(m), "error": pred - test["target"]}))
    e = pd.concat(out)
    monthly = e["error"].abs().groupby(e["month"]).mean()
    return e["error"].abs().mean(), np.sqrt((e["error"] ** 2).mean()), monthly

base = score(None, old, [])
linear = score(LinearRegression(), old, input_sets["pm25"])
print("baseline MAE, RMSE:", round(base[0], 2), round(base[1], 2))
print("linear   MAE, RMSE:", round(linear[0], 2), round(linear[1], 2))

results = []
for (n, rows), (label, inputs) in product(train_sets.items(), input_sets.items()):
    print("running:", n, "stations,", label)
    for rate, depth, leaf in product([0.01, 0.03, 0.1], [2, 3, 5], [20, 100]):
        model = HistGradientBoostingRegressor(loss="absolute_error", learning_rate=rate, max_depth=depth,
                    min_samples_leaf=leaf, max_iter=200, early_stopping=False, random_state=42)
        mae, rmse, monthly = score(model, rows, inputs)
        wins = int((monthly < base[2]).sum())
        passed = wins >= 6 and mae < min(base[0], linear[0]) and rmse < min(base[1], linear[1])
        results.append({"stations": n, "inputs": label, "rate": rate, "depth": depth, "leaf": leaf,
                        "MAE": mae, "RMSE": rmse, "months_better": wins, "pass": passed})

r = pd.DataFrame(results).sort_values("MAE")
r.to_csv("data/experiment/tuning_results.csv", index=False)
print("\nTop 5 by MAE:")
print(r.head(5).round(2).to_string(index=False))
print("\nBest MAE in each group:")
print(r.groupby(["stations", "inputs"]).head(1).round(2).to_string(index=False))
print("\nSettings that passed:", int(r["pass"].sum()), "of", len(r))
