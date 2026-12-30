# Power BI Desktop integration — no paid service required

This folder is an **implementation kit** for importing the actual historical data and machine learning results into the free Windows Power BI Desktop application. It includes CSV fact/dimension tables, Power Query M transformation examples, reusable DAX measures, a theme, and report-building instructions. It does not contain a rendered or verified .pbix report; create one locally using the steps below. The static StockScope dashboard is a separate, free, GitHub Pages-compatible application.

## 1. Import and ETL

1. Install [Power BI Desktop](https://learn.microsoft.com/en-us/power-bi/fundamentals/desktop-get-the-desktop/) for free on Windows. No Pro or Premium subscription is required to create, save, and open a local Desktop report.
2. In **Home → Get data → Text/CSV**, import each of the six files from `powerbi/data/`. Use **Transform Data** to inspect the column types, then **Close & Apply**.
3. Name queries exactly as the filenames without extensions. Set Date columns to Date; prices/returns/errors to Decimal number; DirectionCorrect to Whole number; Year/Month to Whole number; identifiers to Text. Preserve blank DirectionCorrect values for the persistence model.
4. Alternatively use the `PowerQuery.m` file to create a parameterized reusable ETL function with explicit types. Create a text parameter named FolderPath (absolute path to powerbi/data) and the LoadCsv function, then create each table query individually using its commented expression.

## 2. Semantic model (star schema)

In Model view, configure these **one-to-many (1:*) relationships**, with single-direction filtering from dimensions to facts.

| Dimension (1) | Fact (*) | Shared key |
|---|---|---|
| DimTicker | FactPrices, FactBacktest, FactForecast | Ticker |
| DimDate | FactPrices, FactBacktest, FactForecast | Date |
| DimModel | FactBacktest, FactForecast | ModelID |

Do not create direct fact-to-fact relationships. Mark DimDate as a Date table using its continuous Date field. Sort YearMonth by itself (ISO year-month). Keep prices as non-additive measures; never sum prices across dates, tickers or models.

### Table grain and included rows

| Table | Grain | Rows in this snapshot |
|---|---|---:|
| DimTicker | One equity | 4 |
| DimModel | One model | 3 |
| DimDate | One calendar day | 7,306 |
| FactPrices | One observed stock/month | 960 |
| FactBacktest | One stock/month/model holdout forecast | 576 |
| FactForecast | One stock/model next-month projection | 12 |

The holdout fact table repeats actual prices for each model to support model comparison. Always select a single security and use a model slicer or model rows/legend for price-based evaluation. The exported future forecast is for January 2021, not today's market.

## 3. DAX KPI measures

Copy the definitions in `measures.dax` one at a time as **New measure**. Format MAE, RMSE, prices and forecast bands as USD; MAPE, Direction Accuracy and Forecast Change as Percentage; R Squared as decimal. Error metrics use the active slicer filter context; the R² denominator is computed from actual values in the same filtered sample. R² is blank for fewer than two observations, zero target variation or mixed ticker/model selection.

## 4. Build three report pages

| Page | Suggested visuals |
|---|---|
| Historical price trends | Ticker and year-month slicers; line chart Date/Actual Price; table of Date, Ticker, ActualPrice |
| Model performance | Single-select ticker slicer; model matrix with R Squared, MAE, RMSE, MAPE, Direction Accuracy; holdout line chart with single-select model slicer and Actual Holdout Price vs Predicted Price; holdout date range slicer |
| Forecast outlook | Single-select ticker and model; KPI cards for Next Month Forecast, Forecast Change, Forecast Lower Band, Forecast Upper Band; label the date as January 2021 and residual bands as illustrative |

Use **View → Themes → Browse for themes** to import `theme.json`. Use slicers, cross-filtering, drill-down by year/month, and conditional formatting of model metrics. Keep forecast-page date filters separate from the holdout page; a holdout-only date filter would hide the forecast. Save the report locally as a .pbix file.

## 5. Refresh and validate

From the project root, run `python src/export_powerbi.py` to recreate these tables from results.json after a training run (training also exports automatically). Select Refresh in Power BI Desktop.

For the provided snapshot, select MSFT / LSTM and all test observations: R Squared should round to 0.975 and the holdout month count should be 48. Select IBM / Last-price baseline and R Squared should round to 0.186; directional accuracy is blank for that baseline. Cross-check the other models against the browser dashboard and the JSON export.

## Cost and limitations

- Power BI Desktop: free local Windows report authoring. No Power BI Service publishing, workspace, paid license, premium capacity, gateway, or embedded service is required.
- Share the static frontend on GitHub Pages, and optionally put your own .pbix file in your public repository for people to open in Power BI Desktop. Avoid publishing financial data unless you are authorized to redistribute it.
- No OpenAI API, Microsoft Copilot subscription, paid market-data API, or cloud LLM is necessary. Local Ollama is optional and uses your own hardware; offline evidence retrieval works on the web.
- Power Query M and DAX are provided as source and were not executed in Power BI Desktop in this environment. CSV exports are generated and tested by Python; no actual PBIX was created here.

Official references: [Power BI Desktop](https://learn.microsoft.com/en-us/power-bi/fundamentals/desktop-get-the-desktop/), [Text/CSV connector](https://learn.microsoft.com/power-query/connectors/textcsv), [Model relationships](https://learn.microsoft.com/en-us/power-bi/transform-model/desktop-relationships-understand).
