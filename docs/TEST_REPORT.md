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
