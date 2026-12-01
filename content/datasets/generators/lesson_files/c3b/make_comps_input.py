import pandas as pd
D='/Users/wiaanjvr/Documents/quant-training/content/datasets/v1/'
f=pd.read_csv(D+'market/fundamentals.csv'); s=pd.read_csv(D+'market/securities.csv'); p=pd.read_csv(D+'market/prices.csv'); bs=pd.read_csv(D+'finance/balance_sheet.csv')
x=(f[f.fiscal_year==2025].merge(s[['ticker','name','sector','currency']],on='ticker')
   .merge(p[p.date=='2026-10-30'][['ticker','close']],on='ticker').merge(bs[bs.fiscal_year==2025][['ticker','cash_m']],on='ticker'))
x=x.rename(columns={'close':'price'})
cols=['ticker','name','sector','currency','price','shares_m','revenue_m','ebitda_m','net_income_m','total_equity_m','total_debt_m','cash_m']
x=x[cols].sort_values('ticker')
x.to_csv('/Users/wiaanjvr/Documents/quant-training/content/lessons/C3/C3.7/master/files/comps_input.csv',index=False)
print(x.head(3).to_string()); print(len(x))
