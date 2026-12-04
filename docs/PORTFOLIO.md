# Portfolio guide

**Resume description.** Built VEYORA, a Next.js and FastAPI retail analytics platform with workspace-scoped ingestion, chronological forecast evaluation, customer segmentation and inventory decision support.

- Connected validated CSV/XLSX ingest to a versioned analytics workspace and report exports.
- Evaluated demand forecast candidates on rolling validation origins and an independent held-out tail.
- Calculated stock exposure and reorder points from explicit inventory snapshots and service-level assumptions.
- Built a deterministic synthetic demo and exercised authentication and dataset isolation in integration tests.

**30-second introduction.** VEYORA helps retail analysts turn historical sales into inventory and demand decisions. It imports and validates observations, compares forecasts against baselines, and shows the evidence behind reorder suggestions. The demo uses synthetic data so the methodology can be reproduced.

**Demo flow.** Open the public sample workspace, filter to Atlas, and inspect stock exposure. Register for a private workspace, preview and import a small CSV, review its quality report, switch to Celestial Retail, compare seven- or fourteen-day forecasts, run RFM and change stock in the simulator. Finish by downloading the demand report.

**Interview question.** Why can a model rank first on validation and lose on the test tail? The test tail is new data. Model selection remains fixed after validation so the test measures generalization without selection leakage. Review the model card for the measured sample result.

For the public demonstration, open the sample workspace, filter to Atlas, compare the saved seven- and fourteen-day forecast runs, inspect the holdout and uncertainty, then change stock in the browser-calculated simulator and download the synthetic CSV.
