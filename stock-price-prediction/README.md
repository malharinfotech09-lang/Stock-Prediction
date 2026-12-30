# StockScope — Stock Price Prediction

A reproducible historical forecasting project with a static analytics dashboard, Linear Regression and LSTM models, and a retrieval-grounded research copilot. Built for a GitHub portfolio: the precomputed demo runs in a browser without a Python server, API key, or paid service.

> **Scope:** This is an independent reconstruction of the described stock-price prediction project, not an authenticated copy of Saark Exploration Pvt. Ltd.'s internal work. The original résumé's 99% R² claim is not independently verified. The dashboard displays the actual results of the included historical backtest, not that claim.

## Open the dashboard

Open `index.html` in a browser or serve the folder locally:

```bash
python -m http.server 8000
```

Visit http://localhost:8000. Select an equity, forecasting model and chart period; hover over the chart, compare metrics, export the test predictions, or ask the research copilot.

## Dataset

- `data/stocks.csv` — 960 observations, covering AAPL, AMZN, IBM and MSFT, January 2001 through December 2020 (monthly, 240 per ticker).
- Columns: `Date`, `Ticker`, `Price`. Prices are the historical values distributed in the source sample and may reflect corporate-action adjustments; no intraday, volume, or live values are included.
- Source: `Stocks.csv` sample distributed with **Matplotlib 3.10.8**, whose header credits Yahoo Finance. See [Matplotlib's sample-data utility](https://matplotlib.org/stable/api/cbook_api.html#matplotlib.cbook.get_sample_data). This is a third-party sample, not original company data. Review upstream data terms/redistribution permissions before public hosting or use your authorized dataset.
- Re-extract the dataset using `python src/prepare_data.py` after installing dependencies. This script removes entirely empty auxiliary-date rows and converts the price columns to a long-format CSV.

Custom data: supply a CSV of your own with the same columns, one consecutive monthly observation per ticker. Use `python src/train.py --input path/to/your.csv`. Replace the bundled CSV and update the dashboard's dataset description if publishing a different period.

## Run the Python training

Python 3.10–3.12 recommended. From the project folder:

```bash
python -m venv .venv
# macOS / Linux
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python src/train.py --backend tensorflow
```

The TensorFlow pipeline uses a 12-unit LSTM with a dense output, Adam, MSE and validation-based early stopping. Results are exported to `assets/results.js` and `data/results.json`. Refresh the dashboard to view the updated results.

**Lightweight alternative** (used for the shipped, measured snapshot because TensorFlow was unavailable in the build environment):
```bash
python -m pip install -r requirements-lite.txt
python src/train.py --backend numpy
```
The alternative implements a genuine LSTM in NumPy (input, forget, candidate and output gates, backpropagation through time, Adam). TensorFlow and NumPy runs can yield different numerical results.

## Methodology

1. Sort and deduplicate observations. Filter invalid prices, forward-fill missing observations only from the past, remove leading missing prices, validate monthly continuity.
2. Engineer past log returns, 3-month rolling mean return, 6-month rolling return volatility, and 6-month log momentum. Build 12-month feature sequences.
3. Predict the next month's log return, then convert to price using the immediately preceding observed price. The early segment is split chronologically into training and validation; the final 20% of observations (2017–2020, 48 months per ticker) is held out.
4. Fit feature and target scalers only on the training portion. Train Linear Regression on flattened windows and LSTM on sequential windows. Monitor validation loss for the LSTM; never use holdout observations to fit or scale. These are rolling one-month forecasts using actual observed history at each forecast origin, not recursive multi-year forecasts.
5. Compare both learned models to a persistence (last-price) baseline. Score price-level R², MAE, RMSE, MAPE and directional accuracy (not meaningful for a flat persistence prediction). Quantile validation residuals form an illustrative 80% residual band; it is not a calibrated prediction interval.

The exported forecast timestamp is January 2021, immediately following the historical dataset. It is not a forecast for today.

### Included snapshot (NumPy LSTM, held-out R²)

| Stock | Linear Regression | LSTM | Last-price |
|---|---:|---:|---:|
| AAPL | 0.9365 | 0.9440 | 0.9361 |
| AMZN | 0.9274 | 0.9413 | 0.9396 |
| IBM | 0.0840 | 0.1627 | 0.1860 |
| MSFT | 0.9633 | 0.9749 | 0.9729 |

A high R² for price levels does **not** demonstrate tradable performance. The baseline can perform nearly as well or better. This project does not test trading strategy returns, slippage, costs or current market conditions.

## Research copilot (RAG-style + optional LLM)

### GitHub Pages / offline mode
The browser builds evidence cards from the selected ticker's actual exported metrics, forecast, dataset and pipeline. A weighted keyword retriever ranks the question against those cards and returns up to three matching evidence passages with links. This is **extractive retrieval**, not a generative LLM; it needs no network or secret.

### Local generative RAG
For actual LLM generation, install [Ollama](https://ollama.com/) locally and pull a model:

```bash
ollama pull llama3.2:3b
# Start Ollama if it isn't running already: ollama serve
python src/local_server.py
```

Open http://localhost:8000 and enable **Use local Ollama LLM** in Research copilot. The browser retrieves the evidence, and the companion server sends the question and retrieved passages to the locally running model. The model is instructed to cite evidence IDs, stay grounded, and avoid investment advice. If generation fails, the UI falls back to evidence retrieval. Set `OLLAMA_MODEL` in your shell to use a different installed model. LLM output can still hallucinate; inspect the citations.

This server binds to loopback only, and is intended for personal local use. GitHub Pages cannot execute the Python training or Ollama server. The published version remains the no-key retrieval demo. No API keys should be committed to GitHub.

## Power BI Desktop / business intelligence

The project includes a free local Power BI integration kit in `powerbi/`:

- **Power Query ETL:** reusable M function with a folder parameter and typed CSV queries.
- **Dimensional modeling:** star schema with Date, Ticker and Model dimensions, and historical price, backtest and forecast fact tables.
- **DAX measures:** filter-context-aware R², MAE, RMSE, MAPE, directional accuracy, forecast price and forecast change.
- **Interactive reporting:** build slicers, time-series drill-down, KPI cards, model comparison matrices and conditional formatting.
- **Refreshable data:** `python src/export_powerbi.py` regenerates all six BI exports from the measured results; training also refreshes them automatically.

Read [the Power BI setup guide](powerbi/README.md). [Power BI Desktop](https://learn.microsoft.com/en-us/power-bi/fundamentals/desktop-get-the-desktop/) is free for local report authoring on Windows. The kit is not a completed PBIX report; build your own report using the guide. The hosted web frontend is independent of Power BI Service.

## Zero paid-service architecture

| Component | Free approach |
|---|---|
| Hosting | GitHub Pages on a public GitHub Free repository |
| Data | Bundled historical sample; no market-data API |
| ML | Local Python, NumPy, scikit-learn, TensorFlow |
| BI | Free Power BI Desktop on Windows, optional local report |
| RAG | Built-in browser evidence retrieval |
| LLM | Optional local Ollama with an installed model, no paid API |
| Frontend | Static HTML, CSS, JavaScript, no third-party paid runtime |

No subscriptions, billing credentials, API keys, paid hosting or cloud backends are needed. Local training and LLM inference use your own computer, storage, memory, electricity, and internet connection for downloads. Keep the GitHub repository public only if you have permission to publish its content and dataset. A local Power BI report may be shared as a file; the project does not require paid Power BI Service sharing or embedding.

## Publish on GitHub Pages

1. Extract this ZIP. Create a new repository named `stock-price-prediction` on GitHub.
2. Upload the **contents** of this folder to the repository root (keep `assets/`, `data/`, `src/`, etc. together; `index.html` must be at the root). Use a public repository only if you are permitted to publish its contents and data.
3. In GitHub, open the repository → **Settings → Pages**.
4. Under Build and deployment, select **Deploy from a branch**; select `main` and `/(root)`. Save.
5. When deployment completes, visit the link shown in Pages. It normally looks like `https://YOUR-USERNAME.github.io/stock-price-prediction/`.

Alternatively, use Git from the extracted folder after creating an empty repository:

```bash
git init
git add .
git commit -m "Build stock prediction research dashboard"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/stock-price-prediction.git
git push -u origin main
```

Official [GitHub Pages publishing source instructions](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site).

## Structure

```
index.html            Dashboard (no build step)
assets/
  style.css           Responsive dashboard styling
  app.js              Chart, analytics, downloads and evidence retrieval
  results.js          Precomputed predictions and metrics
data/
  stocks.csv          Historical sample dataset
  results.json        Machine-readable backtest export
src/
  prepare_data.py     Dataset extraction
  train.py            Preprocessing, Linear Regression, TensorFlow/NumPy LSTM
  numpy_lstm.py       NumPy fallback implementation
  local_server.py     Optional local generative RAG endpoint
  export_powerbi.py   Refresh dimensional BI exports
powerbi/
  data/               Six Power BI-ready fact and dimension CSVs
  measures.dax        Filter-aware DAX KPIs
  PowerQuery.m        Parameterized ETL examples
  theme.json          Power BI report theme
  README.md           Local Desktop report-building guide
tests/
  test_pipeline.py    Backtest export checks
  test_frontend.js    Frontend logic smoke test
requirements.txt     Full Python dependencies
requirements-lite.txt
.nojekyll             Static Pages hosting
```

## Verify

```bash
python -m unittest discover -s tests -v
node tests/test_frontend.js
```

The packaged export was built and tested with NumPy/scikit-learn. Frontend logic was smoke-tested with a DOM/canvas stub in Node; a real browser executable was unavailable, so visual layout and actual browser rendering were not verified here. TensorFlow, Ollama and Power BI Desktop were not installed in the build environment, so their optional paths were provided as source, not end-to-end executed. Power BI CSVs are tested against the exported model metrics; the DAX/M setup and PBIX creation must be performed in Power BI Desktop.

**Educational research only — not financial advice.**
