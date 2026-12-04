# Delivery matrix

| Brief area | Implementation | Verification or gap |
|---|---|---|
| Discovery and architecture | PRD, design system, implementation plan, decisions and tracker | Workspace and installed tools inspected. Original reference was absent |
| Foundation | Next.js App Router, strict TypeScript, FastAPI, SQLAlchemy, Alembic and PowerShell | Local API and frontend build exercised. Tailwind, shadcn/ui, ECharts, Plotly and the optional 3D layer are not integrated |
| Celestial Noir | Canvas constellation, digital rain, orbit ripples, page and chart animations, responsive workspace and reduced motion | Desktop and mobile public paths exercised. Formal accessibility and performance audits pending |
| Identity and access | Argon2id, HTTP-only sessions, CSRF, rotation, development recovery, workspaces, membership roles | API and browser workflows exercised. Production SMTP and secure-cookie deployment pending |
| Data Studio | CSV/XLSX preview and mapping, explicit cleaning, raw retention, content/transform versions, export and deletion | Fixtures exercised. Celery ingestion added with workspace-owned status and bounded retries. Preview remains synchronous, and exhaustive schema inference remains pending |
| EDA and seasons | Distribution bins, quartiles, descriptive metrics, numeric correlations, filters, weekday/month/quarter summaries | Core API and browser path exercised. Heatmaps, scatter, decomposition, richer chart filtering and hierarchy remain open |
| Forecasting | Seven models, two expanding validation origins, held-out test, error metrics, recorded predictions and residuals | Synthetic evaluation reproduced. Synthetic calibration, held-out coverage, XGBoost TreeSHAP and a fixture-verified M5 WRMSSE evaluator added. Real M5 scores and hyperparameter tuning remain pending |
| Customers | RFM, standardization, candidate K-means, silhouette and cluster profiles | Verified on a separate 20,000-row UCI Online Retail II slice. Richer segment charts and tailored recommendations pending |
| Inventory and revenue | Stock coverage, lead-time demand, safety stock, reorder quantity, ABC/XYZ, EOQ with required inputs, explicit currency and optional gross margin | Synthetic inputs and selected formulas verified. Historical inventory turnover, transfers and revenue growth analysis remain open |
| Planning | Recommendation status and reasons, saved scenario comparison and CSV export | Covered by API tests. Recommendation categories and notification workflows remain open |
| Reporting and MLOps | Demand/inventory/cleaned reports, CSV/XLSX/PDF, experiment history and registry metadata promotion/rollback | Core reports and promotion selection exercised. Multi-version rollback verification, non-XGBoost binary persistence, drift monitoring, complete report catalogue and MLflow remain open |
| Administration | Workspace users, roles, workspace creation and limited audit events | API workspace membership tests. Detailed job controls and organization administration remain open |
| Infrastructure | Dockerfiles, MySQL Compose, Redis/Celery override, Alembic, GitHub Actions, backup script | See TEST_REPORT.md for observed checks. CI remains pending. Isolated restore of a synthetic database, report and model artifact passed |
| Production | Separate synthetic profile published on GitHub Pages. Full server edition retains its Compose deployment plan | Desktop and mobile live checks passed. Full public backend hosting remains outside this release |

The public Pages profile exports the same interface with synthetic EDA, saved forecasts, RFM, inventory intelligence, a browser simulator and CSV. Full private workflows remain part of Docker Compose.
