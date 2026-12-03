"""Calculations shared by public sample and private datasets."""
import csv
import io
import math
from random import Random
from statistics import NormalDist

import numpy as np
import pandas as pd


def demo():
    rng = Random(42)
    rows = []
    for i, day in enumerate(pd.date_range("2025-01-01", periods=300)):
        for product, category, price, stock, lead in [
            ("Atlas", "Hardware", 48, 48, 8),
            ("Lyra", "Lighting", 74, 720, 6),
            ("Orion", "Hardware", 32, 160, 5),
        ]:
            quantity = max(1, round(12 + i / 60 + 5 * math.sin(i * 2 * math.pi / 7)
                                    + 3 * math.sin(i / 25) + rng.uniform(-2, 2)))
            rows.append((day.date().isoformat(), product, category, "Central",
                         f"C{rng.randrange(60):03}", f"T{len(rows)}", quantity,
                         price, stock, lead, "USD"))
    return pd.DataFrame(rows, columns=["date", "product", "category", "store",
                        "customer", "transaction", "quantity", "price", "stock",
                        "lead_time", "currency"])


FIELDS = ("date", "product", "quantity", "price", "store", "category", "region",
          "customer", "transaction", "currency", "stock", "lead_time", "unit_cost", "ordering_cost", "annual_holding_cost")
NUMERIC = ("quantity", "price", "stock", "lead_time", "unit_cost", "ordering_cost", "annual_holding_cost")


def read_upload(raw, extension):
    buffer = io.BytesIO(raw)
    if extension == "xlsx":
        from zipfile import ZipFile
        with ZipFile(buffer) as archive:
            if sum(entry.file_size for entry in archive.infolist()) > 30_000_000:
                raise ValueError("Expanded spreadsheet exceeds 30 MB.")
        buffer.seek(0)
        return pd.read_excel(buffer, dtype=str, nrows=100_001)
    return pd.read_csv(buffer, dtype=str, nrows=100_001, encoding="utf-8-sig")


def clean(raw, mapping, deduplicate=True, date_format=None):
    if len(raw) > 100_000:
        raise ValueError("Use at most 100,000 rows.")
    source = {field: mapping.get(field, field) for field in FIELDS if mapping.get(field, field) in raw}
    if any(field not in source for field in ("date", "product", "quantity")):
        raise ValueError("Map date, product and quantity before processing.")
    if len(set(source.values())) != len(source):
        raise ValueError("Map each source column to a single field.")
    frame = pd.DataFrame({field: raw[column] for field, column in source.items() if column in raw})
    for field in set(frame) - set(NUMERIC):
        frame[field] = frame[field].astype("string").str.strip().replace("", pd.NA)
    missing = {column: int(count) for column, count in frame.isna().sum().items()}
    duplicates = int(frame.duplicated().sum())
    if deduplicate:
        frame = frame.drop_duplicates().copy()
    frame["date"] = pd.to_datetime(frame["date"], format=date_format or "ISO8601",
                                   errors="coerce", utc=True).dt.strftime("%Y-%m-%d")
    invalid = frame[["date", "product", "quantity"]].isna().any(axis=1)
    for name in NUMERIC:
        if name in frame:
            values = pd.to_numeric(frame[name], errors="coerce").replace([np.inf, -np.inf], np.nan)
            invalid |= (values.isna() if name == "quantity" else frame[name].notna() & (values.isna() | (values < 0)))
            frame[name] = values
    removed = int(invalid.sum())
    frame = frame.loc[~invalid].reset_index(drop=True)
    if frame.empty:
        raise ValueError("No valid observations remain.")
    lower, upper = frame.quantity.quantile([.25, .75])
    iqr = upper - lower
    quality = {"original": len(raw), "processed": len(frame), "invalid": removed,
               "duplicates": duplicates, "deduplicated": deduplicate, "missing": missing,
               "remaining_missing": {k: int(v) for k, v in frame.isna().sum().items()},
               "flagged_outliers": int(((frame.quantity < lower - 1.5 * iqr)
                                        | (frame.quantity > upper + 1.5 * iqr)).sum()),
               "retention_pct": round(100 * len(frame) / len(raw), 2)}
    return frame, quality


def trend(frame):
    totals = frame.assign(demand=frame.quantity.clip(lower=0)).groupby("date").demand.sum()
    return [{"date": str(day), "value": round(float(value), 2)} for day, value in totals.items()]


def overview(frame):
    sales = frame.quantity.clip(lower=0)
    values = {"observations": len(frame), "units_sold": float(sales.sum()),
              "returned_units": float(-frame.quantity.clip(upper=0).sum()),
              "products": int(frame["product"].nunique())}
    if "price" in frame and "currency" in frame:
        priced = frame.dropna(subset=["price", "currency"])
        values["net_sales"] = {str(k): round(float(v), 2) for k, v in
                              (priced.price * priced.quantity).groupby(priced.currency).sum().items()}
        values["unpriced_rows"] = len(frame) - len(priced)
    return values


def explore(frame):
    quantity = frame.quantity
    daily = pd.DataFrame(trend(frame))
    weekday = pd.to_datetime(daily.date).dt.day_name()
    counts, bins = np.histogram(quantity, bins=10)
    pct = quantity.quantile([.25, .5, .75])
    return {"statistics": {"mean": float(quantity.mean()), "median": float(pct.loc[.5]),
                           "mode": float(quantity.mode().iloc[0]),
                           "std": float(quantity.std(ddof=0)), "variance": float(quantity.var(ddof=0)),
                           "q1": float(pct.loc[.25]), "q3": float(pct.loc[.75]),
                           "iqr": float(pct.loc[.75] - pct.loc[.25])},
            "histogram": [{"from": float(a), "to": float(b), "count": int(c)}
                          for a, b, c in zip(bins, bins[1:], counts)],
            "seasonality": daily.groupby(weekday).value.mean().round(2).to_dict(),
            "product_units": frame.groupby("product").quantity.sum().nlargest(25).to_dict()}


