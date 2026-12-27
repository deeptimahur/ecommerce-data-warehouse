# E-Commerce Data Warehouse & Analytics

An end-to-end business intelligence pipeline that converts historical online retail transactions into a relational star schema, validates financial and referential integrity, and produces executive KPI reports using Python and SQL.

**Python · Pandas · SQLite · SQL · Data Modelling · ETL · Matplotlib**

## Key results

| Metric | Result |
|---|---:|
| Source transaction lines | 541,909 |
| Eligible merchandise lines loaded | 536,041 |
| Lines excluded under cleaning rules | 5,868 |
| Net merchandise sales | £9,776,047.21 |
| Foreign-key violations | 0 |
| Source-to-warehouse reconciliation difference | £0.00 |

Net merchandise sales are recorded revenue less cancellations/returns, not profit. Metrics are from a historical dataset, not live company operations.

![Executive retail dashboard](outputs/executive_dashboard.png)

## Business objectives

- Monitor monthly net sales, orders, returns and customer activity.
- Identify high-performing markets and products using revenue contribution.
- Examine repeat purchasing and cohort retention.
- Establish reliable, reproducible KPI definitions and quality checks.

## Architecture

```mermaid
flowchart LR
    A[Retail CSV] --> B[Python validation and ETL]
    B --> C[SQLite star schema]
    C --> D[SQL analytical queries]
    D --> E[BI-ready CSVs]
    E --> F[Executive dashboard]
```

The fact table uses transaction-line grain. Date, product, customer and country dimensions provide analytical context. Signed quantities preserve recorded cancellations; an unknown-customer key preserves eligible revenue without inflating identified customer counts.

## ETL and analytical methodology

1. Validate invoice number, product code, transaction date, country, quantity direction and positive price.
2. Keep signed cancellation transactions under explicit rules; exclude irrelevant or inconsistent lines. Retain exact repeats because the source lacks a trustworthy immutable line identifier.
3. Load dimension tables, surrogate keys and the sales fact table; enforce primary and foreign keys and build query indexes.
4. Use CTEs, joins, aggregate functions, LAG, cumulative window sums and cohort calculations.
5. Reconcile net sales to the source and export five analytical reports and quality diagnostics.

## Repository structure

```text
data/retail.csv.gz       # Historical retail data (converted from Excel)
schema.sql              # Star schema, constraints, indexes and views
analytics.sql           # Monthly KPI query
run.py                  # ETL, reporting queries and dashboard generation
requirements.txt        # Dependencies
tests/test_project.py   # Reconciliation and integrity tests
outputs/                # KPI tables, quality report and executive dashboard
```

## Run locally

Requires Python 3.10+ (SQLite is included with Python).

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python run.py
python -m unittest discover -s tests
```

On macOS or Linux use `source .venv/bin/activate`. Running the pipeline creates `outputs/retail.sqlite`; the generated database is excluded from version control.

## BI-ready outputs

| Report | Analysis |
|---|---|
| [Monthly KPIs](outputs/monthly_kpis.csv) | Revenue, orders, returns and month-over-month change |
| [Country performance](outputs/country_performance.csv) | Sales and revenue share by market |
| [Product Pareto](outputs/product_pareto.csv) | Top SKUs and cumulative revenue share |
| [Repeat customers](outputs/customer_repeat.csv) | One-time versus repeat purchasers |
| [Cohort retention](outputs/cohort_retention.csv) | Customer activity by cohort and month |
| [Data quality](outputs/data_quality.csv) | Row processing, foreign keys and sales reconciliation |
| [Executive summary](outputs/business_summary.md) | Business interpretation and limitations |

The exported tables can also be imported into Power BI for an editable report. The repository contains a Python-generated dashboard image, not a PBIX file. Monthly unique-customer counts must not be summed to calculate distinct full-period customers.

## Data source and limitations

Chen, D. (2015). *Online Retail* [Dataset]. UCI Machine Learning Repository. [DOI: 10.24432/C5BW33](https://doi.org/10.24432/C5BW33), licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The [source Excel dataset](https://archive.ics.uci.edu/dataset/352/online+retail) was converted to gzip CSV and transformed in the ETL pipeline.

The final month is partial. Returns are defined from signed cancellations and cannot necessarily be matched to the originating sale. Acquisition cohorts use the first observed purchase in the dataset; unknown customer IDs are excluded from customer-level metrics.

**Portfolio provenance:** Original AI-assisted implementation, not a fork of an existing project. Dataset authorship is credited above.
