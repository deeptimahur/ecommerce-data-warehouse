import unittest,sqlite3
from pathlib import Path
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
class ProjectTests(unittest.TestCase):
    def test_quality(self):
        d=pd.read_csv(ROOT/"outputs/data_quality.csv").set_index("metric").value
        self.assertEqual(d.source_rows,d.eligible_rows+d.excluded_rows)
        self.assertEqual(d.foreign_key_violations,0)
        self.assertLess(abs(d.reconciliation_delta_gbp),.01)
    def test_monthly_revenue(self):
        d=pd.read_csv(ROOT/"outputs/monthly_kpis.csv")
        self.assertTrue(((d.gross_sales_gbp-d.returns_gbp-d.net_sales_gbp).abs()<.02).all())
    def test_warehouse(self):
        db=ROOT/"outputs/retail.sqlite"
        if not db.exists(): self.skipTest("Run run.py to recreate the SQLite database")
        with sqlite3.connect(db) as c:
            self.assertEqual(c.execute("PRAGMA foreign_key_check").fetchall(),[])
            self.assertGreater(c.execute("SELECT count(*) FROM fact_sales").fetchone()[0],500000)
if __name__=="__main__": unittest.main()
