import json
import unittest
from pathlib import Path
import pandas as pd
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
BI=ROOT/"powerbi"/"data"

class PowerBITests(unittest.TestCase):
    def test_star_schema_unique_and_referential(self):
        dims={name:pd.read_csv(BI/f"{name}.csv") for name in ["DimDate","DimTicker","DimModel"]}
        for name,key in [("DimDate","Date"),("DimTicker","Ticker"),("DimModel","ModelID")]:
            self.assertTrue(dims[name][key].is_unique)
        for name in ["FactPrices","FactBacktest","FactForecast"]:
            fact=pd.read_csv(BI/f"{name}.csv")
            keys=["Date","Ticker"]+(["ModelID"] if name!="FactPrices" else [])
            self.assertFalse(fact.duplicated(keys).any())
            for key in keys:
                dim={"Date":"DimDate","Ticker":"DimTicker","ModelID":"DimModel"}[key]
                self.assertTrue(set(fact[key]).issubset(set(dims[dim][key])))
        self.assertEqual(len(pd.read_csv(BI/"FactBacktest.csv")),576)
        self.assertEqual(len(pd.read_csv(BI/"FactForecast.csv")),12)

    def test_export_metrics_recompute(self):
        results=json.loads((ROOT/"data"/"results.json").read_text())
        bt=pd.read_csv(BI/"FactBacktest.csv")
        forecast=pd.read_csv(BI/"FactForecast.csv")
        for (ticker,model),df in bt.groupby(["Ticker","ModelID"]):
            exp=results["tickers"][ticker]["metrics"][model]
            self.assertAlmostEqual(df.AbsError.mean(),exp["mae"])
            self.assertAlmostEqual(np.sqrt(df.SquaredError.mean()),exp["rmse"])
            self.assertAlmostEqual(100*df.AbsolutePctError.mean(),exp["mape"])
            self.assertAlmostEqual(1-df.SquaredError.sum()/((df.ActualPrice-df.ActualPrice.mean())**2).sum(),exp["r2"])
            if model=="naive": self.assertTrue(df.DirectionCorrect.isna().all())
            else: self.assertAlmostEqual(100*df.DirectionCorrect.mean(),exp["direction"])
        for r in forecast.itertuples():
            entry=results["tickers"][r.Ticker]
            self.assertAlmostEqual(r.ForecastPrice,entry["forecast"][r.ModelID])
            np.testing.assert_allclose([r.LowerBand,r.UpperBand],entry["intervals"][r.ModelID])

if __name__=="__main__":
    unittest.main()
