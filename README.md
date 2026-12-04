# ✧ VEYORA

**Predictive Supply Chain Intelligence & Demand Forecasting**
Celestial Noir Edition · Predict the unseen. Master the future.

VEYORA turns sales observations into demand forecasts, stock exposure, customer segments, and reproducible decision reports. The sample workspace uses deterministic synthetic retail data.

## Public demonstration

[Launch VEYORA — Live Application](https://harshini-003.github.io/Veyora/) · [Open the sample analytics workspace](https://harshini-003.github.io/Veyora/workspace/) · [Open Forecast Lab](https://harshini-003.github.io/Veyora/workspace/?section=forecast-lab)

**Screenshots** · [Landing page](docs/screenshots/live/landing.png) · [Desktop workspace](docs/screenshots/live/desktop-workspace.png) · [Forecast Lab](docs/screenshots/live/forecast-lab.png) · [Mobile workspace](docs/screenshots/live/mobile-workspace.png)

The static edition shares the Celestial Noir interface and uses a reproducible synthetic snapshot for executive analysis, forecasting, RFM and inventory decisions. The browser calculates what-if scenarios and exports sample demand CSV. In the saved 14-day synthetic forecast, the selected exponential-smoothing model had a held-out MAE of 2.17 units/day, and its nominal 80% band covered 13 of 14 held-out days. See the [public deployment profile](docs/RELEASE_HOSTING.md) and [forecast methodology](docs/MODEL_CARD.md).

GitHub Actions builds the synthetic dataset and exports the Next.js site to GitHub Pages. The full local edition runs Next.js, FastAPI, MySQL, Redis and Celery. [Architecture overview](docs/ARCHITECTURE.md) · [Dataset provenance](docs/DATA_DICTIONARY.md)

## Run locally

### Reopen the full Docker edition

From the repository root in Windows PowerShell, run:

```powershell
.\scripts\start-docker.ps1
```

The script starts the existing `veyora-smoke` project's five containers if needed, waits for readiness, checks the connection between Next.js and FastAPI, and opens the landing page. Use `-OpenDemo` to open the sample workspace as well, or `-NoBrowser` for terminal-only startup. It retains the containers' saved settings and volume mappings.

[Landing page](http://127.0.0.1:3015/) · [Sample workspace](http://127.0.0.1:3015/workspace?demo=1) · [Private workspace](http://127.0.0.1:3015/workspace) · [Swagger](http://127.0.0.1:8015/docs)

For a first-time Docker install, copy the environment template only if needed, supply your local MySQL credentials in `.env`, and create the complete Compose project:

```powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
# Set MYSQL_PASSWORD and MYSQL_ROOT_PASSWORD in .env before running Compose.
$env:VEYORA_WEB_PORT = '3015'
$env:VEYORA_API_PORT = '8015'
docker compose -p veyora-smoke -f compose.yaml -f compose.analytics.yaml up --build --wait
.\scripts\start-docker.ps1
```

### Develop without Docker

From PowerShell, using Python 3.12 and Node 24:

```powershell
.\scripts\setup.ps1
.\scripts\dev.ps1 api
```

In a second terminal:

```powershell
.\scripts\dev.ps1 web
```

The separate host development processes use [port 3000](http://localhost:3000/) for Next.js and [port 8000](http://localhost:8000/docs) for FastAPI. This profile uses a SQLite file under `.local/data`.

Run `.\scripts\test.ps1` for API tests and the frontend build. Browser tests use `npx playwright test` from `apps/web` against a running stack. To target Docker, set `VEYORA_TEST_URL=http://127.0.0.1:3015` in the test process.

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
