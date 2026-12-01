"""Assemble part 2 and part 3 starters and solutions from the pieces."""
from pathlib import Path

ROOT = Path("/Users/wiaanjvr/Documents/quant-training/content/lessons/A3/A3.B1")
HERE = Path(__file__).parent

p1 = (ROOT / "part1/solution.py").read_text()
p1_body = p1.split('\nif __name__ == "__main__":')[0]
p1_body = p1_body.split("import pandas as pd\n", 1)[1].strip("\n")
p2_all = (HERE / "part2_new.py").read_text()
p2_repair = p2_all.split("# The reporting system's return code, corrected.")[0].replace(
    "# ---- Part 2 ---------------------------------------------------------------------------\n\n", "").strip("\n")
p2_returns = p2_all.split("# The reporting system's return code, corrected.")[1].strip("\n")
p3_all = (HERE / "part3_new.py").read_text()

BANNER = "# ---- {} " 

def banner(text):
    line = f"# ---- {text} "
    return line + "-" * (100 - len(line))

DEFECTIVE = '''def daily_returns(values, flows):
    """Daily time-weighted returns: each close's value net of that day's flows, over the previous close's
    value. A day after a close with no value is not measured (NaN)."""
    previous = values.shift(1)
    returns = (values - flows.shift(1)) / previous - 1
    return returns.iloc[1:]


def monthly_returns(values, flows):
    """Monthly time-weighted returns: each calendar month's daily returns, compounded. A month with no
    measured day is NaN."""
    daily = daily_returns(values, flows)
    return daily.resample("ME").sum()'''

P2_MAIN_STARTER = '''if __name__ == "__main__":
    actions = pd.read_csv("corporate_actions.csv")
    found = reconcile_prices("prices_feed_with_gaps.csv", pd.read_csv("prices.csv"), actions)
    print("What part 1 found in the feed:")
    print(found["cause"].value_counts().to_string())'''

P2_MAIN_SOLUTION = '''def period_returns(transactions, prices, accounts):
    """Each account's time-weighted return over the whole of `prices`' dates, as a decimal."""
    values, flows = valuation(transactions, prices, accounts)
    return (1 + daily_returns(values, flows)).prod() - 1


if __name__ == "__main__":
    feed = pd.read_csv("prices_feed_with_gaps.csv")
    actions = pd.read_csv("corporate_actions.csv")
    repaired, audit = repair_prices(feed, actions)
    found = reconcile_prices("prices_feed_with_gaps.csv", pd.read_csv("prices.csv"), actions)
    agree = audit[["date", "ticker", "cause"]].equals(found[["date", "ticker", "cause"]])
    print(len(audit), "repairs; the same cells and causes as the reconciliation:", agree)

    # Every share outside the vendor's twelve is priced from the master in all three versions.
    master = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
    master = master.loc[repaired.index]
    delivered = feed.assign(date=pd.to_datetime(feed["date"])).pivot(index="date", columns="ticker", values="close")
    as_delivered = master.copy()
    as_delivered[repaired.columns] = delivered.reindex(repaired.index).ffill()  # what the reports did
    from_repair = master.copy()
    from_repair[repaired.columns] = repaired

    transactions = pd.read_csv("transactions.csv")
    accounts = pd.read_csv("accounts.csv")["account_id"].tolist()
    returns = pd.DataFrame({
        "as delivered": period_returns(transactions, as_delivered, accounts),
        "repaired": period_returns(transactions, from_repair, accounts),
        "master": period_returns(transactions, master, accounts),
    })
    returns["delivered error (bp)"] = (returns["as delivered"] - returns["master"]) * 10_000
    returns["repair error (bp)"] = (returns["repaired"] - returns["master"]) * 10_000
    print(returns[returns["delivered error (bp)"].abs() >= 1].round(4).to_string())
    print("Largest repair error:", round(returns["repair error (bp)"].abs().max(), 2), "bp")'''

HEAD2_STARTER = '''# The data desk audit, part 2: repair the feed and correct the returns.
# Write repair_prices and valuation to Dev's specification, and fix the reporting system's return code.
#
# In your workspace: prices_feed_with_gaps.csv, corporate_actions.csv, prices.csv (the master),
# transactions.csv and accounts.csv.

import numpy as np
import pandas as pd

'''
HEAD2_SOLUTION = '''# The data desk audit, part 2: repair the feed and correct the returns.

import numpy as np
import pandas as pd

'''

