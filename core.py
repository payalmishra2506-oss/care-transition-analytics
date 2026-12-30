import numpy as np, pandas as pd

def load(src):
    df = pd.read_csv(src)
    names = {}
    for c in df.columns:
        l = c.lower()
        if "date" in l: names[c] = "date"
        elif "apprehended" in l: names[c] = "intake"
        elif "transferred" in l: names[c] = "transfers"
        elif "discharged" in l: names[c] = "discharges"
        elif "cbp" in l: names[c] = "cbp"
        elif "hhs" in l: names[c] = "hhs"
    df = df.rename(columns=names)[list(names.values())]
    df["date"] = pd.to_datetime(df["date"], format="mixed", errors="coerce")
    for c in df.columns.drop("date"):
        df[c] = pd.to_numeric(df[c].astype(str).str.replace(",", ""), errors="coerce")
    df = df.dropna().drop_duplicates("date").sort_values("date").reset_index(drop=True)
    df["transfer_eff"] = df.transfers / df.cbp.replace(0, np.nan)
    df["discharge_eff"] = df.discharges / df.hhs.replace(0, np.nan)
    df["backlog"] = df.transfers - df.discharges   # net HHS accumulation
    return df

def kpis(d):
    mean, std = d.discharge_eff.mean(), d.discharge_eff.std()
    return {
        "Transfer Efficiency Ratio": d.transfer_eff.mean(),
        "Discharge Effectiveness Index": mean,
        "Pipeline Throughput": d.discharges.sum() / max(d.intake.sum(), 1),
        "Backlog Accumulation Rate (children/report)": d.backlog.mean(),
        "Outcome Stability Score (0-1)": 1 / (1 + std / mean) if mean else 0,
    }

def monthly(d):
    return d.set_index("date").resample("MS").agg(
        {"intake":"sum","transfers":"sum","discharges":"sum","hhs":"mean",
         "discharge_eff":"mean","backlog":"sum"}).dropna()

def day_type(d):
    g = np.where(d.date.dt.dayofweek >= 5, "Weekend", "Weekday")
    return d.groupby(g)[["transfer_eff","discharge_eff","transfers","discharges"]].mean()

def stagnation(d, n=7):
    bad = d.backlog > 0
    runs = d[bad].groupby((bad != bad.shift()).cumsum()[bad])
    out = [(g.date.iloc[0].date(), g.date.iloc[-1].date(), len(g), int(g.backlog.sum()))
           for _, g in runs if len(g) >= n]
    return pd.DataFrame(out, columns=["start","end","reports","children added"])
