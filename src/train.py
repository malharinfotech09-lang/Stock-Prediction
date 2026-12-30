"""Chronological one-month-ahead backtest; exports browser-ready results.
Default is TensorFlow; --backend numpy runs an actual small LSTM without TensorFlow.
No target-period feature values are used; scalers are fitted on training only.
"""
import argparse, json
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import r2_score, mean_absolute_error, mean_squared_error
from numpy_lstm import NumpyLSTM
from export_powerbi import export_powerbi

ROOT = Path(__file__).resolve().parents[1]
LOOKBACK = 12
NAMES = {"AAPL":"Apple", "MSFT":"Microsoft", "AMZN":"Amazon", "IBM":"IBM"}
SEED = 42

def load_series(frame, ticker):
    part = frame.loc[frame.Ticker.eq(ticker), ["Date","Price"]].copy()
    part.Date = pd.to_datetime(part.Date, errors="coerce")
    part.Price = pd.to_numeric(part.Price, errors="coerce")
    part = part.dropna(subset=["Date"]).sort_values("Date").drop_duplicates("Date", keep="last")
    # No backward fill: only historical prices may fill missing values.
    part.loc[part.Price.le(0), "Price"] = np.nan
    part.Price = part.Price.ffill()
    part = part.dropna()
    if len(part) < 80:
        raise ValueError(f"{ticker}: need at least 80 valid observations")
    periods = part.Date.dt.to_period("M")
    if periods.duplicated().any() or not (periods.astype("int64").diff().dropna() == 1).all():
        raise ValueError(f"{ticker}: input must contain one consecutive observation per month")
    return part.reset_index(drop=True)

def features(p):
    s = pd.Series(np.log(p))
    r = s.diff()
    return np.column_stack([r, r.rolling(3).mean(), r.rolling(6).std(), s.diff(6)])

def metrics(actual, pred, previous):
    error = actual - pred
    return {"r2":float(r2_score(actual,pred)), "mae":float(mean_absolute_error(actual,pred)),
            "rmse":float(np.sqrt(mean_squared_error(actual,pred))),
            "mape":float(np.mean(np.abs(error/actual))*100),
            "direction":float(np.mean(np.sign(actual-previous)==np.sign(pred-previous))*100)}

def fit_tf(X, y, Xv, yv, epochs):
    import tensorflow as tf
    tf.keras.utils.set_random_seed(SEED)
    model = tf.keras.Sequential([tf.keras.layers.Input(X.shape[1:]),
        tf.keras.layers.LSTM(12), tf.keras.layers.Dense(1)])
    model.compile(optimizer=tf.keras.optimizers.Adam(0.003), loss="mse")
    history = model.fit(X, y, validation_data=(Xv,yv), epochs=epochs, batch_size=16,
        shuffle=False, verbose=0, callbacks=[
            tf.keras.callbacks.EarlyStopping(monitor="val_loss",patience=15,restore_best_weights=True)])
    return lambda values:model.predict(values,verbose=0).reshape(-1), len(history.history["loss"])

