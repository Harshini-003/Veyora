"""Chronological point forecast comparison on bounded, daily data."""
import math
from time import perf_counter

import numpy as np
import pandas as pd


def predict(name, history, days):
    if name == "Naive":
        return [history[-1]] * days
    if name == "Seasonal naive":
        return np.resize(history[-7:], days)
    if name == "Moving average":
        return [np.mean(history[-7:])] * days
    if name == "Exponential smoothing":
        from statsmodels.tsa.holtwinters import ExponentialSmoothing
        return ExponentialSmoothing(history, trend="add", seasonal="add", seasonal_periods=7).fit().forecast(days)
    if name == "SARIMA":
        from statsmodels.tsa.statespace.sarimax import SARIMAX
        fitted = SARIMAX(history, order=(1, 1, 0), seasonal_order=(1, 0, 0, 7)).fit(disp=False, maxiter=50)
        if not fitted.mle_retvals.get("converged"):
            raise ValueError("SARIMA optimization did not converge.")
        return fitted.forecast(days)
    if name == "Prophet":
        from prophet import Prophet
        dates = pd.date_range("2000-01-01", periods=len(history) + days)
        model = Prophet(yearly_seasonality=False, daily_seasonality=False,
                        weekly_seasonality=True, uncertainty_samples=0)
        model.fit(pd.DataFrame({"ds": dates[:len(history)], "y": history}), seed=42)
        return model.predict(pd.DataFrame({"ds": dates[-days:]})).yhat.to_numpy()
    model = train_xgboost(history)
    recursive = list(history)
    for _ in range(days):
        recursive.append(max(0, float(model.predict([lag_features(recursive)])[0])))
    return recursive[-days:]


XGB_FEATURES = ("Lag 1", "Lag 7", "Lag 14", "7-day average", "7-day standard deviation")


def lag_features(prior):
    return [prior[-1], prior[-7], prior[-14], np.mean(prior[-7:]), np.std(prior[-7:])]


def train_xgboost(history):
    from xgboost import XGBRegressor

    model = XGBRegressor(n_estimators=60, max_depth=3, random_state=42, n_jobs=1, verbosity=0)
    model.fit([lag_features(history[:i]) for i in range(14, len(history))], history[14:])
    return model


def explain_xgboost(history, save_artifact):
    from xgboost import DMatrix

    model = train_xgboost(history)
    booster = model.get_booster()
    recent = [lag_features(history[:i]) for i in range(max(14, len(history) - 28), len(history))]
    contributions = booster.predict(DMatrix(recent), pred_contribs=True)
    importance = booster.get_score(importance_type="gain")
    features = [{"feature": name, "split_gain": round(float(importance.get(f"f{i}", 0)), 4),
                 "mean_abs_shap": round(float(np.abs(contributions[:, i]).mean()), 4),
                 "latest_shap": round(float(contributions[-1, i]), 4)}
                for i, name in enumerate(XGB_FEATURES)]
    result = {"features": features, "rows_explained": len(recent),
              "note": "TreeSHAP describes the XGBoost candidate on recent observed lag inputs. Contributions explain model output, not causality."}
    if save_artifact:
        result["artifact"] = save_artifact(bytes(booster.save_raw(raw_format="ubj")))
    return result


def metrics(actual, predicted, history):
    error = predicted - actual
    absolute = np.abs(error)
    volume = np.abs(actual).sum()
    scale = np.abs(history[7:] - history[:-7]).mean()
    symmetric = np.abs(actual) + np.abs(predicted)
    return {"mae": round(float(absolute.mean()), 4),
            "rmse": round(math.sqrt(float((error ** 2).mean())), 4),
            "wape_pct": round(float(100 * absolute.sum() / volume), 4) if volume else None,
            "mase": round(float(absolute.mean() / scale), 4) if scale else None,
            "smape_pct": round(float(200 * np.divide(absolute, symmetric, out=np.zeros_like(absolute),
                                                      where=symmetric != 0).mean()), 4),
            "bias_units": round(float(error.mean()), 4)}


