"""Build the 2001–2020 monthly historical dataset from Matplotlib's stock sample."""
from pathlib import Path
import pandas as pd
from matplotlib.cbook import get_sample_data

ROOT = Path(__file__).resolve().parents[1]
TICKERS = ("AAPL", "MSFT", "AMZN", "IBM")
def main():
    source = get_sample_data("Stocks.csv", asfileobj=False)
    raw = pd.read_csv(source, comment="#", parse_dates=["Date"])
    raw = raw.loc[raw.Date.between("2001-01-01", "2020-12-31"), ["Date", *TICKERS]]
    # Non-monthly empty event rows aren't price observations.
    raw = raw.dropna(subset=list(TICKERS), how="all")
    out = raw.melt(id_vars="Date", var_name="Ticker", value_name="Price").sort_values(["Ticker", "Date"])
    out.to_csv(ROOT / "data" / "stocks.csv", index=False, float_format="%.8f")
    print(f"Exported {len(out)} monthly observations across {len(TICKERS)} tickers.")

if __name__ == "__main__":
    main()
