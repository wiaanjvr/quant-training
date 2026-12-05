"""C5.P1 (The rebalancing engine): the firm's mandate register for its 72 accounts, mandates.json (c5_definitions.md
section 11). Rules by the client's risk profile (position cap, sector cap, cash range); the firm's simplified tax rate
(0 for the charitable foundations, 0.20 otherwise); an exclusion of extractive industries (Energy and Materials shares) for
the two foundations, which leaves the Vale Charitable Foundation's five-share account unable to meet its mandate without
a new holding; and the committee's US target, with 3% kept in cash and a 5% band, for the Haddad Family's account."""
import json

import pandas as pd

from c5b_common import D, LESSONS, fifo_lots, local_closes, securities

RULES = {"conservative": {"max_position": 0.20, "max_sector": 0.35, "cash": [0.02, 0.08]},
         "balanced": {"max_position": 0.20, "max_sector": 0.40, "cash": [0.01, 0.06]},
         "growth": {"max_position": 0.25, "max_sector": 0.45, "cash": [0.005, 0.05]}}
TARGETS = ["C5.P1/part2/files", "C5.P1/part3/files"]


def register():
    accounts = pd.read_csv(D / "market/accounts.csv").merge(pd.read_csv(D / "market/clients.csv"), on="client_id")
    sec = securities()
    extractive = sorted(sec.index[sec.sector.isin(["Energy", "Materials"])])
    target = pd.read_csv(LESSONS / "C5.7/files/target.csv").set_index("ticker")["weight"]
    out = {}
    for a in accounts.itertuples():
        m = {k: (list(v) if isinstance(v, list) else v) for k, v in RULES[a.risk_profile].items()}
        charity = "Foundation" in a.name
        m["tax_rate"] = 0.0 if charity else 0.20
        if charity:
            m["exclude"] = [t for t in extractive if sec.loc[t, "currency"] == a.currency]
        if a.account_id == "ACC0068":
            m["target"] = {t: round(float(w * 0.97), 6) for t, w in target.items()}   # 3% kept in cash
            m["band"] = 0.05
        out[a.account_id] = m
    return out


if __name__ == "__main__":
    reg = register()
    for folder in TARGETS:
        (LESSONS / folder).mkdir(parents=True, exist_ok=True)
        with open(LESSONS / folder / "mandates.json", "w", encoding="utf-8") as handle:
            json.dump(reg, handle, indent=1, sort_keys=True)
    print(len(reg), "mandates;", {k: v for k, v in reg.items() if "exclude" in v or "target" in v}.keys())
    tx = pd.read_csv(D / "market/transactions.csv")
    px = local_closes().iloc[-1]
    sec = securities()
    for acc in ("ACC0009", "ACC0051", "ACC0061", "ACC0037", "ACC0068"):
        lots = fifo_lots(tx, acc)
        print(acc, sorted(set(lots.ticker)), "sectors", lots.groupby(sec.loc[lots.ticker, "sector"].to_numpy()).size().to_dict(),
              "exclude", reg[acc].get("exclude"))
