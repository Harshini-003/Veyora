"""Evaluate the M5 retail hierarchy using pre-origin dollar weights."""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

KEYS = ("item_id", "dept_id", "cat_id", "store_id", "state_id")
LEVELS = ((), ("state_id",), ("store_id",), ("cat_id",), ("dept_id",),
          ("state_id", "cat_id"), ("state_id", "dept_id"), ("store_id", "cat_id"),
          ("store_id", "dept_id"), ("item_id",), ("item_id", "state_id"), ("item_id", "store_id"))
HORIZON = 28


def score(series, history, actual, predicted, turnover):
    """Apply a separate dollar-normalized weight within each hierarchy level."""
    results = []
    for level in LEVELS:
        if level:
            codes = series.groupby(list(level), sort=False).ngroup().to_numpy()
        else:
            codes = np.zeros(len(series), dtype=int)
        count = int(codes.max()) + 1

        def aggregate(values):
            totals = np.zeros((count, values.shape[1]), dtype=np.float64)
            np.add.at(totals, codes, values)
            return totals

        demand = aggregate(history)
        errors = aggregate(predicted - actual)
        weights = np.bincount(codes, weights=turnover, minlength=count)
        if weights.sum() <= 0:
            raise ValueError("Dollar weights require positive pre-origin sales.")
        observed = demand > 0
        first = observed.argmax(axis=1)
        valid = (np.arange(demand.shape[1] - 1)[None, :] >= first[:, None]) & observed.any(axis=1)[:, None]
        steps = valid.sum(axis=1)
        scale = np.divide((np.diff(demand, axis=1) ** 2 * valid).sum(axis=1), steps,
                          out=np.zeros(count), where=steps > 0)
        weighted = weights > 0
        if np.any(weighted & (scale <= 0)):
            raise ValueError("WRMSSE is undefined for positively weighted zero-scale series.")
        rmsse = np.sqrt((errors[weighted] ** 2).mean(axis=1) / scale[weighted])
        results.append({"level": "/".join(level) or "total", "series": count,
                        "wrmsse": float(np.dot(weights[weighted] / weights.sum(), rmsse))})
    return {"wrmsse": float(np.mean([entry["wrmsse"] for entry in results])), "levels": results}


def evaluate(folder):
    sales = pd.read_csv(folder / "sales_train_evaluation.csv")
    calendar = pd.read_csv(folder / "calendar.csv", usecols=["d", "wm_yr_wk"]).set_index("d")
    prices = pd.read_csv(folder / "sell_prices.csv", usecols=["store_id", "item_id", "wm_yr_wk", "sell_price"])
    prices = prices.set_index(["store_id", "item_id", "wm_yr_wk"]).sell_price
    days = sorted((column for column in sales if column.startswith("d_")), key=lambda column: int(column[2:]))
    if len(days) < 4 * HORIZON or sales.duplicated(["item_id", "store_id"]).any():
        raise ValueError("Expected a chronological sales matrix with one row per item and store.")
    values = sales[days].to_numpy(dtype=np.float32)
    metadata = sales[list(KEYS)]
    outputs = {}
    for label, origin in [("validation", len(days) - 2 * HORIZON), ("held_out", len(days) - HORIZON)]:
        history = values[:, :origin]
        actual = values[:, origin:origin + HORIZON]
        turnover = np.zeros(len(sales), dtype=float)
        for column in range(origin - HORIZON, origin):
            week = calendar.loc[days[column], "wm_yr_wk"]
            index = pd.MultiIndex.from_arrays([metadata.store_id, metadata.item_id, np.full(len(sales), week)])
            unit = prices.reindex(index).to_numpy()
            if np.any(np.isnan(unit) & (values[:, column] > 0)):
                raise ValueError("Selling prices are missing for positive sales in the weighting window.")
            turnover += np.nan_to_num(unit) * values[:, column]
        weeks = history[:, -56:].reshape(len(sales), 8, 7)
        weekday = np.average(weeks, axis=1, weights=np.geomspace(.2, 1, 8))
        recent = weeks[:, -1, :].mean(axis=1)
        earlier = weeks[:, -5:-1, :].mean(axis=(1, 2))
        trend = (recent - earlier) / 2.5
        projected = np.maximum(0, np.tile(weekday, (1, 4)) + trend[:, None] * np.repeat(np.cumsum(.8 ** np.arange(1, 5)), 7))
        models = {"damped_weekday_trend": projected, "naive": np.repeat(history[:, -1:], HORIZON, axis=1),
                  "seasonal_naive": np.tile(history[:, -7:], (1, 4)),
                  "moving_average": np.repeat(history[:, -28:].mean(axis=1, keepdims=True), HORIZON, axis=1)}
        outputs[label] = {name: score(metadata, history, actual, guess, turnover) for name, guess in models.items()}
    winner = min(outputs["validation"], key=lambda name: outputs["validation"][name]["wrmsse"])
    return {"series": len(sales), "horizon": HORIZON, "selection": winner, **outputs}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    print(json.dumps(evaluate(args.directory), indent=2))


if __name__ == "__main__":
    main()