def customer_segments(frame):
    from sklearn.cluster import KMeans
    from sklearn.metrics import silhouette_score
    from sklearn.preprocessing import StandardScaler

    required = {"customer", "transaction", "price", "currency"}
    if not required.issubset(frame):
        raise ValueError("RFM requires customer, transaction, price and currency.")
    purchases = frame.loc[frame.quantity > 0].dropna(subset=list(required)).copy()
    if purchases.currency.nunique() != 1:
        raise ValueError("Use a single currency for RFM.")
    reference = pd.to_datetime(frame.date.max()) + pd.Timedelta(days=1)
    purchases["elapsed"] = (reference - pd.to_datetime(purchases.date)).dt.days
    purchases["spend"] = purchases.price * purchases.quantity
    rfm = purchases.groupby("customer").agg(recency=("elapsed", "min"),
                                           frequency=("transaction", "nunique"),
                                           monetary=("spend", "sum"))
    if len(rfm) < 4:
        raise ValueError("Include at least four identifiable purchasing customers.")
    scaled = StandardScaler().fit_transform(np.log1p(rfm))
    scores, profiles = [], {}
    maximum = min(5, len(rfm) - 1, len(np.unique(scaled, axis=0)))
    for k in range(2, maximum + 1):
        model = KMeans(n_clusters=k, random_state=42, n_init=10).fit(scaled)
        score = silhouette_score(scaled, model.labels_, sample_size=min(2000, len(rfm)), random_state=42)
        scores.append({"clusters": k, "silhouette": round(float(score), 4), "inertia": float(model.inertia_)})
        profiles[k] = rfm.assign(cluster=model.labels_)
    if not scores:
        raise ValueError("Customer histories lack sufficient variation for clustering.")
    chosen = max(scores, key=lambda entry: entry["silhouette"])["clusters"]
    groups = profiles[chosen].groupby("cluster")
    return {"reference_date": reference.date().isoformat(), "candidates": scores,
            "segments": groups.agg(customers=("recency", "size"), recency_days=("recency", "median"),
                                   transactions=("frequency", "median"),
                                   gross_spend=("monetary", "sum")).round(2).reset_index().to_dict("records")}


def inventory(frame, service=.95):
    if not {"stock", "lead_time"}.issubset(frame):
        raise ValueError("Map stock and lead time to calculate inventory exposure.")
    rows = []
    for product, history in frame.groupby("product"):
        latest = history[history.date.eq(history.date.max())]
        if latest[["stock", "lead_time"]].isna().any().any() or len(latest[["stock", "lead_time"]].drop_duplicates()) != 1:
            continue
        stock, lead = (float(latest[column].iloc[0]) for column in ("stock", "lead_time"))
        end = pd.Timestamp(history.date.max())
        start = max(pd.Timestamp(history.date.min()), end - pd.Timedelta(days=27))
        observed = history.assign(day=pd.to_datetime(history.date), demand=history.quantity.clip(lower=0))
        daily = observed.groupby("day").demand.sum().reindex(pd.date_range(start, end), fill_value=0)
        mean = float(daily.mean())
        safety = NormalDist().inv_cdf(service) * float(daily.std(ddof=0)) * math.sqrt(lead)
        point = mean * lead + safety
        coverage = stock / mean if mean else None
        risk = ("Critical shortage" if stock < mean * lead else "High shortage risk" if stock < point
                else "Excess inventory" if coverage is not None and coverage > 90
                else "Overstock risk" if coverage is not None and coverage > max(30, 2 * lead)
                else "Healthy inventory" if mean else "Insufficient demand evidence")
        ordering = latest.get("ordering_cost", pd.Series(dtype=float)).dropna().unique()
        holding = latest.get("annual_holding_cost", pd.Series(dtype=float)).dropna().unique()
        eoq = math.sqrt(2 * 365 * mean * ordering[0] / holding[0]) if len(ordering) == len(holding) == 1 and holding[0] > 0 else None
        coefficient = float(daily.std(ddof=0)) / mean if mean else None
        variability = ("X" if coefficient <= .25 else "Y" if coefficient <= .5 else "Z") if coefficient is not None else None
        rows.append({"product": str(product), "stock": stock, "lead_days": lead,
                     "daily_demand": round(mean, 2), "coverage_days": round(coverage, 2) if coverage is not None else None,
                     "safety_stock": round(safety, 2), "reorder_point": round(point, 2),
                     "order_units": max(0, math.ceil(point - stock)), "eoq_units": round(eoq, 2) if eoq is not None else None,
                     "xyz": variability, "risk": risk})
    if {"price", "currency"}.issubset(frame) and frame.currency.nunique() == 1 and frame[["price", "currency"]].notna().all().all():
        gross = (frame.price * frame.quantity.clip(lower=0)).groupby(frame["product"]).sum().sort_values(ascending=False)
        total = gross.sum()
        if total > 0:
            prior_share = (gross.cumsum() - gross) / total
            for row in rows:
                share = prior_share.loc[row["product"]]
                row["abc"] = "A" if share < .8 else "B" if share < .95 else "C"
    return rows


def csv_bytes(records):
    if not records:
        return b""
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=list(records[0]))
    writer.writeheader()
    for record in records:
        writer.writerow({k: "'" + v if isinstance(v, str) and
                         (v.startswith(("\t", "\n", "\r")) or v.lstrip().startswith(("=", "+", "-", "@")))
                         else v for k, v in record.items()})
    return stream.getvalue().encode("utf-8")
