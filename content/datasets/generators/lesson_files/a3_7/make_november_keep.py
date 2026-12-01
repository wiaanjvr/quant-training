"""Build vendor_feed_2026-11.csv: the vendor's November delivery for the feed's twelve shares.

Continues from the 2026-10-30 closes. Planted: QLN 104.50 keyed as 10450.00 on Tuesday 2026-11-17
(reversed the next day) and a genuine Crestfall Aerospace (CFA) profit warning on Thursday 2026-11-19:
-38%, heavy volume, no recovery. One empty close (GRB 2026-11-25).
"""
import numpy as np, pandas as pd
D="/Users/wiaanjvr/Documents/quant-training/content/datasets/v1/market/"
feed=pd.read_csv(D+"exports/prices_feed_with_gaps.csv", parse_dates=["date"])
w=feed.pivot(index="date", columns="ticker", values="close")
v=feed.pivot(index="date", columns="ticker", values="volume")
last=w.iloc[-1]; vmed=v.iloc[-60:].median()
dates=pd.bdate_range("2026-11-02","2026-11-27")
rng=np.random.default_rng(20261130)
sd={"ALD":0.016,"AMM":0.017,"CFA":0.010,"GRB":0.009,"HVU":0.009,"JNF":0.010,"NGB":0.008,"PNF":0.010,"QLN":0.013,"QWL":0.010,"RVD":0.008,"SBT":0.013}
rows=[]
closes={}
for t in w.columns:
    z=np.clip(rng.standard_t(5,len(dates))/np.sqrt(5/3),-2.5,2.5)
    r=sd[t]*z
    p=[]; prev=last[t]
    for x in r:
        prev=round(prev*(1+x),2); p.append(prev)
    closes[t]=p
# QLN: a steady slide to 104.62 on 11-16, true 104.50 on 11-17
q=[114.59]
path=[112.80,113.41,111.95,110.62,109.88,108.15,108.73,107.20,106.31,105.08,104.50,104.50,103.95,104.88,105.36,104.71,106.02,105.47,106.39,107.11]
assert len(path)==len(dates)
closes["QLN"]=path
# CFA: drifts to 10.41 on 11-18, profit warning 11-19
cfa=[10.31,10.22,10.35,10.40,10.29,10.33,10.47,10.38,10.44,10.36,10.32,10.27,10.41,6.45,6.21,6.37,6.30,6.18,6.24,6.29]
assert len(cfa)==len(dates)
closes["CFA"]=cfa
for t in w.columns:
    for i,d in enumerate(dates):
        vol=int(vmed[t]*np.exp(rng.normal(0,0.25)))
        rows.append({"date":d.strftime("%Y-%m-%d"),"ticker":t,"close":closes[t][i],"volume":vol})
df=pd.DataFrame(rows)
# CFA volume on and after the warning
spike={"2026-11-19":12.0,"2026-11-20":5.5,"2026-11-23":3.1,"2026-11-24":2.2,"2026-11-25":1.8}
for d,m in spike.items():
    k=(df.ticker=="CFA")&(df.date==d); df.loc[k,"volume"]=(df.loc[k,"volume"]*m).astype(int)
# fat finger: decimal point dropped
df.loc[(df.ticker=="QLN")&(df.date=="2026-11-17"),"close"]=10450.00
df=df.sort_values(["date","ticker"]).reset_index(drop=True)
df["close"]=df["close"].astype(float)
df.loc[(df.ticker=="GRB")&(df.date=="2026-11-25"),"close"]=np.nan
df.to_csv("vendor_feed_2026-11.csv", index=False, float_format="%.2f", na_rep="")
print(df.head(13)); print(len(df))