def train_one(part, backend, epochs):
    p = part.Price.to_numpy(float)
    date = part.Date.dt.strftime("%Y-%m-%d").tolist()
    f = features(p)
    # A sequence ending at t predicts log(price[t+1]/price[t]).
    ix = np.arange(LOOKBACK+6, len(p))
    X = np.stack([f[i-LOOKBACK:i] for i in ix])
    y = np.log(p[ix]/p[ix-1])
    boundary = int(len(p)*0.8)
    # 2001–2016 train, with a validation tail; 2017–2020 untouched test.
    train = ix < boundary
    test = ~train
    cutoff = int(train.sum()*.85)
    X_train, X_val, X_test = X[:cutoff], X[cutoff:train.sum()], X[test]
    y_train, y_val = y[:cutoff], y[cutoff:train.sum()]
    xs = StandardScaler().fit(X_train.reshape(-1,X.shape[-1]))
    ys = StandardScaler().fit(y_train.reshape(-1,1))
    def scale(x): return xs.transform(x.reshape(-1,x.shape[-1])).reshape(x.shape)
    X_train, X_val, X_test = map(scale,(X_train,X_val,X_test))
    z, zv = ys.transform(y_train[:,None]).ravel(),ys.transform(y_val[:,None]).ravel()
    lin = LinearRegression().fit(X_train.reshape(len(X_train),-1),z)
    if backend=="tensorflow":
        lstm, ran = fit_tf(X_train,z,X_val,zv,epochs)
    else:
        model=NumpyLSTM(X.shape[-1],12,SEED)
        ran=model.fit(X_train,z,X_val,zv,epochs=epochs)
        lstm=model.predict
    def inv(v): return ys.inverse_transform(np.asarray(v).reshape(-1,1)).ravel()
    def lr(a): return inv(lin.predict(a.reshape(len(a),-1)))
    def ls(a): return inv(lstm(a))
    prev, actual = p[ix[test]-1],p[ix[test]]
    preds = {"linear":prev*np.exp(lr(X_test)), "lstm":prev*np.exp(ls(X_test)), "naive":prev}
    val_prev = p[ix[cutoff:train.sum()]-1]
    val_actual = p[ix[cutoff:train.sum()]]
    # Empirical 10th/90th percentiles of validation log-return residuals; not guaranteed coverage.
    upperlower={}
    next_x=scale(f[-LOOKBACK:][None,:,:])
    next_vals={"linear":float(p[-1]*np.exp(lr(next_x)[0])),
               "lstm":float(p[-1]*np.exp(ls(next_x)[0])),"naive":float(p[-1])}
    for key,vhat in {"linear":lr(X_val),"lstm":ls(X_val),"naive":np.zeros(len(X_val))}.items():
        residual=np.log(val_actual/val_prev)-vhat
        lo,hi=np.quantile(residual,[.1,.9])
        upperlower[key]=[float(next_vals[key]*np.exp(lo)),float(next_vals[key]*np.exp(hi))]
    direction=metrics(actual,preds["naive"],prev)
    return {"dates":date,"prices":p.tolist(),"testStart":boundary,"testDates":[date[i] for i in ix[test]],
            "actual":actual.tolist(),"predictions":{k:v.tolist() for k,v in preds.items()},
            "metrics":{k:metrics(actual,v,prev) for k,v in preds.items()},
            "forecast":next_vals,"intervals":upperlower,
            "forecastDate":str((part.Date.iloc[-1]+pd.DateOffset(months=1)).date()),
            "trainCount":int(cutoff),"validationCount":int(train.sum()-cutoff),
            "testCount":int(test.sum()),"epochs":ran}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--backend",choices=["tensorflow","numpy"],default="tensorflow")
    ap.add_argument("--input",type=Path,default=ROOT/"data"/"stocks.csv")
    ap.add_argument("--epochs",type=int,default=160)
    args=ap.parse_args()
    frame=pd.read_csv(args.input)
    for required in ("Date","Ticker","Price"):
        if required not in frame: raise ValueError(f"Missing CSV column {required}")
    output={"backend":args.backend,"frequency":"monthly","source":
        "Matplotlib Stocks.csv sample (upstream: Yahoo Finance)" if args.input.resolve()==(ROOT/"data"/"stocks.csv").resolve() else "User-supplied CSV",
        "lookback":LOOKBACK,"tickers":{}}
    for ticker in sorted(frame.Ticker.dropna().unique()):
        entry=train_one(load_series(frame,ticker),args.backend,args.epochs)
        entry["name"]=NAMES.get(ticker,ticker)
        output["tickers"][ticker]=entry
        print(ticker, {k:round(v["r2"],4) for k,v in entry["metrics"].items()})
    # JSON supports external analysis; JS data wrapper also works when index.html is opened directly.
    encoded=json.dumps(output,separators=(",",":"),allow_nan=False)
    (ROOT/"data"/"results.json").write_text(encoded+"\n")
    (ROOT/"assets"/"results.js").write_text("window.STOCK_RESULTS = "+encoded+";\n")
    print("Power BI exports:", export_powerbi(output))
if __name__=="__main__":
    main()
