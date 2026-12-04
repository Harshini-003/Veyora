# VEYORA final product review

Celestial Noir · Local approval build

Open the [landing page](http://127.0.0.1:3015), [public demo](http://127.0.0.1:3015/workspace?demo=1), [private workspace](http://127.0.0.1:3015/workspace), or [Swagger API](http://127.0.0.1:8015/docs). Register an example.test account for a private review and use Celestial Retail for synthetic data.

These images were captured from the running Next.js application in Edge using Playwright and synthetic fixtures. The screenshots use reduced motion so text and values remain legible during review. To see the landing animation, open the local site with system motion enabled.

## Complete landing page

Product positioning, navigation and links to the public sample and private workspace.

![Complete landing page](screenshots/final/01-landing-page.png)

## Hero and interactive constellation

The design uses the approved gold palette, illuminated nodes, ripples and digital rain.

![Hero and interactive constellation](screenshots/final/02-hero.png)

## Sign-in

Email and password forms with account recovery and a direct path to the public demo.

![Sign-in](screenshots/final/03-login.png)

## Registration

A new account receives a private workspace.

![Registration](screenshots/final/04-registration.png)

## Executive dashboard

Synthetic data is identified. Filters, demand and inventory signals use computed values.

![Executive dashboard](screenshots/final/05-executive-dashboard.png)

## Data Studio

CSV/XLSX preview, column mapping and quality checks.

![Data Studio](screenshots/final/06-data-studio.png)

## Dataset quality report

A synthetic duplicate fixture demonstrates row counts and cleaning feedback.

![Dataset quality report](screenshots/final/07-dataset-quality.png)

## Exploratory analysis

Quantity distributions, descriptive statistics and correlations.

![Exploratory analysis](screenshots/final/08-exploratory-analysis.png)

## Demand forecasting

Point forecasts, prediction intervals, error metrics and XGBoost contributions.

![Demand forecasting](screenshots/final/09-demand-forecasting.png)

## Model comparison

Validation and held-out results for the forecast candidates.

![Model comparison](screenshots/final/10-model-comparison.png)

## Customer segmentation

RFM cluster profiles and candidate silhouette results.

![Customer segmentation](screenshots/final/11-customer-segmentation.png)

## Inventory intelligence

Stock exposure, reorder quantities and shortage/overstock signals.

![Inventory intelligence](screenshots/final/12-inventory-intelligence.png)

## Revenue intelligence

Net sales and breakdown by available product and store dimensions.

![Revenue intelligence](screenshots/final/13-revenue-intelligence.png)

## Seasonal intelligence

Weekday patterns and monthly or quarterly demand.

![Seasonal intelligence](screenshots/final/14-seasonal-intelligence.png)

## Business recommendations

Recommendations derive from computed replenishment inputs and support status changes.

![Business recommendations](screenshots/final/15-business-recommendations.png)

## What-if simulator

Baseline and modified inputs with their simulated changes.

![What-if simulator](screenshots/final/16-what-if-simulator.png)

## Report center

Demand, inventory and cleaned-data exports.

![Report center](screenshots/final/17-report-center.png)

## Settings

Workspace creation and motion preferences.

![Settings](screenshots/final/18-settings.png)

## Administration

Workspace members, roles and audit events.

![Administration](screenshots/final/19-administration.png)

## Mobile layout

Public sample workspace at 393 pixels, with wrapping navigation and readable charts.

![Mobile layout](screenshots/final/20-mobile-workspace.png)

## Forecasting and customer evidence

The calibrated 14-day synthetic forecasting experiment selected exponential smoothing with validation MAE of 2.1636 in the Docker review build and held-out MAE of 2.1667 units/day. Its nominal 80% interval covered 13 of 14 held-out days. The historic holdout is small, so this measured coverage should be read alongside the assumptions in the [model card](MODEL_CARD.md). On a separate 20,000-row UCI slice, 560 purchasing customers were profiled and two clusters achieved the highest silhouette score of 0.4619.

## Review checklist

- [ ] Confirm the landing page, color palette, type and navigation.
- [ ] Follow registration, login, dataset import and workspace administration.
- [ ] Compare model candidates and open the prediction intervals and contribution tables.
- [ ] Inspect business recommendations and the what-if scenario results.
- [ ] Download PDF, CSV and XLSX and verify expected content.
- [ ] Check the mobile layout, keyboard focus and system reduced-motion behavior.
- [ ] Review the [test report](TEST_REPORT.md), [delivery matrix](DELIVERY.md) and [deployment plan](FINAL_DEPLOYMENT_PLAN.md) before deciding whether to authorize public deployment.

## Known limitations

M5 benchmark results require files supplied through Kaggle; the repository does not contain those files. Only the XGBoost candidate has a native persisted binary and TreeSHAP output. Its checksum and model load were verified again after restarting the API container. Prediction intervals require sufficient calibration history and depend on the stability of forecast errors. Local accessibility and performance measurements are bounded, and public HTTPS, real SMTP, sustained load and disaster recovery remain staging checks.

## Published demonstration

The following images were captured from the live GitHub Pages deployment in fresh browser contexts. The earlier screenshots document the full local edition.

- [Live landing](screenshots/live/landing.png)
- [Live desktop workspace](screenshots/live/desktop-workspace.png)
- [Live Forecast Lab](screenshots/live/forecast-lab.png)
- [Live mobile workspace](screenshots/live/mobile-workspace.png)

[Open the published application](https://harshini-003.github.io/Veyora/).
