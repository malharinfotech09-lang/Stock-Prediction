import json, unittest
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.metrics import r2_score, mean_absolute_error
ROOT=Path(__file__).resolve().parents[1]

class ExportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=pd.read_csv(ROOT/"data"/"stocks.csv")
        cls.out=json.loads((ROOT/"data"/"results.json").read_text())
    def test_dataset(self):
        self.assertEqual(len(self.data),960)
        self.assertEqual(self.data.Date.min(),"2001-01-01")
        self.assertEqual(self.data.Date.max(),"2020-12-01")
        self.assertTrue(self.data.Price.gt(0).all())
        self.assertTrue((self.data.groupby("Ticker").size()==240).all())
    def test_export(self):
        for key,e in self.out["tickers"].items():
            self.assertEqual(len(e["dates"]),240)
            self.assertEqual(e["testStart"],192)
            self.assertEqual(e["testCount"],48)
            self.assertEqual(e["testDates"],e["dates"][192:])
            self.assertEqual(e["forecastDate"],"2021-01-01")
            np.testing.assert_allclose(e["actual"],e["prices"][192:])
            np.testing.assert_allclose(e["predictions"]["naive"],e["prices"][191:-1])
            raw=self.data.query("Ticker == @key").sort_values("Date")
            np.testing.assert_allclose(e["prices"],raw.Price)
            for name,pred in e["predictions"].items():
                self.assertTrue(np.isfinite(pred).all())
                self.assertAlmostEqual(e["metrics"][name]["r2"],r2_score(e["actual"],pred))
                self.assertAlmostEqual(e["metrics"][name]["mae"],mean_absolute_error(e["actual"],pred))
    def test_browser_export_matches(self):
        js=(ROOT/"assets"/"results.js").read_text().strip()
        self.assertEqual(json.loads(js.removeprefix("window.STOCK_RESULTS = ").removesuffix(";")),self.out)

if __name__=="__main__":
    unittest.main()
