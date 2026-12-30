"""Create refreshable Power BI Desktop dimensional CSVs using the actual backtest export."""
import csv
import json
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODELS = {"linear": "Linear Regression", "lstm": "LSTM", "naive": "Last-price baseline"}

def export_powerbi(results, out=ROOT / "powerbi" / "data"):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    fields = {
       "DimTicker": ["Ticker", "Company"],
       "DimModel": ["ModelID", "Model"],
       "DimDate": ["Date", "Year", "Month", "YearMonth"],
       "FactPrices": ["Date", "Ticker", "ActualPrice", "Split"],
       "FactBacktest": ["Date", "Ticker", "ModelID", "ActualPrice", "PredictedPrice", "PreviousPrice", "Error", "AbsError", "SquaredError", "AbsolutePctError", "DirectionCorrect"],
       "FactForecast": ["Date", "Ticker", "ModelID", "ForecastPrice", "LowerBand", "UpperBand", "LastObservedPrice", "Backend"],
    }
    table = {name: [] for name in fields}
    table["DimModel"] = [{"ModelID": m, "Model": label} for m, label in MODELS.items()]
    all_dates = []
    for ticker, entry in results["tickers"].items():
        table["DimTicker"].append({"Ticker": ticker, "Company": entry["name"]})
        all_dates.extend(entry["dates"] + [entry["forecastDate"]])
        index = {d: i for i, d in enumerate(entry["dates"])}
        for i, (d, price) in enumerate(zip(entry["dates"], entry["prices"])):
            table["FactPrices"].append(dict(Date=d, Ticker=ticker, ActualPrice=price, Split="Holdout" if i >= entry["testStart"] else "Development"))
        for model in MODELS:
            for d, actual, pred in zip(entry["testDates"], entry["actual"], entry["predictions"][model]):
                previous=entry["prices"][index[d]-1]
                err=actual-pred
                direction=lambda x:(x>0)-(x<0)
                table["FactBacktest"].append(dict(Date=d,Ticker=ticker,ModelID=model,
                    ActualPrice=actual,PredictedPrice=pred,PreviousPrice=previous,Error=err,
                    AbsError=abs(err),SquaredError=err**2,AbsolutePctError=abs(err/actual),
                    DirectionCorrect="" if model=="naive" else int(direction(actual-previous)==direction(pred-previous))))
            lo, hi=entry["intervals"][model]
            table["FactForecast"].append(dict(Date=entry["forecastDate"],Ticker=ticker,ModelID=model,
                ForecastPrice=entry["forecast"][model],LowerBand=lo,UpperBand=hi,
                LastObservedPrice=entry["prices"][-1],Backend=results["backend"]))
    # A complete daily calendar enables a valid marked Date table and month filtering.
    start=date.fromisoformat(min(all_dates)); end=date.fromisoformat(max(all_dates))
    while start<=end:
        table["DimDate"].append(dict(Date=start.isoformat(),Year=start.year,Month=start.month,YearMonth=start.strftime("%Y-%m")))
        start+=timedelta(days=1)
    for name, rows in table.items():
        with (out / (name+".csv")).open("w",newline="",encoding="utf-8") as f:
            writer=csv.DictWriter(f,fieldnames=fields[name]); writer.writeheader();writer.writerows(rows)
    return {name:len(rows) for name,rows in table.items()}

if __name__=="__main__":
    output=json.loads((ROOT/"data"/"results.json").read_text())
    print(export_powerbi(output))
