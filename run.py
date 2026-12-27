"""Local, reproducible SQLite star schema and business intelligence exports."""
from pathlib import Path
import sqlite3
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parent
OUT=ROOT/"outputs"
QUERIES={
"monthly_kpis":(ROOT/"analytics.sql").read_text(),
"country_performance":"""WITH country AS (SELECT country, SUM(net_sales) net_sales_gbp, COUNT(DISTINCT CASE WHEN is_return=0 THEN invoice_no END) orders FROM vw_sales GROUP BY country) SELECT country, ROUND(net_sales_gbp,2) net_sales_gbp, orders, ROUND(100*net_sales_gbp/NULLIF(SUM(net_sales_gbp) OVER(),0),2) revenue_share_pct FROM country ORDER BY net_sales_gbp DESC;""",
"product_pareto":"""WITH p AS (SELECT stock_code,description,SUM(net_sales) sales FROM vw_sales GROUP BY stock_code,description HAVING SUM(net_sales)>0) SELECT stock_code,description,ROUND(sales,2) net_sales_gbp, ROUND(100*SUM(sales) OVER(ORDER BY sales DESC, stock_code ROWS UNBOUNDED PRECEDING)/SUM(sales) OVER(),2) running_share_pct FROM p ORDER BY sales DESC,stock_code;""",
"customer_repeat":"""WITH c AS (SELECT customer_id, COUNT(DISTINCT invoice_no) orders, SUM(net_sales) sales FROM vw_sales WHERE customer_id<>'UNKNOWN' AND is_return=0 GROUP BY customer_id) SELECT CASE WHEN orders=1 THEN 'One-time' ELSE 'Repeat' END customer_type,COUNT(*) customers,ROUND(SUM(sales),2) gross_sales_gbp FROM c GROUP BY customer_type;""",
"cohort_retention":"""WITH orders AS (SELECT DISTINCT customer_id,month_key FROM vw_sales WHERE is_return=0 AND customer_id<>'UNKNOWN'), cohorts AS (SELECT customer_id,MIN(month_key) cohort_month FROM orders GROUP BY customer_id), sizes AS (SELECT cohort_month,COUNT(*) cohort_size FROM cohorts GROUP BY cohort_month) SELECT cohort_month,orders.month_key active_month,COUNT(*) active_customers,cohort_size,ROUND(100.0*COUNT(*)/cohort_size,2) retention_pct FROM orders JOIN cohorts USING(customer_id) JOIN sizes USING(cohort_month) GROUP BY cohort_month,active_month ORDER BY cohort_month,active_month;"""
}

