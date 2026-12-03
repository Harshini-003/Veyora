# Demand forecasting model card

The task is daily point forecasting of positive recorded unit sales. Negative-quantity returns are excluded and calendar days without records are assumed to have zero observed sales. Lost demand from stockouts is not estimated. Horizons are 7, 14, 30, 60 and 90 days, with at least three horizon-length windows plus 28 training days.

Two expanding-origin validation windows precede a separate final test tail. Validation MAE determines selection. Every model is scored on the final tail without using those outcomes for selection. The selected model is then refitted for future predictions. XGBoost recursively uses previous predictions for lag features beyond the forecast origin. MASE uses the seven-day seasonal naive error on each training prefix. WAPE is unavailable when actual volume is zero. Forecast bias is mean prediction minus actual.

## Original synthetic-v1 comparison before calibration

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

Seasonal naive was selected using validation. Exponential smoothing scored best on the held-out tail. These results describe the synthetic fixture. This original run did not reserve a separate calibration window. The updated comparison below supersedes it.

Reproduce from `apps/api` with `python -c "from analytics import demo; from forecast import run; print(run(demo(), 14, True))"`.


## Review build with a separate calibration window

Model selection uses two expanding validation windows before calibration. Calibration uses up to ten consecutive, disjoint forecast blocks after validation and before the final holdout. For each lead day, the implementation takes the finite-sample rank ceiling((n + 1) × 0.8) of the absolute calibration errors. It clips the lower bound at zero for nonnegative demand. It omits intervals when fewer than four blocks fit or calibration fails. The rolling errors may be dependent, so the nominal level does not imply a distribution-free time-series guarantee.

| Model | Validation MAE | Held-out MAE |
|---|---:|---:|
| Exponential smoothing | 2.1636 | 2.1667 |
| Seasonal naive | 2.7143 | 3.0714 |
| XGBoost | 2.9676 | 3.8646 |
| Prophet | 4.5255 | 7.9661 |
| SARIMA | 4.5682 | 4.0030 |
| Moving average | 9.2041 | 9.4388 |
| Naive | 14.4286 | 19.2143 |

All values are daily summed units for the same 300-day synthetic aggregate and 14-day horizon. Exponential smoothing led validation. The nominal 80% intervals covered 13 of 14 held-out days (92.86%). This is one short test window. The Windows development environment agreed on selection and coverage and measured mean width of 7.42 units/day. Numerical fits can vary by runtime; Windows logged validation MAE of 2.1635 for exponential smoothing and 4.4361 for Prophet.

The XGBoost candidate records split gain and native TreeSHAP contributions on up to 28 recent lag inputs using the final fitted booster. Explanations are descriptive, with lag inputs that can be correlated. Only the application-generated XGBoost candidate is persisted in native UBJ format. The database retains its checksum, size, library version, dataset version and run parameters.
