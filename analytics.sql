-- Monthly KPI trend and MoM sales growth (CTE, LAG window).
WITH monthly AS (
 SELECT month_key, ROUND(SUM(CASE WHEN is_return=0 THEN net_sales ELSE 0 END),2) gross_sales_gbp,
 ROUND(-SUM(CASE WHEN is_return=1 THEN net_sales ELSE 0 END),2) returns_gbp,
 ROUND(SUM(net_sales),2) net_sales_gbp,
 COUNT(DISTINCT CASE WHEN is_return=0 THEN invoice_no END) orders,
 COUNT(DISTINCT CASE WHEN is_return=0 AND customer_id<>'UNKNOWN' THEN customer_id END) known_customers
 FROM vw_sales GROUP BY month_key
)
SELECT *, ROUND(100.0*(net_sales_gbp-LAG(net_sales_gbp) OVER(ORDER BY month_key))/NULLIF(LAG(net_sales_gbp) OVER(ORDER BY month_key),0),2) mom_net_sales_pct FROM monthly ORDER BY month_key;
