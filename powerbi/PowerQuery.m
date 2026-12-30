// Power Query M: create a text parameter FolderPath containing the absolute path
// of the extracted powerbi/data folder. Create a blank query, name it LoadCsv,
// and paste the function below into Advanced Editor.
(fileName as text) as table =>
let
    Source = Csv.Document(File.Contents(FolderPath & "/" & fileName), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true])
in Headers

// Create the following six separate blank queries (name each to match its CSV).
// Paste the corresponding expression individually into Advanced Editor.
// "en-US" is explicit because the CSVs contain a decimal point.
// DimTicker
// let Source = LoadCsv("DimTicker.csv") in Table.TransformColumnTypes(Source,{{"Ticker",type text},{"Company",type text}},"en-US")

// DimModel
// let Source = LoadCsv("DimModel.csv") in Table.TransformColumnTypes(Source,{{"ModelID",type text},{"Model",type text}},"en-US")

// DimDate
// let Source = LoadCsv("DimDate.csv") in Table.TransformColumnTypes(Source,{{"Date",type date},{"Year",Int64.Type},{"Month",Int64.Type},{"YearMonth",type text}},"en-US")

// FactPrices
// let Source = LoadCsv("FactPrices.csv") in Table.TransformColumnTypes(Source,{{"Date",type date},{"Ticker",type text},{"ActualPrice",type number},{"Split",type text}},"en-US")

// FactBacktest
// let Source = LoadCsv("FactBacktest.csv"), Normalized = Table.ReplaceValue(Source,"",null,Replacer.ReplaceValue,{"DirectionCorrect"}) in Table.TransformColumnTypes(Normalized,{{"Date",type date},{"Ticker",type text},{"ModelID",type text},{"ActualPrice",type number},{"PredictedPrice",type number},{"PreviousPrice",type number},{"Error",type number},{"AbsError",type number},{"SquaredError",type number},{"AbsolutePctError",type number},{"DirectionCorrect",Int64.Type}},"en-US")

// FactForecast
// let Source = LoadCsv("FactForecast.csv") in Table.TransformColumnTypes(Source,{{"Date",type date},{"Ticker",type text},{"ModelID",type text},{"ForecastPrice",type number},{"LowerBand",type number},{"UpperBand",type number},{"LastObservedPrice",type number},{"Backend",type text}},"en-US")
