# Builds work/data.pkl from the three raw CSV files: python make_data.py ../../data/raw
import sys, os, glob
import pandas as pd, numpy as np, holidays
K = {"dai_noi": "IC", "minh_mang": "MM", "khai_dinh": "KD"}
out = []
for key, s in K.items():
    d = pd.read_csv(glob.glob(f"{sys.argv[1]}/*{key}*.csv")[0], encoding="utf-8-sig", parse_dates=["date"]).sort_values("date").reset_index(drop=True)
    t = d.date.dt
    d["weekday"], d["month"], d["day"], d["dayofyear"], d["year"] = t.weekday, t.month, t.day, t.dayofyear, t.year
    d["weekofyear"] = t.isocalendar().week.astype(int); d["is_weekend"] = (d.weekday >= 5).astype(int)
    vn = pd.to_datetime(sorted(holidays.Vietnam(years=range(2022, 2027)).keys()))
    d["holiday"] = d.date.isin(vn).astype(int)
    d["days_to_holiday"] = [min(30, int(np.abs((vn - x).days).min())) for x in d.date]
    d["time_idx"] = np.arange(len(d)); d["s"] = s; out.append(d)
os.makedirs("work", exist_ok=True); pd.concat(out, ignore_index=True).to_pickle("work/data.pkl")
