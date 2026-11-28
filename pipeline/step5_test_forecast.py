import os

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression


def make_model_data():
    """Make one row per station and day for the forecast models."""
    daily_data = pd.read_csv(
        "data/clean/daily_clean_final.csv",
        parse_dates=["date_ist"],
    )

    # Put each station's PM2.5 readings in its own column.
    pm25 = daily_data[daily_data["variable"] == "pm25"]
    pm25 = pm25.pivot(
        index="date_ist",
        columns="station",
        values="clean_value",
    )

    # Add missing calendar days so gaps are not skipped.
    all_dates = pd.date_range(pm25.index.min(), pm25.index.max())
    pm25 = pm25.reindex(all_dates)

    station_tables = []
    for station in pm25.columns:
        station_pm25 = pm25[station]
        station_data = pd.DataFrame({
            "today": station_pm25,
            "yesterday": station_pm25.shift(1),
            "mean_7d": station_pm25.rolling(7, min_periods=4).mean(),
            "tomorrow": station_pm25.shift(-1),
        })

        # Use only days where every required value is available.
        station_data = station_data.dropna()
        station_data["station"] = station
        station_tables.append(station_data)

    return pd.concat(station_tables)


def calculate_errors(actual_values, predicted_values):
    """Return mean absolute error and root mean squared error."""
    difference = actual_values - predicted_values
    mae = difference.abs().mean()
    rmse = np.sqrt((difference ** 2).mean())
    return round(float(mae), 1), round(float(rmse), 1)


def main():
    model_data = make_model_data()

    # Train on older days and test on later days.
    train_data = model_data[model_data.index <= "2026-06-29"]
    test_data = model_data[model_data.index >= "2026-07-01"].copy()
    input_columns = ["today", "yesterday", "mean_7d"]

    linear_model = LinearRegression()
    linear_model.fit(train_data[input_columns], train_data["tomorrow"])

    forest_model = RandomForestRegressor(
        n_estimators=100,
        random_state=42,
    )
    forest_model.fit(train_data[input_columns], train_data["tomorrow"])

    test_data["linear_prediction"] = linear_model.predict(
        test_data[input_columns]
    )
    test_data["forest_prediction"] = forest_model.predict(
        test_data[input_columns]
    )

    print("train rows:", len(train_data), "| test rows:", len(test_data))

    actual_values = test_data["tomorrow"]
    baseline_error = calculate_errors(actual_values, test_data["today"])
    linear_error = calculate_errors(
        actual_values,
        test_data["linear_prediction"],
    )
    forest_error = calculate_errors(
        actual_values,
        test_data["forest_prediction"],
    )

    print(
        "ALL STATIONS",
        "| baseline:", baseline_error,
        "| linear:", linear_error,
        "| forest:", forest_error,
    )

    # Save the three model scores for each station.
    results = []
    for station in test_data["station"].unique():
        station_data = test_data[test_data["station"] == station]
        actual_values = station_data["tomorrow"]

        predictions = [
            ("baseline", station_data["today"]),
            ("linear", station_data["linear_prediction"]),
            ("forest", station_data["forest_prediction"]),
        ]

        for model_name, predicted_values in predictions:
            mae, rmse = calculate_errors(actual_values, predicted_values)
            results.append({
                "station": station,
                "model": model_name,
                "test_days": len(station_data),
                "MAE": mae,
                "RMSE": rmse,
            })

    os.makedirs("models_saved", exist_ok=True)
    results_table = pd.DataFrame(results)
    results_table.to_csv("models_saved/model_comparison.csv", index=False)
    print("Saved models_saved/model_comparison.csv")


if __name__ == "__main__":
    main()