def run(frame, days, advanced=False, save_artifact=None):
    observed = frame.assign(day=pd.to_datetime(frame.date), demand=frame.quantity.clip(lower=0))
    grouped = observed.groupby("day").demand.sum()
    if (grouped.index.max() - grouped.index.min()).days > 3650:
        raise ValueError("Forecast date range cannot exceed ten years.")
    daily = grouped.asfreq("D", fill_value=0)
    history = daily.to_numpy(dtype=float)
    if len(history) < 3 * days + 28:
        raise ValueError(f"This horizon requires at least {3 * days + 28} days of history.")
    models = ["Naive", "Seasonal naive", "Moving average", "Exponential smoothing"]
    if advanced:
        models.extend(["SARIMA", "XGBoost", "Prophet"])
    leaderboard, failures = [], {}
    cutoff = len(history) - days
    blocks = min(10, max(0, (len(history) - 28) // days - 3))
    blocks = blocks if blocks >= 4 else 0
    validation_end = cutoff - blocks * days

    def score(name, origin):
        guess = np.maximum(0, predict(name, history[:origin], days))
        if not np.isfinite(guess).all():
            raise ValueError("Forecast produced non-finite predictions.")
        return metrics(history[origin:origin + days], guess, history[:origin])

    for name in models:
        start = perf_counter()
        try:
            folds = [score(name, validation_end - 2 * days), score(name, validation_end - days)]
        except (ValueError, RuntimeError, ImportError, np.linalg.LinAlgError) as error:
            failures[name] = str(error) if isinstance(error, ValueError) else type(error).__name__
            continue
        leaderboard.append({"model": name, "validation_mae": round(np.mean([s["mae"] for s in folds]), 4),
                            "validation_folds": folds, "validation_seconds": round(perf_counter() - start, 4)})
    leaderboard.sort(key=lambda item: item["validation_mae"])
    selected = leaderboard[0]["model"]
    for entry in leaderboard:
        try:
            entry["test"] = score(entry["model"], cutoff)
        except (ValueError, RuntimeError, ImportError, np.linalg.LinAlgError):
            entry["test"] = None
    test_prediction = np.maximum(0, predict(selected, history[:cutoff], days))
    held_out = [{"date": date.date().isoformat(), "actual": float(actual),
                 "predicted": round(float(estimate), 2), "residual": round(float(actual - estimate), 2)}
                for date, actual, estimate in zip(daily.index[cutoff:], history[cutoff:], test_prediction)]
    future = np.maximum(0, predict(selected, history, days))
    if not np.isfinite(future).all():
        raise ValueError("Selected model could not fit the full history.")
    dates = pd.date_range(daily.index[-1] + pd.Timedelta(days=1), periods=days)
    intervals = interval_review(selected, history, days, cutoff, blocks, test_prediction, dates, future)
    explanation = explain_xgboost(history, save_artifact) if any(item["model"] == "XGBoost" for item in leaderboard) else None
    return {"xgboost_explanation": explanation, "intervals": intervals, "model": selected, "horizon": days, "seed": 42, "history_days": len(daily),
            "start": str(daily.index[0].date()), "end": str(daily.index[-1].date()),
            "models": leaderboard, "failures": failures, "held_out": held_out,
            "predictions": [{"date": str(date.date()), "value": round(float(value), 2)}
                            for date, value in zip(dates, future)],
            "assumption": "Days without observations are treated as zero recorded sales. Returns are excluded from demand."}


def interval_review(model, history, days, cutoff, blocks, held_out, dates, future):
    """Estimate horizon-wise widths from non-overlapping pre-test forecast blocks."""
    if not blocks:
        return None
    residuals = []
    for origin in range(cutoff - blocks * days, cutoff, days):
        try:
            predicted = np.maximum(0, predict(model, history[:origin], days))
        except (ValueError, RuntimeError, ImportError, np.linalg.LinAlgError):
            return None
        if not np.isfinite(predicted).all():
            return None
        residuals.append(np.abs(history[origin:origin + days] - predicted))
    level = .8
    index = math.ceil((blocks + 1) * level) - 1
    width = np.sort(residuals, axis=0)[index]
    actual = history[cutoff:]
    return {"nominal_level": level, "calibration_blocks": blocks,
            "held_out_coverage": float(np.mean(np.abs(actual - held_out) <= width)),
            "mean_interval_width": float(np.mean(np.minimum(held_out, width) + width)),
            "method": "Horizon-wise rolling absolute-error quantiles. Time dependence and demand shifts can change coverage.",
            "points": [{"date": date.date().isoformat(), "lower": float(max(0, value - span)),
                        "upper": float(value + span)} for date, value, span in zip(dates, future, width)]}
