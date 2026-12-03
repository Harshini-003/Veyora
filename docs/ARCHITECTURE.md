# Architecture

```mermaid
flowchart LR
  Analyst --> Next[Next.js App Router]
  Next -->|Same-origin proxy| API[FastAPI]
  API --> SQL[(MySQL in Compose)]
  API --> Files[(Raw and normalized files)]
  API --> Redis[(Redis broker)]
  Redis --> Celery[Celery forecast worker]
  Celery --> Files
  Celery --> SQL
```

The host-local development path uses SQLite and a bounded in-process executor. The full Compose path uses MySQL 8.4, Redis and one Celery worker. The proposed hosted frontend is Vercel. The API and worker stay on a container host with private database access and shared persistent data storage.

## Database

```mermaid
erDiagram
  USER ||--o{ WORKSPACE_MEMBER : joins
  WORKSPACE ||--o{ WORKSPACE_MEMBER : grants
  USER ||--o{ REFRESH_SESSION : authenticates
  USER ||--o{ PASSWORD_RESET : requests
  WORKSPACE ||--o{ DATASET : owns
  WORKSPACE ||--o{ FORECASTING_RUN : owns
  WORKSPACE ||--o{ DECISION_RECORD : owns
  WORKSPACE ||--o{ AUDIT_EVENT : records
```

Dataset versions are derived from file bytes and cleaning configuration. Forecasts and planning decisions record the dataset ID in metadata. The demo dataset has a reserved ID and is generated deterministically. Normalized and raw dataset files live outside the database.

## Request and computation flows

```mermaid
sequenceDiagram
  participant Browser
  participant Web as Next.js
  participant API as FastAPI
  participant DB as SQL
  Browser->>Web: Credentials
  Web->>API: Same-origin authenticated proxy
  API->>DB: Verify hash and store a session digest
  API-->>Browser: HTTP-only cookie and CSRF value
  Browser->>API: Workspace operation through Web
  API->>DB: Validate membership and resource ownership
  API-->>Browser: Workspace-scoped result
```

```mermaid
flowchart LR
  File --> Preview --> Mapping --> Clean --> Quality
  File --> Raw[(Preserved original)]
  Clean --> Normalized[(Normalized CSV)]
  Normalized --> Daily[Aggregate daily gross units]
  Daily --> Validation[Two earlier validation windows]
  Validation --> Choice[Rank by validation MAE]
  Choice --> Test[Evaluate held-out tail]
  Test --> Refit[Refit selected model on full history]
  Refit --> Predictions
```

```mermaid
stateDiagram-v2
  [*] --> Queued: authorized submission
  Queued --> Running: worker claims
  Queued --> Failed: broker dispatch fails
  Running --> Completed: metrics and predictions saved
  Running --> Failed: model or worker error
```

See [deployment instructions](DEPLOYMENT.md) for service configuration and [the delivery matrix](DELIVERY.md) for verification and open requirements.
