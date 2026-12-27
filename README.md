# E-Commerce Data Warehouse & Business Intelligence

Build a relational analytics warehouse and five business reports from real online retail transactions. This portfolio implementation was prepared with AI assistance; rerun and understand the design choices before listing it on a resume.

![Executive retail dashboard](outputs/executive_dashboard.png)

## Business questions
- How do monthly net sales, orders, returns and known customers change?
- Which markets and products drive revenue?
- How do repeat customers and cohort retention behave?

## Architecture

```mermaid
flowchart LR
    A[UCI transactional rows] --> B[Python validation and transformation]
    B --> C[SQLite star schema]
    C --> D[Window functions and KPI queries]
    D --> E[CSV exports and dashboard]
```

The fact table is transaction-line grain and references date, product, customer and country dimensions. Signed units preserve recorded returns. Surrogate keys support the joins; unknown customers have a distinct placeholder, never counted as known customers.

## Run locally
Use Python 3.10+; SQLite is included in Python.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python run.py
python -m unittest discover -s tests
```
On macOS/Linux use `source .venv/bin/activate`.

## Implementation
- Source CSV (gzip) is a format conversion of the original Excel file. Validate invoice, merchandise code, date, country, quantity direction and positive price.
- Negative lines require cancellation invoices. Exclude adjustments, zero-priced lines and inconsistent invoice directions. Keep repeated rows because there is no trustworthy source line identifier.
- Build dimensions, fact table, indexes, primary/foreign keys and sales view with `schema.sql`.
- SQL analytics use CTEs, joins, group-by, LAG, cumulative window sums and cohort analysis. `analytics.sql` includes the monthly KPI query; additional queries are in `run.py`.
- Reconcile signed sales against eligible source rows and check referential integrity.
- Export five BI tables and the data quality report; build the executive dashboard.

## Power BI extension
Import `outputs/monthly_kpis.csv`, `country_performance.csv`, `product_pareto.csv`, `customer_repeat.csv`, and `cohort_retention.csv` as separate tables. Create a net sales card, monthly trend, product Pareto, market chart and cohort heatmap. Use customer/order metrics with care: do not sum monthly unique counts to compute full-period unique customers. This repository includes a **Python dashboard image, not a Power BI PBIX**; build your own editable dashboard as an additional contribution.

## Results
See the verified figures in `outputs/business_summary.md` and `outputs/data_quality.csv`. The generated SQLite file (`outputs/retail.sqlite`) is intentionally excluded from the distribution and recreated by running the pipeline.

## Dataset
Chen, D. (2015). *Online Retail* [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5BW33 — [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Dataset page: https://archive.ics.uci.edu/dataset/352/online+retail. Included gzip CSV was converted from the original Excel without changing transaction content; the warehouse filters and transforms that source.

Net merchandise sales are not profit. The final month is partial. Returns are defined by signed recorded cancellations; this does not establish a matched return rate by original purchase. Cohorts use first observed purchase in the dataset, not actual lifetime acquisition date. Missing customer IDs are excluded from customer-level metrics.
