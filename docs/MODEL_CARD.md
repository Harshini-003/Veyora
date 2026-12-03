# Demand forecasting model card

The task is daily point forecasting of positive recorded unit sales. Negative-quantity returns are excluded and calendar days without records are assumed to have zero observed sales. Lost demand from stockouts is not estimated. Horizons are 7, 14, 30, 60 and 90 days, with at least three horizon-length windows plus 28 training days.

Two expanding-origin validation windows precede a separate final test tail. Validation MAE determines selection. Every model is scored on the final tail without using those outcomes for selection. The selected model is then refitted for future predictions. XGBoost recursively uses previous predictions for lag features beyond the forecast origin. MASE uses the seven-day seasonal naive error on each training prefix. WAPE is unavailable when actual volume is zero. Forecast bias is mean prediction minus actual.

## Synthetic-v1 evaluation

All-product aggregate, 300 days, 14-day horizon, deterministic sample seed 42. Forecast errors are in daily summed units unless shown as percentages.

| Model | Validation MAE | Test MAE | Test RMSE | Test WAPE | Test MASE | Test sMAPE | Test bias |
|---|---:|---:|---:|---:|---:|---:|---:|
| Seasonal naive | 2.1786 | 3.0714 | 3.7321 | 6.9467% | 1.1985 | 7.9809% | -2.7857 |
| SARIMA | 2.3114 | 4.0030 | 4.6778 | 9.0537% | 1.5620 | 9.9578% | -3.8681 |
| Exponential smoothing | 2.6859 | 2.1667 | 2.5424 | 4.9004% | 0.8455 | 5.2131% | -1.4714 |
| XGBoost | 2.7469 | 3.8646 | 4.7963 | 8.7406% | 1.5080 | 9.4278% | -3.5362 |
| Prophet | 2.8024 | 7.9383 | 8.3528 | 17.9541% | 3.0976 | 21.2203% | -7.9383 |
| Moving average | 9.7398 | 9.4388 | 10.8397 | 21.3478% | 3.6831 | 21.8534% | -2.7857 |
| Naive | 14.0357 | 19.2143 | 21.8844 | 43.4572% | 7.4976 | 52.0814% | -14.0357 |

Seasonal naive was selected using validation. Exponential smoothing scored best on the held-out tail. These results describe the synthetic fixture. Official M5 WRMSSE, calibrated prediction intervals, price/promotion covariates, hyperparameter search and SHAP are pending. Completed runs include held-out actuals, predictions and residuals.

Reproduce from `apps/api` with `python -c "from analytics import demo; from forecast import run; print(run(demo(), 14, True))"`.
