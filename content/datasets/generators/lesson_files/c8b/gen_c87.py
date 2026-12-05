"""C8.7 Explore files: the value-and-reversal portfolio's gross trades (dated by the formation date that decided them)
and its monthly gross active return against the equal-weighted universe. Writes into C8.7/files/."""
import pandas as pd

import c8bref as ref

OUT = ref.CONTENT / "lessons" / "C8" / "C8.7" / "files"
P = ref.panel("research_panel.parquet")
R = ref.returns_table(P)
RF = ref.monthly_rf(R.index)
dates = sorted(P["date"].unique())
decision_of_row = dict(zip(R.index, dates))
vr, _ = ref.value_reversal(P, R)
gross = ref.backtest(ref.long_to_wide(vr), R, 0.0, risk_free=RF, periods_per_year=12)
bench = ref.backtest(ref.long_to_wide(ref.equal_weight_all(P)), R, 0.0, risk_free=RF, periods_per_year=12)
trades = ref.trades_from(gross, R).stack().rename("trade").rename_axis(["row", "company_id"]).reset_index()
trades = trades[trades["trade"].abs() > 0]
trades["date"] = trades["row"].map(decision_of_row)
trades["trade"] = trades["trade"].round(10)
trades[["date", "company_id", "trade"]].sort_values(["date", "company_id"]).to_parquet(OUT / "vr_trades.parquet", index=False, compression="zstd")
first = R.index[R.index > vr["date"].min()][0]
active = (gross["net"] - bench["net"]).loc[first:]
pd.DataFrame({"date": active.index.strftime("%Y-%m-%d"), "gross_active": active.round(10).to_numpy()}).to_csv(OUT / "vr_active.csv", index=False)
print(len(trades), len(active), 12 * active.mean())
