# M5 evaluation

The M5 competition files were not present in the review workspace. The WRMSSE implementation was checked on a synthetic hierarchy fixture. Real M5 model scores remain unavailable pending authorized data acquisition.

1. Sign in to Kaggle and accept the rules for [M5 Forecasting Accuracy](https://www.kaggle.com/competitions/m5-forecasting-accuracy/rules). Use the download option on the [competition data page](https://www.kaggle.com/competitions/m5-forecasting-accuracy/data) or run the command below with your locally configured Kaggle authentication. Keep credentials outside the repository.
2. Extract `sales_train_evaluation.csv`, `calendar.csv` and `sell_prices.csv` into `.local/m5/`. Keep these files out of screenshots, commits, distribution archives and public services unless permitted by the competition terms.
3. From the project root, run the evaluator. Capture scores in local output and review provenance before sharing.

```powershell
New-Item -ItemType Directory -Force .local/m5
kaggle competitions download -c m5-forecasting-accuracy -p .local/m5
Expand-Archive -LiteralPath .local/m5/m5-forecasting-accuracy.zip -DestinationPath .local/m5
.\.venv\Scripts\python.exe apps/api/m5.py .local/m5
```

The evaluator uses the complete available item/store hierarchy across 12 levels. For each 28-day origin, it derives dollar weights from the preceding 28 recorded days and scales series after their first nonzero sales. The earlier window ranks naive, seasonal naive, moving-average and damped weekday trend models. A later window is held out. These windows are a reproducible retrospective evaluation within the published sales matrix. Competition leaderboard claims require the original evaluation protocol and submission files. Review the machine's available RAM before attempting the full matrix, which can consume several GB.
