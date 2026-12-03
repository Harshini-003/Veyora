"""Analytical summaries that use only explicitly mapped inputs."""
from decimal import Decimal

import numpy as np
import pandas as pd


def calendar_patterns(frame):
    dated = frame.assign(day=pd.to_datetime(frame.date), demand=frame.quantity.clip(lower=0))
    daily = dated.groupby("day").demand.sum()
    monthly = daily.groupby(daily.index.to_period("M")).sum()
    quarterly = daily.groupby(daily.index.to_period("Q")).sum()
    peak = daily.idxmax()
    low = daily.idxmin()
    return {
        "monthly": [{"period": str(period), "units": float(value)} for period, value in monthly.items()],
        "quarterly": [{"period": str(period), "units": float(value)} for period, value in quarterly.items()],
        "peak": {"date": peak.date().isoformat(), "units": float(daily.loc[peak])},
        "low": {"date": low.date().isoformat(), "units": float(daily.loc[low])},
    }


def revenue(frame):
    if not {"price", "currency"}.issubset(frame):
        return []
    valid = frame.dropna(subset=["price", "currency"]).copy()
    if valid.empty:
        return []
    valid["net"] = [Decimal(str(q)) * Decimal(str(p)) for q, p in zip(valid.quantity, valid.price)]
    groups = ["currency", *[name for name in ("product", "category", "store") if name in frame]]
    result = []
    for dimension in groups:
        keys = ["currency"] if dimension == "currency" else ["currency", dimension]
        for values, rows in valid.groupby(keys, dropna=False):
            currency, *label = values
            sales = sum(rows.net, Decimal(0))
            gross = sum(rows.loc[rows.quantity.gt(0), "net"], Decimal(0))
            record = {"currency": str(currency), "dimension": dimension,
                      "group": str(label[0]) if label else str(currency),
                      "gross_sales": float(round(gross, 2)),
                      "net_sales": float(round(sales, 2)),
                      "return_value": float(round(gross - sales, 2)),
                      "cost_of_goods": None, "gross_profit": None, "gross_margin_pct": None}
            if "unit_cost" in rows and rows.unit_cost.notna().all():
                cost = sum((Decimal(str(q)) * Decimal(str(c)) for q, c in zip(rows.quantity, rows.unit_cost)), Decimal(0))
                profit = sales - cost
                record.update(cost_of_goods=float(round(cost, 2)), gross_profit=float(round(profit, 2)),
                              gross_margin_pct=float(round(100 * profit / sales, 2)) if sales > 0 else None)
            result.append(record)
    return result[:250]


def relations(frame):
    numeric = frame.select_dtypes(include="number").dropna(axis=1, how="all")
    correlation = numeric.corr().replace({np.nan: None})
    comparison = [{"feature": str(name), **values.to_dict()} for name, values in correlation.iterrows()]
    box = frame.quantity.quantile([0, .25, .5, .75, 1])
    return {"correlations": comparison,
            "quantity_box": [{"min": float(box.loc[0]), "q1": float(box.loc[.25]),
                              "median": float(box.loc[.5]), "q3": float(box.loc[.75]), "max": float(box.loc[1])}]}
