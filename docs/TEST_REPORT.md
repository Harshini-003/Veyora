# Verification report

| Check | Result |
|---|---|
| Pytest | **7 passed** in 17.95 s. Two warnings from the installed pytest/AnyIO and FastAPI test-client integrations |
| Next.js production build | Passed on Windows and in the Linux Docker builder. TypeScript passed and static pages prerendered |
| Playwright on Windows host-local stack | **3 passed**, one intentional skip for the desktop-only private journey on mobile |
| Playwright on Docker production build | **3 passed**, one intentional mobile skip. 1.3 minutes in Edge |
| MySQL | MySQL 8.4 came up healthy. Alembic confirmed migration `0004_decisions`. The smoke test exercised account and workspace creation, upload, analytics, export, and logout against MySQL |
| Redis and Celery | Full Compose startup and asynchronous forecast smoke passed. Seven models completed in **10.83 s**. Full smoke took **12.75 s** |
| Security | Tests covered anonymous and cross-workspace access, the Business Viewer role, CSRF, session rotation, recovery token reuse and CSV formula guarding. npm audit reported zero advisories |
| Real data | A bounded 20,000-row Online Retail II slice ran through the adapter and RFM pipeline |
| Production | Cloud smoke, SMTP, public HTTPS and restore rehearsal pending. Lighthouse and sustained load measurements pending |

The first browser run found a sign-out screen state defect, and container verification found artifact-path initialization and Celery import-path defects. The host-local rerun and the final Docker smoke passed after repairs. Browser screenshots are from the running application. The measured smoke timing is one local run, so it does not establish throughput or tail latency.

```powershell
.\scripts\test.ps1
docker compose -f compose.yaml -f compose.analytics.yaml up --build --wait
.\.venv\Scripts\python.exe scripts/smoke.py
```


## Local approval review

- Python unit, API integration and data-science suite: **10 passed**. Five upstream deprecation warnings came from test integrations and Statsmodels.
- The initial Edge desktop walkthrough captured all 20 screens and exercised registration, login, CSV import, EDA, forecasting, RFM, recommendations, simulation, PDF/XLSX/CSV downloads, motion preferences, administration and logout. Mobile layout was checked at 393 pixels without document-level horizontal overflow.
- The pre-cache baseline used local synthetic data, warmed connections and 20 sequential or 40 concurrent requests. At one client, landing page response median/p95 was 8.3/15.4 ms and public demo API median/p95 was 171.8/225.4 ms. At four clients, the public demo API median/p95 was 855.3/1498.4 ms. These are loopback request timings and exclude rendering, CDN and real-data throughput.
- The WRMSSE fixture verified the 12-level computation and leading-zero scale behavior. No competition dataset or score was available.

- Updated Docker smoke passed through the frontend proxy with MySQL migration 0005_ingestion. Celery ingestion plus a denied cross-workspace request took 14.66 s. The seven-model forecast completed in 10.64 s. The whole smoke took 89.69 s on this run and included PDF output and artifact verification.
- One post-start Docker memory sample showed web 83.84 MiB, API 117.9 MiB, worker 60.41 MiB, Redis 4.85 MiB and MySQL 467 MiB. This snapshot is not a peak-memory measurement.
- The public frontend returned HTTP 200 with Referrer-Policy, X-Content-Type-Options, X-Frame-Options, Permissions-Policy and CSP directives for frame ancestry, object sources and base URI. HTTP transport security needs staging HTTPS.
- The updated npm lockfile returned zero vulnerabilities from npm audit. The first axe run found no violations of the selected WCAG A/AA rules on three public screens at two viewport sizes. Human screen-reader testing and an all-pages accessibility conformance review remain open.

- Final updated frontend Playwright run: **10 passed, 2 intentional skips** in 2.5 minutes. The desktop evidence capture and long private journey are not duplicated by the mobile project. All six axe checks passed in this run. The final evidence directory contains 20 application screenshots.
- The warmed post-cache benchmark returned median/p95 of 9.8/23.1 ms for landing HTML, 27.8/42.4 ms for sequential demo API requests, and 36.0/53.6 ms for the four-client demo run. Measured throughput was 101.35 public demo responses/s in the four-client run. These figures cover a small deterministic sample and do not apply to private datasets or peak production load.

- ESLint passed after correcting the administration page's asynchronous effect, and the local production Next.js image rebuilt with the corrected component. The committed Dockerfile produced the feature build; the final administration-only layer reused its resolved runtime dependencies.
- The production Compose override passed configuration validation with placeholder values. Real TLS, managed storage and SMTP remain untested.

- One real Edge navigation measured the landing load event at 298 ms and the heading visible by 380 ms. The sample workspace load event was 149 ms and computed KPIs were visible by 1,262 ms. These were single loopback navigation measurements.

- Final image smoke passed in 29.60 s, including a 3.04 s bounded synthetic ingestion and ownership check and a deliberate API container restart. The same authenticated workspace reloaded the XGBoost artifact after restart and returned matching checksum, round count and feature count. The API returned ready afterward, and the local Compose stack was left running.


## Release verification from 83e5c7f

- Python: 10 passed, with five upstream deprecation warnings. Frontend ESLint and Next.js production build, including strict TypeScript, passed. npm audit returned zero advisories.
- Backup rehearsal: created synthetic source records and an advanced forecast using a separate Compose project, took a MySQL dump and paired archive, and restored both into independent volumes. Verified Alembic 0005_ingestion, account authentication, expected four units in the fixture dataset, CSV output, and an exact model checksum and round-count match. Stopped both fixture projects. The local review stack was kept intact.
- Source publication review: inspected both existing commits, covering 123 unique tracked blobs, against common credential signatures and reviewed tracked paths for restricted files and runtime artifacts. The check is heuristic. Captured screenshots were made with synthetic fixtures.

- Release Playwright rerun: 9 passed and 3 intentional skips in Edge. The screenshot-only run was disabled, and the full private journey was not duplicated on mobile. All six axe checks passed.
- The production Compose file set validated with placeholders and the existing local API returned ready after the rehearsal.

## Live public demonstration verification

The Pages workflow deployed application commit 56b0bcb. A fresh Edge session tested the actual HTTPS site on desktop and mobile. Both passed the public journey and the workspace axe scan. The tests traversed the analysis pages, switched forecast horizons, rendered held-out actual and predicted demand, inspected customer clusters, changed scenario inputs, and downloaded the synthetic demand CSV. The browser tests reported no uncaught application errors or failed site responses. The original full local edition was separately restarted with its existing volumes and returned ready.

[Deployment workflow](https://github.com/Harshini-003/Veyora/actions/runs/47288833459) · [Live site](https://harshini-003.github.io/Veyora/)
