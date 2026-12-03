# VEYORA product requirements

Demand planners need auditable signals from historical transactions before placing stock orders. Analysts onboard and validate a dataset, compare chronological forecast errors, and publish a report. Operations managers compare stock against lead-time demand and simulate action. Executives review outcomes and evidence. Administrators govern workspace access and retention.

| Priority | Acceptance criterion | Component | Verification |
|---|---|---|---|
| Essential | Register, sign in and restrict data to its owner workspace | API identity and dataset routes | Authentication and isolation tests |
| Essential | Preview and clean CSV or Excel with a reproducible quality report | Data Studio and ingestion | Invalid and duplicate rows |
| Essential | Calculate sales, demand and seasonality from filters | Analytics | Known input totals |
| Essential | Rank baselines and advanced models on validation with held-out results | Forecast Lab | Chronological tests |
| Essential | Calculate RFM and explain stock decisions | Customer and inventory services | Fixture calculations |
| Essential | Run scenarios and export reports | Scenario and report routes | API and browser journey |
| Essential | Operate on Windows and containers with accessible navigation | Web and infrastructure | Build, Compose and keyboard checks |
| Advanced | Hierarchical M5, monitoring, durable distributed jobs and BI exports | ML and infrastructure | Integration suite |
| Optional | Immersive 3D and complementary theme | Web | Reduced-motion and performance checks |

Track time from upload to decision, successful report completion, validation MAE versus seasonal naive, and job failure rate. Targets for first release are a successful demo journey, keyboard-accessible controls, and zero cross-workspace reads in integration tests. Data sparsity, absent stock inputs, unrelated source datasets and limited hosting resources constrain conclusions. Cloud launch requires account access and cost approval.
