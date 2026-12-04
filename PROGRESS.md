# VEYORA progress

## Original local verification

- Implemented the Celestial Noir landing page and responsive workspace, plus sample and authenticated workflows.
- Connected account registration, login/logout, local password recovery, workspace roles and membership audit, file preview/import, dataset quality, EDA, forecasting, RFM, inventory, revenue, seasonal patterns, recommendations, saved simulations, model registry metadata, and downloadable reports.
- Added Next.js and FastAPI Dockerfiles, the MySQL and Redis/Celery Compose profiles, four Alembic migrations, PowerShell scripts, GitHub Actions verification and a deployment guide.
- Verified the production Next.js build and strict TypeScript. npm audit reported zero advisories for the installed frontend lockfile.
- Pytest returned **7 passed** in 17.95 seconds, with two third-party deprecation warnings. Playwright passed the private desktop and public desktop/mobile journeys on both the host-local profile and the Docker production build, with one intentional mobile skip per run.
- The full Docker stack passed the scripted API smoke through the frontend proxy. MySQL reached Alembic **0004_decisions**. Celery trained and compared seven models in **10.83 seconds**. Total smoke time was **12.75 seconds**.
- Synthetic forecast selection and held-out results are recorded in [MODEL_CARD.md](docs/MODEL_CARD.md). A separate 20,000-row UCI Online Retail II slice produced 560 purchasing customers and a winning two-cluster silhouette of 0.4619.
- Initialized an isolated project Git repository after discovering that the original Git root was the parent profile directory. The runtime directories and downloaded dataset are ignored.

## Open requirements at the original checkpoint

Current forecasting is point-only. M5 benchmark ingestion still needs the Kaggle competition files. Remaining implementation includes calibrated intervals, SHAP and tuning, artifact persistence for model binaries, distributed upload processing, richer EDA and drill-down, additional report types, notification workflows, full accessibility and load audits, and a complete production operations rehearsal. The [delivery matrix](docs/DELIVERY.md) tracks each family of requirements.

## External blockers

Vercel project discovery returned HTTP 403 for its default scope. Production hosting requires reauthorization of the intended Vercel scope, an authorized backend/database/worker provider and budget, a GitHub destination if Git deployment is wanted, and a production SMTP provider. No cloud resources were provisioned.

## Next executable tasks at the original checkpoint

Acquire M5 competition files with account authorization and run the bounded adapter and chronological evaluation. Continue the open implementation items in the delivery matrix. Once the target infrastructure is authorized and ready, follow [DEPLOYMENT.md](docs/DEPLOYMENT.md) and run the live smoke tests.


## Pre-deployment review work

- Added pre-test interval calibration, held-out coverage, XGBoost TreeSHAP and integrity-checked native XGBoost artifacts.
- Implemented a 12-level WRMSSE evaluator. M5 competition acquisition remains external. See docs/M5_EVALUATION.md.
- Added workspace-scoped Celery ingestion, status polling and bounded retries while preserving synchronous API compatibility.
- Captured 20 local product screens with a Playwright review journey. See docs/FINAL_PRODUCT_REVIEW.md.
- Prepared the approval-gated deployment architecture and production Compose override. No public deployment is authorized during the review.

- The review build passed 10 Python tests and 10 browser checks, including six axe screen/viewport combinations. Docker smoke passed after migration to 0005_ingestion.
- The public review is still gated on the user's decision. The Kaggle source, hosted TLS and SMTP, full accessibility conformance, and restore rehearsal remain pending.


## Release verification

- Release preparation approved from 83e5c7f. The complete Docker Compose profile has been selected for a user-provided host.
- An isolated synthetic MySQL and artifact backup was restored into separate volumes. Alembic confirmed 0005_ingestion. Login, dataset analytics, CSV export, and SHA-256-verified XGBoost reload passed. Both rehearsal projects were stopped.
- The public GitHub destination Harshini-003/Veyora was verified as empty and configured as origin. The history was checked for common credential formats and restricted dataset, dump and runtime paths.
- Public application setup awaits host connection details and an HTTPS hostname. Real M5 results still await Kaggle files. See docs/RELEASE_HOSTING.md.

## Public demonstration release

- Backed up the unpublished Git history to an ignored local bundle and rewrote author and committer email metadata to the authenticated account's GitHub noreply address. Existing commit trees and messages were preserved.
- Selected the approved GitHub Pages static profile for the public synthetic demonstration. The full Docker setup remains independent.
- Release backend suite passed 11 tests, including the production recovery response when SMTP is unavailable.

- Published the sanitized history to Harshini-003/Veyora using a normal push from the audited branch. The original history backup remains local.
- Deployed and verified the separate GitHub Pages export at https://harshini-003.github.io/Veyora/. Live desktop and mobile Playwright checks passed, including the axe scan, forecast comparison, simulator and CSV download.
- Restarted the original local MySQL, Redis, FastAPI, Celery and Next.js containers using their existing volumes. The local frontend returned HTTP 200 and API readiness returned ready. Real M5 benchmark scores remain pending the authorized competition files.

## Windows localhost recovery

- Confirmed the connection refusal on `localhost:3000`. The existing full Compose project `veyora-smoke` maps Next.js to `127.0.0.1:3015` and FastAPI to `127.0.0.1:8015`. Landing, sample workspace, private route, Swagger, API readiness and the frontend's API proxy all returned HTTP 200.
- Added `scripts/start-docker.ps1` and documented it in README.md. It locates the existing Compose-managed containers, starts only those that are stopped, waits for readiness, checks the proxy and opens the correct URL. No environment file, container, image or persistent volume was replaced.
- Verified all five services. Redis returned PONG, Celery reported one responding node, and MySQL-backed Alembic status was `0005_ingestion` at head. A read-only check found 8 dataset records, 11 forecast records and 4 saved UBJ files before browser verification. An existing demo model passed checksum and reload checks.
- The full Playwright review passed in Edge with no unexpected browser errors or failed same-origin responses. Twenty-one captures, including Swagger, were saved under the ignored `.local/recovery-screenshots/` directory.
- GitHub Pages was already published in the prior release. The Windows recovery changes remain local for review.

## Public link audit

- The existing public deployment returned HTTP 200 for the landing, workspace and synthetic snapshot, and the previous desktop and mobile browser checks passed again. The reported public connection failure could not be reproduced. The README's Forecast Lab and workspace screenshot labels had been presented as live links, and the GitHub repository Website field was empty. The confirmed local connection error used port 3000 instead of the Docker frontend port 3015.
- Added public section URLs that retain the selected section on refresh and support browser history. The full local workspace retains its existing navigation and API.
- The Pages workflow now regenerates the synthetic snapshot and gates deployment on lint, the static production build, and desktop and mobile browser tests against the exported files.
