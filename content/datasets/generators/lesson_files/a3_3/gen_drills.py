import numpy as np
import pandas as pd

ROOT = "/Users/wiaanjvr/Documents/quant-training/content/reviews/"
rng = np.random.default_rng(20261201)
days = pd.bdate_range("2026-06-15", "2026-09-11")
us_closed = pd.to_datetime(["2026-06-19", "2026-07-03", "2026-09-07"])
uk_closed = pd.to_datetime(["2026-08-31"])
fund_path = 48.20 * np.exp(np.cumsum(rng.normal(0.0004, 0.009, len(days))))
bench_path = 3125.0 * np.exp(np.cumsum(rng.normal(0.0003, 0.008, len(days))))
fund = pd.Series(fund_path, index=days).round(4)
bench = pd.Series(bench_path, index=days).round(2)
fund = fund[~fund.index.isin(us_closed)]
bench = bench[~bench.index.isin(uk_closed)]
f = fund.rename("nav").to_frame(); f.index.name = "date"
b = bench.rename("level").to_frame(); b.index.name = "date"
f.to_csv(ROOT + "a3_3_benchmark_dates/files/fund_nav.csv", float_format="%.4f", date_format="%Y-%m-%d")
b.to_csv(ROOT + "a3_3_benchmark_dates/files/benchmark.csv", float_format="%.2f", date_format="%Y-%m-%d")
print(len(f), len(b), len(f.index.intersection(b.index)))

lines = """sedol,ticker,name,listed,lot_size
0263494,BWS,Brightwater Software,13/02/2001,"1,000"
0798059,CFA,Crestfall Aerospace,28/06/1989,500
3134865,FLM,Fairlight Machinery,18/06/2013,"1,000"
0081180,GRB,Garrowby Bank,25/04/2014,"2,500"
4031976,HBR,Harbour REIT,13/07/1988,100
0540528,LWO,Lowther Offices,09/01/1990,"1,000"
0876289,QWL,Queensway Land,02/02/2009,500
"""
open(ROOT + "a3_3_sedol_codes/files/instrument_list.csv", "w").write(lines)
