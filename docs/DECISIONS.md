# Engineering decisions

- MySQL is the Compose and production database. A file-backed SQLite host profile is available for local functional checks and test isolation.
- The local forecast runner uses a bounded process-local executor. The Compose analytics profile dispatches forecasts through Redis and Celery.
- Dataset files use generated storage names and are paired with a relational ownership record. Raw and normalized files are retained until dataset deletion.
- Demand forecasting models use gross recorded units and explicit chronological validation windows. Forecasts expose point estimates.
- The missing Celestial Noir reference was replaced with an original code-rendered constellation based on the approved palette.
