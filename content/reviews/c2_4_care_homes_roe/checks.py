import pandas as pd

from qcheck import CheckFailed, check, expect, short

ACCOUNTS = {"fiscal_year": [2023, 2024, 2025], "revenue": [150.0, 153.0, 156.0], "net_income": [12.0, 12.6, 13.2],
            "total_assets": [240.0, 245.0, 250.0], "total_equity": [120.0, 84.0, 82.5]}
COLUMNS = ["net_margin", "asset_turnover", "equity_multiplier", "roe"]


def table(s, frame):
    result = s.call("dupont", frame)
    if not isinstance(result, pd.DataFrame) or list(result.columns) != COLUMNS:
        raise CheckFailed(f"`dupont(accounts)` should return a DataFrame with the columns {COLUMNS}; it returned {short(result)}.")
    return result


@check("The four columns for each year, oldest first", concept="fin.roe_dupont",
       feedback="Each factor is one division of two columns; the equity multiplier is assets over equity.")
def values(s):
    result = table(s, pd.DataFrame(ACCOUNTS))
    expect.equal([int(y) for y in result.index], [2023, 2024, 2025], what="list(dupont(accounts).index)")
    expect.seq_close(list(result["equity_multiplier"]), [2.0, 245 / 84, 250 / 82.5], tol=1e-9, what='dupont(accounts)["equity_multiplier"]')
    expect.seq_close(list(result["net_margin"]), [0.08, 12.6 / 153, 13.2 / 156], tol=1e-9, what='dupont(accounts)["net_margin"]')
    expect.seq_close(list(result["roe"]), [0.10, 0.15, 0.16], tol=1e-9, what='dupont(accounts)["roe"]')


@check("The factors multiply back to ROE", category="numerical", concept="fin.roe_dupont",
       feedback="Use the same year-end assets and equity in the factors as in ROE, so that the product is exact.")
def product(s):
    result = table(s, pd.DataFrame(ACCOUNTS))
    product = result["net_margin"] * result["asset_turnover"] * result["equity_multiplier"]
    expect.seq_close(list(product), list(result["roe"]), tol=1e-12, what="net_margin x asset_turnover x equity_multiplier")


@check("Rows in any order", category="edge", concept="fin.roe_dupont",
       feedback="Sort by fiscal year before setting it as the index.")
def shuffled(s):
    result = table(s, pd.DataFrame(ACCOUNTS).iloc[[2, 0, 1]])
    expect.equal([int(y) for y in result.index], [2023, 2024, 2025], what="list(dupont(shuffled accounts).index)")
    expect.seq_close(list(result["roe"]), [0.10, 0.15, 0.16], tol=1e-9, what="dupont(shuffled accounts)[\"roe\"]")
