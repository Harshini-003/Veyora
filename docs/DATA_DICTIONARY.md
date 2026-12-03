# Data dictionary and provenance

| Field | Required for | Meaning |
|---|---|---|
| date | Ingestion | ISO date or configured parse format, normalized to a UTC date |
| product | Ingestion | Product or SKU identifier |
| quantity | Ingestion | Signed observed units. Negative values indicate returns |
| price, currency | Revenue and RFM | Non-negative per-unit selling price and explicit currency |
| customer, transaction | RFM | Stable customer and transaction identifiers |
| store, category, region | Reporting | Optional dimensions |
| stock, lead_time | Inventory | Stock snapshot and constant lead time in days |
| unit_cost | Gross profit | Explicit per-unit cost |
| ordering_cost, annual_holding_cost | EOQ | Per-order cost and yearly holding cost per unit |

Celestial Retail synthetic-v1 is a 300-day deterministic dataset generated with seed 42. Sales, customers, stock and ordering scenarios are illustrative. Source files uploaded into a private workspace are preserved separately from normalized rows. Versions hash file bytes and cleaning configuration.

Acquire [M5 Accuracy](https://www.kaggle.com/competitions/m5-forecasting-accuracy/data) through Kaggle after accepting its terms. Extract the sales and calendar CSVs together. Run `python apps/api/sources.py m5 <extracted-directory> .local/m5.csv` and import the result. The adapter converts wide daily product/store demand to long observations. It omits price and customer dimensions intentionally.

Download [Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii) from UCI. Run `python apps/api/sources.py retail "<workbook-path>" .local/retail.csv` and import it as its own dataset. Credit Daqing Chen, Online Retail II, UCI Machine Learning Repository, DOI 10.24432/C5CG6D, under the dataset's listed license. The bounded adapter tags GBP and treats cancellation invoices as returns.

Report Center exports UTF-8 CSV suitable for Power BI's Text/CSV connector. Set date and number types explicitly and keep currency as a grouping field.


## Verified Online Retail II slice

The first 20,000 source rows were normalized with duplicate retention enabled. There were 211 exact duplicates and 4,849 rows with missing customer IDs. RFM excluded unidentified purchases and returned two clusters with 96 and 464 customers. Two clusters achieved the highest silhouette score of 0.4619 across candidates two through five. The reference date was 2009-12-10. The slice is for reproducibility and does not characterize the full source dataset.