part2_starter = (HEAD2_STARTER + banner("Part 1: reference solution") + "\n\n" + p1_body + "\n\n\n"
                 + banner("Part 2: your work starts here") + "\n\n\n"
                 + banner("The reporting system's return code, as it ran this year. Three lines are wrong.") + "\n\n"
                 + DEFECTIVE + "\n\n\n" + P2_MAIN_STARTER + "\n")
part2_solution = (HEAD2_SOLUTION + banner("Part 1: reference solution") + "\n\n" + p1_body + "\n\n\n"
                  + banner("Part 2") + "\n\n" + p2_repair + "\n\n\n"
                  + banner("The reporting system's return code, corrected") + "\n\n" + p2_returns + "\n\n\n"
                  + P2_MAIN_SOLUTION + "\n")
(ROOT / "part2/starter.py").write_text(part2_starter)
(ROOT / "part2/solution.py").write_text(part2_solution)

# Part 3: only what part 3 builds on (valuation and the corrected return code).
valuation_src = "def valuation(" + p2_repair.split("def valuation(")[1]
p3_split = p3_all.split("# Tests: small cases whose answers can be worked out by hand.")
p3_funcs = p3_split[0].replace("# ---- Part 3 ---------------------------------------------------------------------------\n\n", "")
p3_imports, p3_funcs = p3_funcs.split("\n\n\n", 1)
p3_tests = p3_split[1].strip("\n")

HEAD3 = '''# The data desk audit, part 3: prove the returns and draw them.
{extra}
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
{testing}from scipy import optimize

'''
P3_MAIN_STARTER = '''if __name__ == "__main__":
    prices = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
    prices = prices.loc["2025-11-17":"2026-10-30"]  # the reporting period
    accounts = pd.read_csv("accounts.csv")
    values, flows = valuation(pd.read_csv("transactions.csv"), prices, accounts["account_id"].tolist())
    print(values.shape, "account values:", values.index[0].date(), "to", values.index[-1].date())'''

P3_MAIN_SOLUTION = '''if __name__ == "__main__":
    prices = pd.read_csv("prices.csv", parse_dates=["date"]).pivot(index="date", columns="ticker", values="close")
    prices = prices.loc["2025-11-17":"2026-10-30"]  # the reporting period
    accounts, clients = pd.read_csv("accounts.csv"), pd.read_csv("clients.csv")
    values, flows = valuation(pd.read_csv("transactions.csv"), prices, accounts["account_id"].tolist())
    family_values, family_flows = family_totals(values, flows, accounts, clients, pd.read_csv("fx_rates.csv"))

    names = clients.set_index("client_id")
    report = pd.DataFrame({
        "family": names.loc[family_values.columns, "name"],
        "currency": names.loc[family_values.columns, "base_currency"],
        "time-weighted": (1 + daily_returns(family_values, family_flows)).prod() - 1,
        "money-weighted": [money_weighted_return(family_values[c], family_flows[c]) for c in family_values],
    })
    print(report.round(4).to_string())

    family = "C040"
    chart_pack(family_values[family], family_flows[family],
               f"{names.loc[family, 'name']}: 17 Nov 2025 to 30 Oct 2026, {names.loc[family, 'base_currency']}")'''

part3_starter = (HEAD3.format(testing="", extra="# Write family_totals, money_weighted_return and chart_pack to Tobias's specification, and\n# the tests that prove the key numbers.\n#\n# In your workspace: prices.csv, transactions.csv, accounts.csv, clients.csv and fx_rates.csv.\n")
                 + banner("Part 2: reference solution (what part 3 builds on)") + "\n\n" + valuation_src.strip("\n") + "\n\n\n"
                 + p2_returns + "\n\n\n" + banner("Part 3: your work starts here") + "\n\n\n" + P3_MAIN_STARTER + "\n")
part3_solution = (HEAD3.format(extra="", testing="from numpy.testing import assert_allclose\nfrom pandas.testing import assert_frame_equal\n")
                  + banner("Part 2: reference solution (what part 3 builds on)") + "\n\n" + valuation_src.strip("\n") + "\n\n\n"
                  + p2_returns + "\n\n\n" + banner("Part 3") + "\n\n" + p3_funcs.strip("\n") + "\n\n\n"
                  + banner("Tests: small cases whose answers can be worked out by hand") + "\n\n" + p3_tests + "\n\n\n"
                  + P3_MAIN_SOLUTION + "\n")
(ROOT / "part3/starter.py").write_text(part3_starter)
(ROOT / "part3/solution.py").write_text(part3_solution)
print("built")