def run():
    OUT.mkdir(exist_ok=True)
    raw=pd.read_csv(ROOT/"data/retail.csv.gz",dtype={"InvoiceNo":str,"StockCode":str,"CustomerID":str},low_memory=False)
    d=raw.copy(); d.InvoiceDate=pd.to_datetime(d.InvoiceDate,errors="coerce")
    # Only positive-price merchandise, signed quantity consistent with cancellation flag.
    cancel=d.InvoiceNo.str.upper().str.startswith("C",na=False)
    valid=(d.InvoiceNo.notna() & d.StockCode.str.fullmatch(r"\d{5}[A-Za-z]?",na=False) & d.InvoiceDate.notna() & (d.UnitPrice>0) & ((cancel & (d.Quantity<0)) | (~cancel & (d.Quantity>0))) & d.Country.notna())
    d=d[valid].copy()
    # Retain original rows including exact repeats because no immutable source line ID exists.
    d["customer_id"]=d.CustomerID.fillna("UNKNOWN")
    d["date_key"]=d.InvoiceDate.dt.strftime("%Y-%m-%d")
    d["is_return"]=d.Quantity.lt(0).astype(int)
    db=OUT/"retail.sqlite"
    if db.exists(): db.unlink()
    c=sqlite3.connect(db); c.executescript((ROOT/"schema.sql").read_text())
    dates=d[["date_key"]].drop_duplicates().sort_values("date_key"); dt=pd.to_datetime(dates.date_key)
    dates=dates.assign(month_key=dt.dt.strftime("%Y-%m"),year=dt.dt.year,weekday=dt.dt.day_name())
    dates.to_sql("dim_date",c,index=False,if_exists="append")
    products=d[["StockCode","Description"]].sort_values(["StockCode","Description"]).drop_duplicates("StockCode").rename(columns={"StockCode":"stock_code","Description":"description"}).reset_index(drop=True)
    products["product_key"]=products.index+1
    customers=pd.DataFrame({"customer_id":sorted(d.customer_id.unique())}); customers["customer_key"]=customers.index+1
    countries=pd.DataFrame({"country":sorted(d.Country.unique())}); countries["country_key"]=countries.index+1
    for table,dim in [("dim_product",products),("dim_customer",customers),("dim_country",countries)]: dim.to_sql(table,c,index=False,if_exists="append")
    facts=pd.DataFrame({"line_key":np.arange(1,len(d)+1),"invoice_no":d.InvoiceNo.values,"date_key":d.date_key.values,"product_key":d.StockCode.map(products.set_index("stock_code").product_key).values,"customer_key":d.customer_id.map(customers.set_index("customer_id").customer_key).values,"country_key":d.Country.map(countries.set_index("country").country_key).values,"quantity":d.Quantity.astype(int).values,"unit_price":d.UnitPrice.values,"is_return":d.is_return.values})
    facts.to_sql("fact_sales",c,index=False,if_exists="append",chunksize=20000)
    errors=c.execute("PRAGMA foreign_key_check").fetchall()
    db_sales=c.execute("SELECT SUM(quantity*unit_price) FROM fact_sales").fetchone()[0]
    raw_sales=(d.Quantity*d.UnitPrice).sum()
    assert not errors and len(facts)==len(d) and abs(db_sales-raw_sales)<.01
    qa=pd.DataFrame({"metric":["source_rows","eligible_rows","excluded_rows","exact_duplicate_source_rows_retained_if_eligible","unknown_customer_eligible_rows","foreign_key_violations","reconciliation_delta_gbp"],"value":[len(raw),len(d),len(raw)-len(d),int(d.duplicated(subset=list(raw.columns)).sum()),int(d.CustomerID.isna().sum()),len(errors),float(db_sales-raw_sales)]})
    qa.to_csv(OUT/"data_quality.csv",index=False)
    results={}
    for name,sql in QUERIES.items():
        result=pd.read_sql_query(sql,c); result.to_csv(OUT/f"{name}.csv",index=False); results[name]=result
    c.close()
    m=results["monthly_kpis"]; p=results["product_pareto"].head(10); cr=results["country_performance"].head(8)
    fig,axes=plt.subplots(2,2,figsize=(12,8),layout="constrained")
    axes[0,0].plot(m.month_key,m.net_sales_gbp,color="#1d4ed8",marker="o"); axes[0,0].tick_params(axis="x",rotation=45); axes[0,0].set_title("Monthly net merchandise sales (£)")
    cr.sort_values("net_sales_gbp").plot.barh(x="country",y="net_sales_gbp",ax=axes[0,1],legend=False,color="#0f766e"); axes[0,1].set_title("Top countries by net sales (£)")
    p.sort_values("net_sales_gbp").plot.barh(x="stock_code",y="net_sales_gbp",ax=axes[1,0],legend=False,color="#1d4ed8"); axes[1,0].set_title("Top merchandise SKUs (£)")
    rep=results["customer_repeat"]; axes[1,1].bar(rep.customer_type,rep.customers,color=["#94a3b8","#0f766e"]); axes[1,1].set_title("Identified customers by purchase frequency")
    fig.savefig(OUT/"executive_dashboard.png",dpi=150); plt.close(fig)
    (OUT/"business_summary.md").write_text(f"""# Executive summary
- Loaded {len(facts):,} eligible merchandise lines from {len(raw):,} source transactions; rejected {len(raw)-len(d):,} rows by explicit rules.
- Net merchandise sales: £{db_sales:,.2f}, after recorded cancellations/returns; not profit.
- Top country: {cr.iloc[0].country}. Top product: SKU {p.iloc[0].stock_code}.
- Source-to-warehouse net sales reconciled to the penny and foreign keys validated.
- Use cohort output to inspect repeat purchasing and the Pareto export to prioritize products. Last month is partial; unidentified customers are excluded from retention metrics. Exact repeats retained because no true source line ID is supplied.
""",encoding="utf-8")
    print(f"Loaded {len(facts):,} rows; reconciled £{db_sales:,.2f}")
if __name__=="__main__": run()
