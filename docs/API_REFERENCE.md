# API reference

Swagger is available at `http://localhost:8000/docs` and the schema at `/openapi.json`. Frontend requests use the same-origin `/api/v1` rewrite. Authenticate with the HTTP-only session cookie and send `X-CSRF-Token` on authenticated writes.

| Method and path after /api/v1 | Purpose |
|---|---|
| GET /demo | Read synthetic analytics without a session |
| POST /auth/register, /auth/login | Start an authenticated session |
| GET /auth/me | Read identity, preference and CSRF value |
| POST /auth/refresh, /auth/logout | Rotate or revoke a session |
| POST /auth/recovery, /auth/reset | Request and consume password recovery |
| PUT /users/preferences | Persist motion settings |
| GET, POST /workspaces | List memberships and create workspaces |
| GET /admin, PUT /admin/members | Inspect membership changes or assign a role |
| GET /datasets | List owned datasets |
| POST /datasets/preview, /datasets | Preview or import a raw CSV/XLSX request body |
| DELETE /datasets/{id} | Delete owned dataset and forecast records |
| GET /analytics/{id} | Filter observed and derived analytics |
| POST /forecasting | Submit a bounded forecast job |
| GET /forecasting, /jobs/{id} | Read experiment history or job result |
| GET /customers/{id} | Compute and profile RFM clusters |
| GET, PUT /recommendations/{id} | Review recommendations and update status |
| GET /models, POST /models/promote, POST /models/{id}/rollback | List and manage model metadata |
| GET, POST /simulations | List saved scenarios or compare and save scenario inputs |
| GET /simulations/{id}/export | Download saved scenario comparisons |
| GET /reports/{id} | Download CSV, XLSX or PDF report |

The upload query accepts extension, name, mapping as JSON, deduplicate, and date_format. Use `demo` as a dataset ID for synthetic analysis. The health probes are `/health/live` and `/health/ready`.
