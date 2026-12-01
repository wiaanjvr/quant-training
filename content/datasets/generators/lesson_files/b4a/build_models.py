"""Build model_portfolios.csv: the firm's model portfolios from fund NAVs, rebalanced at each month end."""
import numpy as np, pandas as pd, sys
from scipy import stats
D="/Users/wiaanjvr/Documents/quant-training/content/datasets/v1/"
fp=pd.read_csv(D+"finance/fund_prices.csv",parse_dates=["date"]); nav=fp.pivot(index="date",columns="fund_id",values="nav")
fr=nav.pct_change()
MODELS={"cautious":{"MWEI":0.30,"SGBE":0.60,"KGLD":0.10},
        "balanced":{"MWEI":0.55,"SGBE":0.35,"KGLD":0.10},
        "growth":{"MWEI":0.85,"SGBE":0.10,"KGLD":0.05}}
dates=nav.index
month_end=set(pd.Series(dates,index=dates).resample("ME").last().tolist())
out={}
for name,w in MODELS.items():
    funds=list(w); weights=np.array([w[f] for f in funds])
    value=100.0; hold=value*weights; vals=[value]
    for d in range(1,len(dates)):
        hold=hold*(1+fr[funds].iloc[d].to_numpy())
        value=hold.sum(); vals.append(round(value,4))
        if dates[d] in month_end: hold=value*weights
    out[name]=vals
df=pd.DataFrame(out,index=dates); df.index.name="date"
df=df.round(4)
if len(sys.argv)>1: df.to_csv(sys.argv[1])
r=df.pct_change().dropna()
for c in df:
    x=r[c]; n=len(x); R=df[c].iloc[-1]/df[c].iloc[0]-1
    me=df[c].resample("ME").last().pct_change().dropna()
    print(c, "n %d total %.4f cagr %.4f arith %.4f vol %.4f gap %.4f s2/2 %.4f | med %.5f mean %.5f q05 %.5f worst %.4f skew %.3f kurt %.3f madsd %.4f ratio %.3f | monthly mean*12 %.4f msd %.4f worst month %.4f nmonths %d"%(
        n,R,(1+R)**(252/n)-1,x.mean()*252,x.std()*np.sqrt(252),x.mean()*252-((1+R)**(252/n)-1),x.var()*252/2,x.median(),x.mean(),x.quantile(0.05),x.min(),stats.skew(x),stats.kurtosis(x),1.4826*np.median(np.abs(x-x.median())),x.std()/(1.4826*np.median(np.abs(x-x.median()))),me.mean()*12,me.std()*np.sqrt(12),me.min(),len(me)))
    yr={y:(df[c][df.index.year==y].iloc[-1]/df[c][df.index.year==y-1].iloc[-1]-1) for y in [2024,2025]}
    dd=(df[c]/df[c].cummax()-1).min()
    print("   calendar years", {k:round(v,4) for k,v in yr.items()}, "mean", round(np.mean(list(yr.values())),4), "maxdd", round(dd,4), "total/3", round(R/3,4), "total/(n/252)", round(R/(n/252),4))
