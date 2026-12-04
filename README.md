# ✧ VEYORA

**Predictive Supply Chain Intelligence & Demand Forecasting**
Celestial Noir Edition · Predict the unseen. Master the future.

VEYORA turns sales observations into demand forecasts, stock exposure, customer segments, and reproducible decision reports. The sample workspace uses deterministic synthetic retail data.

![VEYORA landing page](docs/screenshots/landing.png)

[Live desktop workspace](docs/screenshots/live/desktop-workspace.png) · [Live Forecast Lab](docs/screenshots/live/forecast-lab.png) · [Live mobile workspace](docs/screenshots/live/mobile-workspace.png)

## Public demonstration

[Launch the VEYORA web app](https://harshini-003.github.io/Veyora/) · [Open the sample analytics workspace](https://harshini-003.github.io/Veyora/workspace/)

The static edition shares the Celestial Noir interface and uses a reproducible synthetic snapshot for executive analysis, forecasting, RFM and inventory decisions. The browser calculates what-if scenarios and exports sample demand CSV. In the saved 14-day synthetic forecast, the selected exponential-smoothing model had a held-out MAE of 2.17 units/day, and its nominal 80% band covered 13 of 14 held-out days. See the [public deployment profile](docs/RELEASE_HOSTING.md) and [forecast methodology](docs/MODEL_CARD.md).

## Run locally

From PowerShell, using Python 3.12 and Node 24:

```powershell
.\scripts\setup.ps1
.\scripts\dev.ps1 api
```

In a second terminal:

```powershell
.\scripts\dev.ps1 web
```

Open [VEYORA](http://localhost:3000), use [the public sample workspace](http://localhost:3000/workspace?demo=1), or register an account for forecasting, uploads and exports. [Swagger](http://localhost:8000/docs) describes the API. The host-local profile uses a SQLite file under `.local/data`. The MySQL profile uses Alembic and Docker Compose.

```powershell
Copy-Item .env.example .env
docker compose up --build --wait
```

Use `docker compose -f compose.yaml -f compose.analytics.yaml up --build --wait` for the Redis/Celery forecasting profile. Run `.\scripts\test.ps1` for API tests and the frontend build. Browser tests use `npx playwright test` from `apps/web` against a running stack.

## Documentation

- [Product and acceptance criteria](docs/PRD.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Data dictionary and sources](docs/DATA_DICTIONARY.md)
- [Forecasting methodology and evaluation](docs/MODEL_CARD.md)
- [API reference](docs/API_REFERENCE.md)
- [Deployment and recovery](docs/DEPLOYMENT.md)
- [Security](docs/SECURITY.md)
- [Verification evidence](docs/TEST_REPORT.md)
- [Portfolio guide](docs/PORTFOLIO.md)
- [Final product review](docs/FINAL_PRODUCT_REVIEW.md)
- [Public hosting decision](docs/RELEASE_HOSTING.md)
- [Final deployment plan](docs/FINAL_DEPLOYMENT_PLAN.md)
- [Delivery matrix](docs/DELIVERY.md)
- [Current implementation status](PROGRESS.md)

Dataset terms apply separately. The project has no separately supplied software license. Review the status tracker before public release.
