"""Build the v1 finance datasets: company statements, interest rates, macro, commodities, funds and bonds.

    backend/sandbox/.venv/bin/python content/datasets/generators/build_finance.py

This generator extends ``build_market.py`` and never changes a byte it wrote. It reads the frozen
``v1/universe.csv`` and ``v1/market/`` files and writes a new folder, ``v1/finance/``:

    income_statement.csv    FY2021 to FY2025, every line, for the 60 companies
    balance_sheet.csv       year ends FY2020 to FY2025 (FY2020 is the opening balance sheet)
    cash_flow.csv           FY2021 to FY2025, indirect method
    yield_curves.csv        daily government yield curves for USD, GBP, EUR and ZAR
    policy_rates.csv        every central-bank decision in the period, changed or not
    macro_monthly.csv       consumer prices, inflation and unemployment, January 2021 to October 2026
    gdp_quarterly.csv       real GDP growth by quarter
    commodities.csv         daily gold and Brent crude prices in USD
    funds.csv, fund_prices.csv   six collective investment funds and their daily prices
    bonds.csv               government and corporate bonds with clean prices on 2026-10-30
    manifest.json           columns, units, conventions, identities and the planted stories

How the numbers are made:

* Statements. ``fundamentals.csv`` was built from a structural model: revenue, an EBITDA margin,
  depreciation, interest on year-end debt, tax, capital expenditure, working capital and an equity
  account moved by profit, dividends and net buy-backs. This file replays that model draw for draw
  (and asserts that it reproduces every published number), keeps the parts it computed along the way,
  and lays them out as three statements. Every published fundamentals figure appears unchanged, and
  the accounting identities hold to the cent of a million (asserted below).
* Earnings quality. A few companies carry a deliberate story (receivables outgrowing revenue, a
  one-off gain, capitalised development, stretched suppliers, an inventory build). They are listed in
  the manifest. Brightwater Software (BWS) carries the fullest one.
* Rates. Each currency's central bank meets on a fixed calendar and moves in steps of 25 basis points.
  Yields are forward-looking: a tenor's yield is the average policy rate the market will actually see
  over that horizon (then a neutral rate), plus a term premium, plus a persistent level factor that
  falls in bear and high-volatility regimes for USD, GBP and EUR (a flight to quality) and rises for
  ZAR (a risk premium). Regimes come from ``v1/market/regimes.csv``.
* Commodities and funds load on the same market factor as the share prices (the log return of
  ``v1/market/index.csv``), with their own Student-t noise.

The generator is seeded and deterministic: the same seed gives byte-identical files.
"""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

import build_market as bm

SEED = bm.SEED
V1_DIR = bm.V1_DIR
MARKET_DIR = V1_DIR / "market"
OUT_DIR = V1_DIR / "finance"
FISCAL_YEARS = bm.FISCAL_YEARS
TRADING_DAYS = bm.TRADING_DAYS

# Streams of their own, numbered after build_market's, so this build never disturbs that one.
STREAMS = {"statements": 21, "opening": 22, "rates": 23, "macro": 24, "commodities": 25, "funds": 26, "bonds": 27}


def stream(name: str, *extra: int) -> np.random.Generator:
    return np.random.default_rng([SEED, STREAMS[name], *extra])


def r2(value: float) -> float:
    """Round to the cent of a million (two decimal places), returning a plain float with no -0.0."""
    out = round(float(value) + 0.0, 2)
    return 0.0 if out == 0 else out


# --------------------------------------------------------------------------------------
# 1. Replay the fundamentals model and keep its parts
# --------------------------------------------------------------------------------------


def fundamentals_with_parts(universe: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """``build_market.build_fundamentals``, line for line and draw for draw, recording what it computed.

    Returns the same table (asserted equal to the frozen file by the caller) and, per ticker, the
    company constants and the per-year components the statements are built from.
    """
    sector_table = bm.SECTOR_FUNDAMENTALS
    rng = bm.stream("fundamentals")
    rows = []
    parts: dict[str, dict] = {}
    for u in universe.itertuples():
        sector = sector_table[u.sector]
        story = bm.LOSS_STORIES.get(u.ticker)
        financial = u.sector == "Financials"

        shares = {2025: round(u.market_cap_m / u.price, 4)}
        income = {2025: round(u.eps * shares[2025], 2)}
        equity = {2025: round(income[2025] / u.roe, 2)}
        dps = {2025: round(u.dividend_yield * u.price, 4)}
        leverage = {2025: u.debt_to_equity}

        tax = float(rng.uniform(0.05, 0.15) if u.sector == "Real Estate" else rng.uniform(0.21, 0.28))
        interest_rate = float((0.010 if financial else rng.uniform(0.040, 0.060)) + (0.010 if u.currency == "ZAR" and not financial else 0.0))
        da_rate = sector["da"] * math.exp(0.15 * rng.normal())
        capex_multiple = sector["capex"] * math.exp(0.10 * rng.normal())
        other_rate = sector["other"] * math.exp(0.15 * rng.normal())
        other_multiple = float(rng.uniform(*bm.FINANCIAL_LIABILITIES[u.ticker])) if financial else 0.0
        nwc_rate = sector["nwc"] * math.exp(0.20 * rng.normal())
        own_growth = 0.025 * rng.normal()
        cash_conversion = float(rng.uniform(0.75, 1.10))
        quality = (abs(u.roe) / sector["roe"]) ** 0.25
        ebitda_margin = sector["ebitda"] * quality * math.exp(0.10 * float(np.clip(rng.normal(), -2.0, 2.0)))
        ebitda_margin = max(ebitda_margin, da_rate + 0.04)

        growth = {}
        for i, year in enumerate(FISCAL_YEARS):
            noise = 0.03 * rng.normal()
            if story:
                growth[year] = story["growth"][i] + 0.3 * noise
            else:
                cycle = sector["cyc"] * bm.MACRO_CYCLE[year] + sector["commodity"] * (bm.COMMODITY_CYCLE[year] - bm.COMMODITY_CYCLE[year - 1])
                growth[year] = sector["growth"] + own_growth + cycle + noise

        if story:
            revenue = {2025: u.market_cap_m / story["ps"]}
        else:
            pre_tax = income[2025] / (1.0 - tax)
            revenue = {2025: (pre_tax + interest_rate * leverage[2025] * equity[2025]) / (ebitda_margin - da_rate)}
        for year in reversed(FISCAL_YEARS):
            revenue[year - 1] = revenue[year] / (1.0 + growth[year])

        buybacks: dict[int, float] = {}
        caps: dict[int, float] = {}
        wander = 0.0
        for year in reversed(FISCAL_YEARS[1:]):
            previous = year - 1
            dividends = dps[year] * shares[year]
            cap = u.market_cap_m * equity[year] / equity[2025]
            wanted = equity[year] / (1.0 + float(np.clip(growth[year] + 0.015 * rng.normal(), -0.03, 0.20)))
            without = equity[year] - income[year] + dividends
            buyback = float(np.clip(wanted - without, (-0.12 if story and story["issuer"] else -0.03) * cap, 0.06 * cap))
            buybacks[year] = buyback
            caps[year] = cap
            equity[previous] = without + buyback
            shares[previous] = round(shares[year] / (1.0 - buyback / cap), 4)
            leverage[previous] = leverage[year] * math.exp(0.08 * rng.normal()) * (0.93 if story else 1.0)
            if story:
                income[previous] = story["margin"][FISCAL_YEARS.index(previous)] * math.exp(0.05 * rng.normal()) * revenue[previous]
            else:
                wander += (0.03 if financial else 0.04) * rng.normal()
                boom = 1.0 + 1.1 * sector["commodity"] * (bm.COMMODITY_CYCLE[previous] - bm.COMMODITY_CYCLE[2025])
                interest = interest_rate * leverage[previous] * equity[previous]
                margin = max(ebitda_margin * boom * math.exp(wander), da_rate + interest / revenue[previous] + 0.01)
                income[previous] = ((margin - da_rate) * revenue[previous] - interest) * (1.0 - tax)
            earnings_per_share = income[previous] / shares[previous]
            if story:
                dps[previous] = round(max(0.0, story["payout"] * earnings_per_share), 4)
            elif dps[2025] > 0:
                payout_growth = float(np.clip(growth[year] + 0.02 * rng.normal(), 0.0, 0.12))
                covered = float(rng.uniform(0.90, 1.15)) * earnings_per_share
                dps[previous] = round(max(0.0, min(dps[year] / (1.0 + payout_growth), covered)), 4)
            else:
                dps[previous] = 0.0

        years: dict[int, dict] = {}
        for year in FISCAL_YEARS:
            debt = leverage[year] * equity[year]
            other = other_multiple * equity[year] if financial else other_rate * revenue[year] * math.exp(0.05 * rng.normal())
            da = da_rate * revenue[year]
            impairment = story["impairment"] * -income[year] if story and year == 2025 else 0.0
            pre_tax = income[year] / (1.0 - tax) if income[year] > 0 else income[year]
            ebitda = pre_tax + impairment + interest_rate * debt + da
            capex = da * capex_multiple * (1.0 + 1.5 * max(growth[year], -0.10)) * math.exp(0.10 * rng.normal())
            working_capital = nwc_rate * (revenue[year] - revenue[year - 1])
            if financial:
                free_cash_flow = income[year] * cash_conversion * math.exp(0.08 * rng.normal())
            else:
                free_cash_flow = income[year] + da + impairment - capex - working_capital
            equity_m = round(equity[year], 2)
            debt_m = round(debt, 2)
            rows.append(
                dict(
                    ticker=u.ticker,
                    fiscal_year=year,
                    revenue_m=round(revenue[year], 2),
                    ebitda_m=round(ebitda, 2),
                    net_income_m=round(income[year], 2),
                    total_assets_m=round(equity_m + debt_m + round(other, 2), 2),
                    total_equity_m=equity_m,
                    total_debt_m=debt_m,
                    free_cash_flow_m=round(free_cash_flow, 2),
                    shares_m=shares[year],
                    dividend_per_share=dps[year],
                )
            )
            years[year] = dict(
                revenue=revenue[year], da=da, impairment=impairment, interest=interest_rate * debt, pre_tax=pre_tax,
                income=income[year], capex=capex, working_capital=working_capital, fcf=free_cash_flow,
                buyback=buybacks.get(year), cap=caps.get(year), growth=growth[year],
            )
        parts[u.ticker] = dict(
            sector=u.sector, currency=u.currency, financial=financial, story=bool(story),
            issuer=bool(story and story["issuer"]), tax=tax, interest_rate=interest_rate, da_rate=da_rate,
            nwc_rate=nwc_rate, ebitda_margin=ebitda_margin, revenue_2020=revenue[2020], years=years,
        )
    return pd.DataFrame(rows), parts


# --------------------------------------------------------------------------------------
# 2. The statements
# --------------------------------------------------------------------------------------

# Sector templates. Gross margin; receivable days (on revenue) and inventory days (on cost of sales);
# a cash target as a share of revenue; and how the rest of the long-term assets divide between property,
# plant and equipment, intangible assets (with goodwill) and other non-current assets.
SECTOR_STATEMENTS = {
    "Technology": dict(gm=0.68, rec=60, inv=10, cash=0.22, ppe=0.30, intang=0.40),
    "Healthcare": dict(gm=0.62, rec=65, inv=95, cash=0.14, ppe=0.35, intang=0.40),
    "Financials": dict(gm=None, rec=0, inv=0, cash=None, ppe=0.01, intang=0.01),
    "Consumer Staples": dict(gm=0.36, rec=28, inv=45, cash=0.06, ppe=0.50, intang=0.30),
    "Consumer Discretionary": dict(gm=0.42, rec=20, inv=70, cash=0.08, ppe=0.50, intang=0.20),
    "Industrials": dict(gm=0.30, rec=72, inv=80, cash=0.08, ppe=0.55, intang=0.25),
    "Energy": dict(gm=0.36, rec=40, inv=30, cash=0.08, ppe=0.80, intang=0.05),
    "Materials": dict(gm=0.32, rec=50, inv=70, cash=0.08, ppe=0.75, intang=0.08),
    "Utilities": dict(gm=0.50, rec=45, inv=20, cash=0.04, ppe=0.88, intang=0.05),
    "Real Estate": dict(gm=0.80, rec=15, inv=0, cash=0.05, ppe=0.92, intang=0.01),
}

# The planted stories (the manifest repeats them for authors). Days are per fiscal year, FY2020 first.
STORIES = {
    "BWS": dict(
        receivable_days=[58, 59, 62, 67, 74, 83],
        capitalised_development=[4.2, 5.6, 7.4, 9.8, 12.0],  # FY2021..FY2025, millions, inside investment
        gain={2025: dict(amount=6.60, proceeds=10.90, what="sale of the Ledgerline payroll product line")},
        intangible_share=[0.40, 0.42, 0.45, 0.49, 0.54, 0.58],
        summary=(
            "Receivables outgrow revenue (DSO 58 days at the end of FY2020, 59 in FY2021, 83 in FY2025) while payables stretch to hold working capital "
            "level; development spending is capitalised at a rising rate (4.2m to 12.0m a year), which keeps "
            "it out of EBITDA; FY2025 EBITDA includes a 6.60m one-off gain on the sale of the Ledgerline "
            "payroll product line (proceeds 10.90m in investing cash flow). Underlying EBITDA, before the gain "
            "and with development expensed, grows more slowly than revenue in FY2025."
        ),
    ),
    "TMH": dict(
        inventory_days=[64, 63, 66, 71, 84, 103],
        summary="Inventory builds far faster than sales (DIO 64 days at the end of FY2020, 63 in FY2021, 103 in FY2025); suppliers, not cash, fund it.",
    ),
}
NON_CASH_STORIES = {
    "SBT": "FY2025 impairment of 2,177.51m turns a cash-generative year into a reported loss.",
    "HXR": "FY2025 impairment of 520.49m on top of falling revenue; most of the loss is not cash.",
}


def cents(value: float) -> int:
    return int(round(float(value) * 100))


def opening_year(fund: pd.DataFrame, parts: dict, universe: pd.DataFrame) -> dict[str, dict]:
    """FY2020, one year further back than fundamentals.csv, by the same rules: the opening balance sheet."""
    rng = stream("opening")
    out = {}
    u_by = universe.set_index("ticker")
    for ticker, p in parts.items():
        f = fund[fund["ticker"] == ticker].set_index("fiscal_year")
        u = u_by.loc[ticker]
        first = f.loc[2021]
        growth = p["years"][2021]["growth"]
        story = bm.LOSS_STORIES.get(ticker)
        cap = u["market_cap_m"] * first["total_equity_m"] / f.loc[2025, "total_equity_m"]
        wanted = first["total_equity_m"] / (1.0 + float(np.clip(growth + 0.015 * rng.normal(), -0.03, 0.20)))
        without = first["total_equity_m"] - first["net_income_m"] + first["dividend_per_share"] * first["shares_m"]
        buyback = float(np.clip(wanted - without, (-0.12 if p["issuer"] else -0.03) * cap, 0.06 * cap))
        equity = without + buyback
        shares = round(first["shares_m"] / (1.0 - buyback / cap), 4)
        leverage = first["total_debt_m"] / first["total_equity_m"] * math.exp(0.08 * rng.normal()) * (0.93 if story else 1.0)
        revenue = p["revenue_2020"]
        income = first["net_income_m"] / (1.0 + growth) * math.exp(0.05 * rng.normal())
        eps = income / shares
        if story:
            dps = round(max(0.0, story["payout"] * eps), 4)
        elif first["dividend_per_share"] > 0:
            dps = round(max(0.0, min(first["dividend_per_share"] / (1.0 + max(growth, 0.0) * 0.5), 1.05 * eps)), 4)
        else:
            dps = 0.0
        other_2021 = first["total_assets_m"] - first["total_equity_m"] - first["total_debt_m"]
        if p["financial"]:
            other = other_2021 / first["total_equity_m"] * equity
        else:
            other = other_2021 / first["revenue_m"] * revenue
        out[ticker] = dict(
            revenue=revenue, equity=round(equity, 2), debt=round(leverage * equity, 2), shares=shares, dps=dps,
            other=round(other, 2), net_income_estimate=income,
        )
        out[ticker]["total_assets"] = round(out[ticker]["equity"] + out[ticker]["debt"] + out[ticker]["other"], 2)
    return out


def build_statements(fund: pd.DataFrame, parts: dict, opening: dict) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Income statement, balance sheet and cash flow statement, all in integer cents of a million."""
    income_rows, balance_rows, cash_rows = [], [], []
    for index, (ticker, p) in enumerate(sorted(parts.items())):
        rng = stream("statements", index)
        template = SECTOR_STATEMENTS[p["sector"]]
        story = STORIES.get(ticker, {})
        financial = p["financial"]
        f = fund[fund["ticker"] == ticker].set_index("fiscal_year")
        o = opening[ticker]
        years = [2020, *FISCAL_YEARS]

        # Published values (cents), with FY2020 from the opening year.
        revenue = {2020: cents(o["revenue"]), **{y: cents(f.loc[y, "revenue_m"]) for y in FISCAL_YEARS}}
        equity = {2020: cents(o["equity"]), **{y: cents(f.loc[y, "total_equity_m"]) for y in FISCAL_YEARS}}
        debt = {2020: cents(o["debt"]), **{y: cents(f.loc[y, "total_debt_m"]) for y in FISCAL_YEARS}}
        assets = {2020: cents(o["total_assets"]), **{y: cents(f.loc[y, "total_assets_m"]) for y in FISCAL_YEARS}}
        shares = {2020: o["shares"], **{y: float(f.loc[y, "shares_m"]) for y in FISCAL_YEARS}}
        dps = {2020: o["dps"], **{y: float(f.loc[y, "dividend_per_share"]) for y in FISCAL_YEARS}}
        ebitda = {y: cents(f.loc[y, "ebitda_m"]) for y in FISCAL_YEARS}
        net_income = {y: cents(f.loc[y, "net_income_m"]) for y in FISCAL_YEARS}
        fcf = {y: cents(f.loc[y, "free_cash_flow_m"]) for y in FISCAL_YEARS}

        # Company constants.
        if financial:
            gross_margin = None
        else:
            highest = max(f.loc[y, "ebitda_m"] / f.loc[y, "revenue_m"] for y in FISCAL_YEARS)
            gross_margin = max(template["gm"] * math.exp(0.08 * rng.normal()), highest + 0.08 + 0.04 * rng.random())
            gross_margin = min(gross_margin, 0.92)
        cogs_ratio = 0.0 if financial else 1.0 - gross_margin
        rec_days = template["rec"] * math.exp(0.15 * rng.normal())
        inv_days = template["inv"] * math.exp(0.15 * rng.normal())
        short_share = float(rng.uniform(0.08, 0.25))
        cash_share = float(rng.uniform(0.04, 0.08)) if financial else template["cash"] * math.exp(0.25 * rng.normal())
        ppe_share = float(np.clip(template["ppe"] * math.exp(0.10 * rng.normal()), 0.0, 0.95))
        intang_share = float(np.clip(template["intang"] * math.exp(0.15 * rng.normal()), 0.0, 0.95 - ppe_share))
        oca_rate = 0.0 if financial else float(rng.uniform(0.01, 0.03))
        ocl_share = float(rng.uniform(0.30, 0.50))
        capital_share = float(rng.uniform(0.10, 0.40))

        # Working capital. Payables close the gap between receivables plus inventory and the working
        # capital the fundamentals model assumed (nwc_rate x revenue), so cash flow is unchanged by stories.
        receivables, inventory, payables = {}, {}, {}
        for i, y in enumerate(years):
            r_days = story.get("receivable_days", [rec_days] * 6)[i]
            i_days = story.get("inventory_days", [inv_days] * 6)[i]
            receivables[y] = 0 if financial else cents(r_days / 365 * revenue[y] / 100)
            inventory[y] = 0 if financial else cents(i_days / 365 * cogs_ratio * revenue[y] / 100)
        # Dividends are recognised when declared, early in the following year, and paid then (IAS 10): the
        # dividend for FY t is paid and leaves retained earnings in FY t+1. No dividend liability at a year end.
        dividends_declared = {y: cents(dps[y] * shares[y]) for y in years}
        if financial:
            payables = {y: 0 for y in years}
        else:
            # Liabilities other than debt are fixed by the fundamentals (assets - equity - debt). Where trade
            # payables would not fit inside them, the company runs leaner receivables and inventory instead.
            working_target = {y: cents(p["nwc_rate"] * revenue[y] / 100) for y in years}
            room = {y: assets[y] - equity[y] - debt[y] for y in years}
            scale = min(
                [1.0]
                + [(0.7 * room[y] + working_target[y]) / max(receivables[y] + inventory[y], 1) for y in years]
            )
            floor = max(working_target[y] / max(receivables[y] + inventory[y], 1) for y in years)
            assert not story or scale >= 1.0, f"{ticker}: a story company cannot be rescaled ({scale:.3f})"
            scale = max(scale, floor)
            for y in years:
                receivables[y] = int(receivables[y] * scale)
                inventory[y] = int(inventory[y] * scale)
            k = min(0, min(receivables[y] + inventory[y] - working_target[y] for y in years))
            for y in years:
                payables[y] = receivables[y] + inventory[y] - working_target[y] - k
        nwc = {y: receivables[y] + inventory[y] - payables[y] for y in years}

        # Income statement lines.
        gains = {y: cents(story.get("gain", {}).get(y, {}).get("amount", 0.0)) for y in FISCAL_YEARS}
        proceeds = {y: cents(story.get("gain", {}).get(y, {}).get("proceeds", 0.0)) for y in FISCAL_YEARS}
        cogs = {y: 0 if financial else cents(cogs_ratio * revenue[y] / 100) for y in FISCAL_YEARS}
        da = {y: cents(p["years"][y]["da"]) for y in FISCAL_YEARS}
        impairment = {y: cents(p["years"][y]["impairment"]) for y in FISCAL_YEARS}
        interest = {}
        for y in FISCAL_YEARS:
            if net_income[y] < 0:  # no tax on a loss: interest absorbs the rounding instead
                interest[y] = ebitda[y] - da[y] - impairment[y] - net_income[y]
            else:
                interest[y] = cents(p["years"][y]["interest"])

        # Equity: retained earnings move by profit, dividends declared and buy-backs; share capital by issues.
        dividends_paid = {y: dividends_declared[y - 1] for y in FISCAL_YEARS}
        net_buyback = {y: equity[y - 1] - equity[y] + net_income[y] - dividends_paid[y] for y in FISCAL_YEARS}
        capital = {2020: cents(capital_share * equity[2020] / 100) if equity[2020] > 0 else 0}
        retained = {2020: equity[2020] - capital[2020]}
        for y in FISCAL_YEARS:
            capital[y] = capital[y - 1] + max(-net_buyback[y], 0)
            retained[y] = retained[y - 1] + net_income[y] - dividends_paid[y] - max(net_buyback[y], 0)

        # Cash flow and cash.
        development = {y: cents(v) for y, v in zip(FISCAL_YEARS, story.get("capitalised_development", [0.0] * 5))}
        lo, hi = 0.4, 2.5
        cash = {2020: cents(cash_share * (assets[2020] if financial else revenue[2020]) / 100)}
        flows = {}
        for y in FISCAL_YEARS:
            other_non_cash = -gains[y]
            working = -(nwc[y] - nwc[y - 1])
            if financial:
                # Financials: free cash flow is not structural in the model; operating cash closes to it.
                investment = cents(p["years"][y]["capex"])
                cfo = fcf[y] + investment
                other_non_cash = cfo - net_income[y] - da[y] - impairment[y] - working
            cfo = net_income[y] + da[y] + impairment[y] + other_non_cash + working
            total_investment = cfo - fcf[y]
            capex = -(total_investment - development[y])
            debt_flow = debt[y] - debt[y - 1]
            share_flow = -net_buyback[y]
            before = cash[y - 1] + cfo + capex - development[y] + proceeds[y] + debt_flow + share_flow - dividends_paid[y]
            target = cash_share * (assets[y] if financial else revenue[y])
            acquisitions, disposals = 0, 0
            if story:  # the stories stay legible: no steering of cash for these companies
                pass
            elif before > hi * target:  # surplus cash goes on bolt-on acquisitions, back to 1.5 times the target
                acquisitions = -int(before - 1.5 * target)
            elif before < lo * target:  # a shortfall is met by selling investments, up to 0.8 times the target
                disposals = int(0.8 * target - before)
            disposals += proceeds[y]
            cfi = capex - development[y] + acquisitions + disposals
            cff = debt_flow + share_flow - dividends_paid[y]
            cash[y] = cash[y - 1] + cfo + cfi + cff
            flows[y] = dict(
                other_non_cash=other_non_cash, working=working, cfo=cfo, capex=capex, development=-development[y],
                acquisitions=acquisitions, disposals=disposals, cfi=cfi, debt_flow=debt_flow, share_flow=share_flow,
                dividends_paid=-dividends_paid[y], cff=cff,
            )

        # Balance sheet: the rest of the assets and liabilities.
        for i, y in enumerate(years):
            current_other = cents(oca_rate * revenue[y] / 100)
            remaining = assets[y] - cash[y] - receivables[y] - inventory[y] - current_other
            i_share = story.get("intangible_share", [intang_share] * 6)[i]
            ppe = int(remaining * ppe_share)
            intangible = int(remaining * min(i_share, 0.97 - ppe_share))
            other_assets = remaining - ppe - intangible
            short_debt = int(debt[y] * short_share)
            liabilities = assets[y] - equity[y]
            other_liab = liabilities - debt[y] - payables[y]
            other_current_liab = int(other_liab * (0.10 if financial else ocl_share))
            other_noncurrent_liab = other_liab - other_current_liab
            balance_rows.append(
                dict(
                    ticker=ticker, fiscal_year=y, currency=p["currency"],
                    cash_m=cash[y], receivables_m=receivables[y], inventory_m=inventory[y],
                    other_current_assets_m=current_other,
                    total_current_assets_m=cash[y] + receivables[y] + inventory[y] + current_other,
                    property_plant_equipment_m=ppe, intangible_assets_m=intangible, other_non_current_assets_m=other_assets,
                    total_assets_m=assets[y],
                    payables_m=payables[y], short_term_debt_m=short_debt,
                    other_current_liabilities_m=other_current_liab,
                    total_current_liabilities_m=payables[y] + short_debt + other_current_liab,
                    long_term_debt_m=debt[y] - short_debt, other_non_current_liabilities_m=other_noncurrent_liab,
                    total_liabilities_m=liabilities,
                    share_capital_m=capital[y], retained_earnings_m=retained[y], total_equity_m=equity[y],
                    total_liabilities_and_equity_m=liabilities + equity[y], shares_year_end_m=shares[y],
                )
            )
        for y in FISCAL_YEARS:
            gross = revenue[y] - cogs[y]
            opex = gross - ebitda[y] + gains[y]
            operating_profit = ebitda[y] - da[y] - impairment[y]
            pre_tax = operating_profit - interest[y]
            weighted = round((shares[y - 1] + shares[y]) / 2, 4)
            income_rows.append(
                dict(
                    ticker=ticker, fiscal_year=y, currency=p["currency"],
                    revenue_m=revenue[y], cost_of_sales_m=cogs[y], gross_profit_m=gross,
                    operating_expenses_m=opex, other_operating_income_m=gains[y], ebitda_m=ebitda[y],
                    depreciation_amortisation_m=da[y], impairment_m=impairment[y], operating_profit_m=operating_profit,
                    interest_expense_m=interest[y], pre_tax_income_m=pre_tax, tax_expense_m=pre_tax - net_income[y],
                    net_income_m=net_income[y], shares_weighted_m=weighted,
                    eps_basic=round(net_income[y] / 100 / weighted, 2), dividend_per_share=dps[y],
                )
            )
            fl = flows[y]
            cash_rows.append(
                dict(
                    ticker=ticker, fiscal_year=y, currency=p["currency"],
                    net_income_m=net_income[y], depreciation_amortisation_m=da[y], impairment_m=impairment[y],
                    other_non_cash_m=fl["other_non_cash"], change_in_working_capital_m=fl["working"],
                    cash_from_operations_m=fl["cfo"], capital_expenditure_m=fl["capex"],
                    capitalised_development_m=fl["development"], acquisitions_m=fl["acquisitions"],
                    disposals_m=fl["disposals"], cash_from_investing_m=fl["cfi"],
                    net_borrowing_m=fl["debt_flow"], shares_issued_repurchased_m=fl["share_flow"],
                    dividends_paid_m=fl["dividends_paid"], cash_from_financing_m=fl["cff"],
                    net_change_in_cash_m=fl["cfo"] + fl["cfi"] + fl["cff"], cash_start_m=cash[y - 1], cash_end_m=cash[y],
                    free_cash_flow_m=fcf[y],
                )
            )
    return pd.DataFrame(income_rows), pd.DataFrame(balance_rows), pd.DataFrame(cash_rows)


def verify_statements(inc: pd.DataFrame, bal: pd.DataFrame, cf: pd.DataFrame, fund: pd.DataFrame) -> dict:
    """Every identity a lesson may rely on, exactly, in integer cents of a million."""
    i = inc.set_index(["ticker", "fiscal_year"])
    b = bal.set_index(["ticker", "fiscal_year"])
    c = cf.set_index(["ticker", "fiscal_year"])
    f = fund.set_index(["ticker", "fiscal_year"])
    years = i.index
    eq = lambda left, right, what: np.testing.assert_array_equal(np.asarray(left), np.asarray(right), err_msg=what)

    # Income statement.
    eq(i.gross_profit_m, i.revenue_m - i.cost_of_sales_m, "gross profit")
    eq(i.ebitda_m, i.gross_profit_m - i.operating_expenses_m + i.other_operating_income_m, "EBITDA")
    eq(i.operating_profit_m, i.ebitda_m - i.depreciation_amortisation_m - i.impairment_m, "operating profit")
    eq(i.pre_tax_income_m, i.operating_profit_m - i.interest_expense_m, "pre-tax income")
    eq(i.net_income_m, i.pre_tax_income_m - i.tax_expense_m, "net income")
    assert (i.tax_expense_m >= 0).all() and (i.loc[i.pre_tax_income_m <= 0, "tax_expense_m"] == 0).all()
    assert (i.operating_expenses_m > 0).all() and (i.cost_of_sales_m >= 0).all()
    assert (i.interest_expense_m >= 0).all()

    # Balance sheet.
    eq(b.total_current_assets_m, b.cash_m + b.receivables_m + b.inventory_m + b.other_current_assets_m, "current assets")
    eq(b.total_assets_m, b.total_current_assets_m + b.property_plant_equipment_m + b.intangible_assets_m + b.other_non_current_assets_m, "total assets")
    eq(b.total_current_liabilities_m, b.payables_m + b.short_term_debt_m + b.other_current_liabilities_m, "current liabilities")
    eq(b.total_liabilities_m, b.total_current_liabilities_m + b.long_term_debt_m + b.other_non_current_liabilities_m, "total liabilities")
    eq(b.total_equity_m, b.share_capital_m + b.retained_earnings_m, "equity")
    eq(b.total_liabilities_and_equity_m, b.total_liabilities_m + b.total_equity_m, "liabilities and equity")
    eq(b.total_assets_m, b.total_liabilities_and_equity_m, "the balance sheet balances")
    money = [col for col in b.columns if col.endswith("_m") and col not in ("retained_earnings_m", "shares_year_end_m")]
    assert (b[money] >= 0).all().all(), b[money].min()[b[money].min() < 0]

    # Cash flow statement and its ties to the other two.
    eq(c.cash_from_operations_m, c.net_income_m + c.depreciation_amortisation_m + c.impairment_m + c.other_non_cash_m + c.change_in_working_capital_m, "CFO")
    eq(c.cash_from_investing_m, c.capital_expenditure_m + c.capitalised_development_m + c.acquisitions_m + c.disposals_m, "CFI")
    eq(c.cash_from_financing_m, c.net_borrowing_m + c.shares_issued_repurchased_m + c.dividends_paid_m, "CFF")
    eq(c.net_change_in_cash_m, c.cash_from_operations_m + c.cash_from_investing_m + c.cash_from_financing_m, "net change")
    eq(c.cash_end_m, c.cash_start_m + c.net_change_in_cash_m, "cash roll")
    eq(c.free_cash_flow_m, c.cash_from_operations_m + c.capital_expenditure_m + c.capitalised_development_m, "FCF")
    eq(c.cash_end_m, b.loc[years, "cash_m"], "closing cash is the balance-sheet cash")
    previous = pd.MultiIndex.from_tuples([(t, y - 1) for t, y in years])
    eq(c.cash_start_m, b.loc[previous, "cash_m"], "opening cash is last year's balance-sheet cash")
    eq(c.net_income_m, i.net_income_m, "net income")
    eq(c.depreciation_amortisation_m, i.depreciation_amortisation_m, "D&A")
    working = lambda idx: (b.loc[idx, "receivables_m"] + b.loc[idx, "inventory_m"] - b.loc[idx, "payables_m"]).to_numpy()
    eq(c.change_in_working_capital_m, -(working(years) - working(previous)), "working capital")
    debt = lambda idx: (b.loc[idx, "short_term_debt_m"] + b.loc[idx, "long_term_debt_m"]).to_numpy()
    eq(c.net_borrowing_m, debt(years) - debt(previous), "net borrowing")
    paid = (b.loc[previous, "shares_year_end_m"].to_numpy() * i.dividend_per_share.groupby(level=0).shift(1).fillna(0).to_numpy())
    assert (c.capital_expenditure_m <= 0).all() and (c.capitalised_development_m <= 0).all() and (c.dividends_paid_m <= 0).all()
    assert (c.acquisitions_m <= 0).all() and (c.disposals_m >= 0).all()
    later = [y > 2021 for _, y in years]
    assert np.abs(-c.dividends_paid_m.to_numpy()[later] - np.round(paid[later] * 100)).max() <= 1, "dividends paid"
    retained = b.retained_earnings_m.to_numpy()
    roll = b.loc[previous, "retained_earnings_m"].to_numpy() + c.net_income_m.to_numpy() + c.dividends_paid_m.to_numpy() + np.minimum(c.shares_issued_repurchased_m.to_numpy(), 0)
    eq(b.loc[years, "retained_earnings_m"], roll, "retained earnings roll forward")
    capital = b.loc[previous, "share_capital_m"].to_numpy() + np.maximum(c.shares_issued_repurchased_m.to_numpy(), 0)
    eq(b.loc[years, "share_capital_m"], capital, "share capital roll forward")

    # Every published fundamentals figure, unchanged.
    to_cents = lambda s: np.round(s.to_numpy() * 100).astype(np.int64)
    eq(i.revenue_m, to_cents(f.loc[years, "revenue_m"]), "revenue ties")
    eq(i.ebitda_m, to_cents(f.loc[years, "ebitda_m"]), "EBITDA ties")
    eq(i.net_income_m, to_cents(f.loc[years, "net_income_m"]), "net income ties")
    eq(b.loc[years, "total_assets_m"], to_cents(f.loc[years, "total_assets_m"]), "assets tie")
    eq(b.loc[years, "total_equity_m"], to_cents(f.loc[years, "total_equity_m"]), "equity ties")
    eq(debt(years), to_cents(f.loc[years, "total_debt_m"]), "debt ties")
    eq(c.free_cash_flow_m, to_cents(f.loc[years, "free_cash_flow_m"]), "FCF ties")
    eq(b.loc[years, "shares_year_end_m"], f.loc[years, "shares_m"], "shares tie")
    eq(i.dividend_per_share, f.loc[years, "dividend_per_share"], "DPS ties")
    eps = (f.loc[years, "net_income_m"] / f.loc[years, "shares_m"]).round(2)

    profitable = i.pre_tax_income_m > 0
    tax_rate = (i.tax_expense_m[profitable] / i.pre_tax_income_m[profitable])
    days = lambda what, base: (b.loc[years, what].to_numpy() / base.to_numpy() * 365)
    dso = days("receivables_m", i.revenue_m)
    return dict(
        rows=dict(income_statement=len(inc), balance_sheet=len(bal), cash_flow=len(cf)),
        effective_tax_rate=dict(min=round(float(tax_rate.min()), 4), median=round(float(tax_rate.median()), 4), max=round(float(tax_rate.max()), 4)),
        receivable_days_median=round(float(np.median(dso[np.asarray(i.cost_of_sales_m) > 0])), 1),
        eps_year_end_vs_weighted_max_gap=round(float((eps - i.eps_basic).abs().max()), 2),
        acquisition_years=int((c.acquisitions_m < 0).sum()),
        disposal_years=int((c.disposals_m > 0).sum()),
        accumulated_deficits=sorted(set(b.index[b.retained_earnings_m < 0].get_level_values(0))),
    )


# --------------------------------------------------------------------------------------
# 3. Interest rates
# --------------------------------------------------------------------------------------

CURRENCIES = ["USD", "GBP", "EUR", "ZAR"]
TENORS = {"3M": 0.25, "6M": 0.5, "1Y": 1.0, "2Y": 2.0, "5Y": 5.0, "10Y": 10.0, "30Y": 30.0}
# Policy rate at the start and end of the period, meetings a year (spacing in business days, first
# meeting offset), the neutral rate the market expects in the long run, the term premium at long
# maturities, the level factor's daily volatility and regime drift (basis points a day), and its move in
# basis points for each 1% move in the equity index (positive: yields rise when equities rally).
RATE_MODEL = {
    "USD": dict(start=0.0525, end=0.0350, spacing=33, offset=4, neutral=0.0325, premium=0.0100, vol=4.0, flight=-0.55, equity=2.0, name="Federal funds target (upper bound)"),
    "GBP": dict(start=0.0525, end=0.0375, spacing=32, offset=21, neutral=0.0325, premium=0.0110, vol=4.5, flight=-0.50, equity=1.8, name="Bank Rate"),
    "EUR": dict(start=0.0400, end=0.0200, spacing=30, offset=13, neutral=0.0200, premium=0.0080, vol=3.5, flight=-0.45, equity=1.5, name="Deposit facility rate"),
    "ZAR": dict(start=0.0825, end=0.0675, spacing=43, offset=30, neutral=0.0650, premium=0.0280, vol=6.5, flight=0.80, equity=-2.5, name="Repo rate"),
}
DAY_COUNT = {"USD": "ACT/360", "EUR": "ACT/360", "GBP": "ACT/365", "ZAR": "ACT/365"}
COUPONS_PER_YEAR = {"USD": 2, "GBP": 2, "ZAR": 2, "EUR": 1}


def load_market_days() -> tuple[pd.DatetimeIndex, np.ndarray, np.ndarray]:
    regimes = pd.read_csv(MARKET_DIR / "regimes.csv", parse_dates=["date"])
    index = pd.read_csv(MARKET_DIR / "index.csv", parse_dates=["date"])
    assert (regimes["date"].to_numpy() == index["date"].to_numpy()).all()
    market = np.diff(np.log(index["level"].to_numpy()), prepend=np.log(index["level"].iloc[0]))
    return pd.DatetimeIndex(regimes["date"]), regimes["regime"].to_numpy(), market


def policy_paths(dates: pd.DatetimeIndex, regimes: np.ndarray) -> tuple[dict, list[dict]]:
    """Step paths for each policy rate, decided at meetings; cuts lean towards stressed markets."""
    rng = stream("rates", 1)
    paths, decisions = {}, []
    stressed = pd.Series(np.isin(regimes, ["bear", "high_volatility"]).astype(float)).rolling(25, min_periods=1).mean().to_numpy()
    for currency in CURRENCIES:
        model = RATE_MODEL[currency]
        meetings = list(range(model["offset"], len(dates) - 5, model["spacing"]))
        cuts = round((model["start"] - model["end"]) / 0.0025)
        hikes = 0
        moves = {m: 0 for m in meetings}
        if currency == "ZAR":  # one defensive hike in the first high-volatility spell, undone later
            spell = next(m for m in meetings if regimes[m] == "high_volatility" or stressed[m] > 0.5)
            moves[spell] = +1
            hikes = 1
        eligible = [m for m in meetings[2:] if moves[m] == 0]
        weights = np.array([0.4 + 2.5 * stressed[m] + 0.6 * (i / len(eligible)) for i, m in enumerate(eligible)])
        chosen = rng.choice(len(eligible), size=cuts + hikes, replace=False, p=weights / weights.sum())
        for k in chosen:
            moves[eligible[k]] = -1
        level = model["start"]
        daily = np.empty(len(dates))
        current = level
        for d in range(len(dates)):
            daily[d] = current
            if d in moves:
                change = 0.0025 * moves[d]
                current = round(current + change, 4)
                decisions.append(dict(date=dates[d].strftime("%Y-%m-%d"), currency=currency, rate=current, change_bps=int(round(change * 1e4))))
        assert abs(current - model["end"]) < 1e-9, (currency, current)
        paths[currency] = daily
    return paths, decisions


def build_yields(dates: pd.DatetimeIndex, regimes: np.ndarray, paths: dict, market: np.ndarray) -> pd.DataFrame:
    rng = stream("rates", 2)
    n = len(dates)
    rows = []
    for c_index, currency in enumerate(CURRENCIES):
        model = RATE_MODEL[currency]
        policy = paths[currency]
        # The policy rate the market will see on each future business day, then the neutral rate.
        horizon = int(30 * 261) + 1
        extended = np.concatenate([policy, np.full(horizon, model["neutral"])])
        cumulative = np.concatenate([[0.0], np.cumsum(extended)])
        level = np.zeros(n)
        shocks = bm.student_t(rng, 5, n)
        for d in range(1, n):
            regime = regimes[d]
            scale = {"bull": 1.0, "bear": 1.25, "high_volatility": 1.6, "calm": 0.7}[regime]
            drift = {"bull": 0.08, "bear": 1.0, "high_volatility": 0.7, "calm": 0.0}[regime] * model["flight"]
            # Basis points: regime drift, the response to the day's equity move (per 1%), and noise.
            level[d] = level[d - 1] * (1 - 0.004) + (drift + model["equity"] * 100 * market[d] + model["vol"] * scale * shocks[d]) / 1e4
        noise = rng.normal(0, 0.3e-4, size=(n, len(TENORS)))
        for d in range(n):
            for k, (tenor, years) in enumerate(TENORS.items()):
                span = max(1, int(round(years * 261)))
                expected = (cumulative[d + span] - cumulative[d]) / span
                term = model["premium"] * (1 - math.exp(-years / 4.0))
                loading = 1 - math.exp(-years / 2.0)
                value = expected + term + loading * level[d] + noise[d, k]
                rows.append((dates[d].strftime("%Y-%m-%d"), currency, tenor, round(value, 5)))
    return pd.DataFrame(rows, columns=["date", "currency", "tenor", "yield"])


def verify_rates(yields: pd.DataFrame, decisions: pd.DataFrame, market: np.ndarray) -> dict:
    out = {}
    wide = yields.pivot_table(index="date", columns=["currency", "tenor"], values="yield")
    assert (yields["yield"] > 0).all()
    for currency in CURRENCIES:
        ten = wide[(currency, "10Y")]
        change_bp = ten.diff().dropna() * 1e4
        corr = float(np.corrcoef(change_bp.to_numpy(), market[1:])[0, 1])
        out[currency] = dict(
            ten_year_first=round(float(ten.iloc[0]), 5), ten_year_last=round(float(ten.iloc[-1]), 5),
            ten_year_daily_change_bp_sd=round(float(change_bp.std()), 2),
            slope_10y_minus_3m_last_bp=round(float((ten.iloc[-1] - wide[(currency, "3M")].iloc[-1]) * 1e4), 1),
            corr_10y_change_with_equity=round(corr, 3),
            decisions=int((decisions["currency"] == currency).sum()),
            moves=int(((decisions["currency"] == currency) & (decisions["change_bps"] != 0)).sum()),
        )
        assert 2.0 < out[currency]["ten_year_daily_change_bp_sd"] < 12.0, out[currency]
    for currency in ["USD", "GBP", "EUR"]:
        assert out[currency]["corr_10y_change_with_equity"] > 0.05, (currency, out[currency])
    assert out["ZAR"]["corr_10y_change_with_equity"] < 0.0, out["ZAR"]
    return out


# --------------------------------------------------------------------------------------
# 4. Macro: prices, unemployment and growth
# --------------------------------------------------------------------------------------

# Knots of year-on-year inflation, unemployment and quarterly real GDP growth (year on year).
INFLATION_KNOTS = {
    "USD": {"2021-01": 0.014, "2021-12": 0.070, "2022-06": 0.090, "2022-12": 0.065, "2023-06": 0.032, "2023-12": 0.034, "2024-06": 0.030, "2024-12": 0.028, "2025-12": 0.026, "2026-10": 0.024},
    "GBP": {"2021-01": 0.007, "2021-12": 0.054, "2022-10": 0.111, "2023-03": 0.101, "2023-12": 0.040, "2024-06": 0.022, "2024-12": 0.026, "2025-06": 0.034, "2025-12": 0.030, "2026-10": 0.025},
    "EUR": {"2021-01": 0.009, "2021-12": 0.050, "2022-10": 0.106, "2023-03": 0.069, "2023-12": 0.029, "2024-06": 0.025, "2024-12": 0.024, "2025-12": 0.021, "2026-10": 0.019},
    "ZAR": {"2021-01": 0.032, "2021-12": 0.059, "2022-07": 0.078, "2022-12": 0.072, "2023-06": 0.054, "2023-12": 0.051, "2024-06": 0.051, "2024-12": 0.030, "2025-12": 0.035, "2026-10": 0.038},
}
UNEMPLOYMENT_KNOTS = {
    "USD": {"2021-01": 0.064, "2021-12": 0.039, "2023-04": 0.034, "2024-01": 0.037, "2024-08": 0.043, "2025-06": 0.041, "2026-10": 0.042},
    "GBP": {"2021-01": 0.051, "2021-12": 0.040, "2022-09": 0.035, "2023-12": 0.040, "2024-08": 0.044, "2025-06": 0.046, "2026-10": 0.045},
    "EUR": {"2021-01": 0.082, "2021-12": 0.070, "2023-06": 0.065, "2024-08": 0.064, "2025-06": 0.062, "2026-10": 0.062},
    "ZAR": {"2021-01": 0.326, "2021-09": 0.349, "2022-12": 0.327, "2023-12": 0.321, "2024-06": 0.335, "2025-06": 0.329, "2026-10": 0.318},
}
GDP_KNOTS = {
    "USD": {"2021Q1": 0.016, "2021Q2": 0.120, "2021Q4": 0.055, "2022Q4": 0.009, "2023Q4": 0.031, "2024Q1": 0.008, "2024Q4": 0.024, "2025Q4": 0.020, "2026Q3": 0.018},
    "GBP": {"2021Q1": -0.061, "2021Q2": 0.240, "2021Q4": 0.090, "2022Q4": 0.006, "2023Q4": -0.002, "2024Q1": 0.003, "2024Q4": 0.011, "2025Q4": 0.013, "2026Q3": 0.012},
    "EUR": {"2021Q1": -0.009, "2021Q2": 0.145, "2021Q4": 0.047, "2022Q4": 0.018, "2023Q4": 0.002, "2024Q1": 0.004, "2024Q4": 0.012, "2025Q4": 0.011, "2026Q3": 0.010},
    "ZAR": {"2021Q1": -0.025, "2021Q2": 0.190, "2021Q4": 0.018, "2022Q4": 0.009, "2023Q4": 0.012, "2024Q1": 0.004, "2024Q4": 0.006, "2025Q4": 0.011, "2026Q3": 0.013},
}


def interpolate_knots(knots: dict, labels: list[str]) -> np.ndarray:
    position = {label: i for i, label in enumerate(labels)}
    x = [position[k] for k in knots]
    return np.interp(np.arange(len(labels)), x, list(knots.values()))


def build_macro() -> tuple[pd.DataFrame, pd.DataFrame]:
    months = pd.period_range("2021-01", "2026-10", freq="M")
    labels = [str(m) for m in months]
    rows = []
    for c_index, currency in enumerate(CURRENCIES):
        rng = stream("macro", c_index)
        yoy_path = interpolate_knots(INFLATION_KNOTS[currency], labels)
        wobble = np.zeros(len(labels))
        for t in range(1, len(labels)):
            wobble[t] = 0.6 * wobble[t - 1] + rng.normal(0, 0.0018)
        yoy_path = yoy_path + wobble
        # A CPI whose year-on-year changes follow the path: twelve months of 2020 first, at 1.2% a year.
        cpi = list(100.0 / (1.012 ** (np.arange(12, 0, -1) / 12)))
        for t in range(len(labels)):
            cpi.append(cpi[-12] * (1 + yoy_path[t]))
        cpi = np.round(np.array(cpi[12:]) / cpi[12] * 100, 2)  # 2021-01 = 100
        unemployment = interpolate_knots(UNEMPLOYMENT_KNOTS[currency], labels) + rng.normal(0, 0.0006, len(labels))
        for t, label in enumerate(labels):
            rows.append(dict(month=label, currency=currency, cpi_index=float(cpi[t]), unemployment_rate=round(float(unemployment[t]), 4)))
    macro = pd.DataFrame(rows)
    macro["inflation_yoy"] = (macro.groupby("currency")["cpi_index"].pct_change(12)).round(4)
    macro = macro[["month", "currency", "cpi_index", "inflation_yoy", "unemployment_rate"]]

    quarters = [str(q) for q in pd.period_range("2021Q1", "2026Q3", freq="Q")]
    gdp_rows = []
    for c_index, currency in enumerate(CURRENCIES):
        rng = stream("macro", 10 + c_index)
        path = interpolate_knots(GDP_KNOTS[currency], quarters) + rng.normal(0, 0.002, len(quarters))
        for q, value in zip(quarters, path):
            gdp_rows.append(dict(quarter=q, currency=currency, real_gdp_growth_yoy=round(float(value), 4)))
    return macro, pd.DataFrame(gdp_rows)


# --------------------------------------------------------------------------------------
# 5. Commodities and funds
# --------------------------------------------------------------------------------------

COMMODITIES = {
    "gold": dict(start=1985.40, drift=0.06, vol=0.14, beta=-0.15, regime={"bear": 0.0012, "high_volatility": 0.0010}, unit="USD per troy ounce"),
    "brent": dict(start=86.53, drift=-0.04, vol=0.30, beta=0.65, regime={"bear": -0.0016, "high_volatility": -0.0012}, unit="USD per barrel"),
}


def build_commodities(dates: pd.DatetimeIndex, regimes: np.ndarray, market: np.ndarray) -> pd.DataFrame:
    rows = []
    for k, (name, model) in enumerate(COMMODITIES.items()):
        rng = stream("commodities", k)
        shocks = bm.student_t(rng, 4, len(dates)) * model["vol"] / math.sqrt(TRADING_DAYS)
        log_price = math.log(model["start"])
        for d, date in enumerate(dates):
            if d > 0:
                log_price += model["drift"] / TRADING_DAYS + model["beta"] * market[d] + model["regime"].get(regimes[d], 0.0) + shocks[d]
            rows.append(dict(date=date.strftime("%Y-%m-%d"), commodity=name, price_usd=round(math.exp(log_price), 2)))
    return pd.DataFrame(rows)


FUNDS = [
    dict(fund_id="MWEI", name="Meridian World Equity Index ETF", structure="ETF", currency="USD", benchmark="Vale & Harrow universe index (index.csv)", ongoing_charge=0.0012, dealing="on exchange, during market hours", replication="physical, full", launched="2016-03-14"),
    dict(fund_id="MWEF", name="Meridian World Equity Index Fund", structure="open-ended fund", currency="USD", benchmark="Vale & Harrow universe index (index.csv)", ongoing_charge=0.0045, dealing="once a day at the next NAV", replication="physical, full", launched="2009-09-01"),
    dict(fund_id="HAEF", name="Halberd Active Equity Fund", structure="open-ended fund", currency="USD", benchmark="Vale & Harrow universe index (index.csv)", ongoing_charge=0.0140, dealing="once a day at the next NAV", replication="active", launched="2004-05-17"),
    dict(fund_id="SGBE", name="Stonebridge US Government Bond ETF", structure="ETF", currency="USD", benchmark="US government bonds, 5 to 10 years", ongoing_charge=0.0015, dealing="on exchange, during market hours", replication="physical, sampled", launched="2014-11-03"),
    dict(fund_id="KGLD", name="Kestrel Physical Gold ETC", structure="ETC", currency="USD", benchmark="Gold, USD per troy ounce (commodities.csv)", ongoing_charge=0.0025, dealing="on exchange, during market hours", replication="physical, allocated bullion", launched="2011-06-20"),
    dict(fund_id="CPIT", name="Corran Property Investment Trust", structure="investment trust", currency="GBP", benchmark="none (absolute return); invests in listed property companies", ongoing_charge=0.0095, dealing="on exchange, during market hours", replication="active, 20% gearing", launched="1998-02-02"),
]


def build_funds(dates: pd.DatetimeIndex, regimes: np.ndarray, market: np.ndarray, yields: pd.DataFrame, commodities: pd.DataFrame) -> pd.DataFrame:
    n = len(dates)
    prices = pd.read_csv(MARKET_DIR / "prices.csv")
    securities = pd.read_csv(MARKET_DIR / "securities.csv")
    property_names = securities.loc[securities["sector"] == "Real Estate", "ticker"]
    wide = prices.pivot(index="date", columns="ticker", values="close")[property_names]
    property_return = np.log(wide).diff().mean(axis=1).fillna(0.0).to_numpy()
    usd = yields[yields["currency"] == "USD"].pivot(index="date", columns="tenor", values="yield")
    seven = (0.4 * usd["5Y"] + 0.6 * usd["10Y"]).to_numpy()
    gold = commodities[commodities["commodity"] == "gold"]["price_usd"].to_numpy()
    stress = np.isin(regimes, ["bear", "high_volatility"])
    index_growth = math.exp(market[1:].sum())
    rows = []
    for k, fund in enumerate(FUNDS):
        rng = stream("funds", k)
        fee = fund["ongoing_charge"] / TRADING_DAYS
        if fund["fund_id"] == "HAEF":
            # The active fund's daily luck is drawn, then one constant is added to every day so that, over
            # the three years, it trails its index by 2.5% after fees: the typical outcome, not a lucky one.
            draws = rng.normal(0, 0.0026, n)
            tilts = rng.normal(0, 0.0007, n)
            tilt, raw = 0.0, np.zeros(n)
            for d in range(1, n):
                tilt = 0.97 * tilt + tilts[d]
                raw[d] = 1.05 * math.expm1(market[d]) + tilt * 0.12 + draws[d] - fee
            low, high = -0.01, 0.01
            for _ in range(80):
                mid = (low + high) / 2
                if np.prod(1 + raw[1:] + mid) > 0.975 * index_growth:
                    high = mid
                else:
                    low = mid
            active = raw + (low + high) / 2
        nav = {"MWEI": 52.40, "MWEF": 18.715, "HAEF": 7.432, "SGBE": 101.26, "KGLD": 39.70, "CPIT": 1.284}[fund["fund_id"]]
        premium = 0.0
        tilt = 0.0
        for d in range(n):
            if d > 0:
                if fund["fund_id"] in ("MWEI", "MWEF"):
                    r = math.expm1(market[d]) - fee + rng.normal(0, 0.00012)
                elif fund["fund_id"] == "HAEF":
                    r = active[d]
                elif fund["fund_id"] == "SGBE":
                    r = seven[d - 1] / TRADING_DAYS - 6.2 * (seven[d] - seven[d - 1]) + 25.0 * (seven[d] - seven[d - 1]) ** 2 - fee + rng.normal(0, 0.0001)
                elif fund["fund_id"] == "KGLD":
                    r = gold[d] / gold[d - 1] - 1 - fee
                else:  # CPIT: geared property companies, in GBP
                    r = 1.2 * math.expm1(property_return[d]) - fee + rng.normal(0, 0.003)
                nav *= 1 + r
            if fund["structure"] in ("ETF", "ETC"):
                width = 0.0006 * (3.0 if stress[d] else 1.0)
                premium = 0.6 * premium + rng.normal(0, width)
                price = round(nav * (1 + premium), 4)
            elif fund["structure"] == "investment trust":
                target = -0.14 if stress[d] else -0.085
                premium = premium + 0.03 * ((target if d else -0.09) - premium) + rng.normal(0, 0.004) if d else -0.09
                price = round(nav * (1 + premium), 4)
            else:
                price = None  # open-ended funds deal at NAV; there is no market price
            rows.append(dict(date=dates[d].strftime("%Y-%m-%d"), fund_id=fund["fund_id"], nav=round(nav, 4), market_price=price))
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------------------
# 6. Bonds
# --------------------------------------------------------------------------------------

PRICE_DATE = "2026-10-30"
RATING_SPREAD_BP = {"AA": 55, "A": 90, "BBB": 145, "BB": 285, "B": 460}


def add_months(date: pd.Timestamp, months: int) -> pd.Timestamp:
    return date + pd.DateOffset(months=months)


def bond_price(coupon: float, frequency: int, maturity: pd.Timestamp, settle: pd.Timestamp, ytm: float) -> tuple[float, float]:
    """Clean price and accrued interest per 100 face, street convention, ACT/ACT within the coupon period."""
    step = 12 // frequency
    nxt = maturity
    while add_months(nxt, -step) > settle:
        nxt = add_months(nxt, -step)
    previous = add_months(nxt, -step)
    w = (nxt - settle).days / (nxt - previous).days
    n = 0
    date = nxt
    while date <= maturity:
        n += 1
        date = add_months(date, step)
    flows = np.full(n, 100 * coupon / frequency)
    flows[-1] += 100
    discount = (1 + ytm / frequency) ** -(w + np.arange(n))
    dirty = float(flows @ discount)
    accrued = 100 * coupon / frequency * (1 - w)
    return dirty - accrued, accrued


def build_bonds(yields: pd.DataFrame, statements: tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame], universe: pd.DataFrame) -> pd.DataFrame:
    rng = stream("bonds")
    settle = pd.Timestamp(PRICE_DATE)
    curve = yields[yields["date"] == PRICE_DATE].pivot(index="tenor", columns="currency", values="yield")
    tenor_years = np.array([TENORS[t] for t in curve.index])
    order = np.argsort(tenor_years)

    def par_yield(currency: str, years: float) -> float:
        return float(np.interp(years, tenor_years[order], curve[currency].to_numpy()[order]))

    rows = []
    government = {"USD": "United States Treasury", "GBP": "UK Government (gilt)", "EUR": "Euro area AAA government", "ZAR": "Republic of South Africa"}
    for currency in CURRENCIES:
        for years, issued_years_ago in [(2, 3), (5, 5), (7, 3), (10, 6), (20, 4), (30, 2)]:
            maturity = add_months(pd.Timestamp("2026-11-15"), int(round(12 * years + rng.integers(-5, 6))))
            ytm = par_yield(currency, years) + rng.normal(0, 0.0002)
            coupon = round(max(0.00125, (ytm if issued_years_ago < 4 else ytm - rng.uniform(0.005, 0.025))) * 800) / 800
            rows.append(dict(bond_id=None, issuer=government[currency], ticker=None, currency=currency, kind="government", rating="AAA" if currency != "ZAR" else "BB", coupon_rate=coupon, maturity=maturity, issued=add_months(maturity, -12 * (years + issued_years_ago)), ytm=ytm))
    income, balance, _ = statements
    last = income[income["fiscal_year"] == 2025].set_index("ticker")
    sheet = balance[balance["fiscal_year"] == 2025].set_index("ticker")
    debt = (sheet["short_term_debt_m"] + sheet["long_term_debt_m"]) / 100
    coverage = (last["ebitda_m"] / last["interest_expense_m"].replace(0, np.nan))
    leverage = debt / (last["ebitda_m"] / 100)
    issuers = universe[(universe["sector"] != "Financials")].copy()
    issuers["debt"] = issuers["ticker"].map(debt)
    picks = issuers.sort_values("debt", ascending=False).groupby("currency").head(5)
    for u in picks.itertuples():
        cov, lev = float(coverage.get(u.ticker, np.nan)), float(leverage.get(u.ticker, np.nan))
        if last.loc[u.ticker, "net_income_m"] < 0 or not np.isfinite(lev) or lev < 0 or cov < 2:
            rating = "B"
        elif cov > 15 and lev < 1.0:
            rating = "AA"
        elif cov > 8 and lev < 2.0:
            rating = "A"
        elif cov > 4 and lev < 3.5:
            rating = "BBB"
        else:
            rating = "BB"
        for years in sorted(rng.choice([3, 5, 7, 10, 12], size=2 if u.ticker != "BWS" else 1, replace=False)):
            maturity = add_months(pd.Timestamp("2026-11-01"), int(12 * years + rng.integers(-4, 5)))
            spread = (RATING_SPREAD_BP[rating] + 4 * years + (40 if u.currency == "ZAR" else 0)) / 1e4
            ytm = par_yield(u.currency, years) + spread + rng.normal(0, 0.0008)
            coupon = round((ytm + rng.uniform(-0.012, 0.004)) * 800) / 800
            # The original term is drawn as 7 or 10 years, lengthened in steps of five when the bond would
            # otherwise have been issued less than a year before the price date (same draws, same prices).
            term = int(rng.choice([7, 10]))
            while add_months(maturity, -12 * term) > add_months(settle, -12):
                term += 5
            rows.append(dict(bond_id=None, issuer=u.name, ticker=u.ticker, currency=u.currency, kind="corporate, senior unsecured", rating=rating, coupon_rate=coupon, maturity=maturity, issued=add_months(maturity, -12 * term), ytm=ytm))
    out = []
    for i, row in enumerate(sorted(rows, key=lambda r: (r["currency"], r["kind"] != "government", r["ticker"] or "", r["maturity"]))):
        frequency = COUPONS_PER_YEAR[row["currency"]]
        clean, accrued = bond_price(row["coupon_rate"], frequency, row["maturity"], settle, row["ytm"])
        out.append(
            dict(
                bond_id=f"VHB{i + 1:03d}", issuer=row["issuer"], ticker=row["ticker"], currency=row["currency"], kind=row["kind"],
                rating=row["rating"], coupon_rate=row["coupon_rate"], coupons_per_year=frequency,
                issue_date=row["issued"].strftime("%Y-%m-%d"), maturity_date=row["maturity"].strftime("%Y-%m-%d"),
                price_date=PRICE_DATE, clean_price=round(clean, 3), model_ytm=row["ytm"], model_accrued=accrued,
            )
        )
    return pd.DataFrame(out)


def verify_markets(commodities: pd.DataFrame, funds: pd.DataFrame, bonds: pd.DataFrame, macro: pd.DataFrame, market: np.ndarray) -> dict:
    out = {"commodities": {}, "funds": {}, "bonds": {}}
    for name, group in commodities.groupby("commodity"):
        r = np.diff(np.log(group["price_usd"].to_numpy()))
        out["commodities"][name] = dict(
            first=float(group["price_usd"].iloc[0]), last=float(group["price_usd"].iloc[-1]),
            volatility_annualised=round(float(r.std(ddof=1) * math.sqrt(TRADING_DAYS)), 4),
            correlation_with_index=round(float(np.corrcoef(r, market[1:])[0, 1]), 3),
        )
    index_return = math.exp(market[1:].sum()) - 1
    for fund_id, group in funds.groupby("fund_id", sort=False):
        nav = group["nav"].to_numpy()
        entry = dict(total_return=round(float(nav[-1] / nav[0] - 1), 4))
        if fund_id in ("MWEI", "MWEF", "HAEF"):
            entry["index_total_return"] = round(index_return, 4)
            daily = np.diff(nav) / nav[:-1] - np.expm1(market[1:])
            entry["tracking_error_annualised"] = round(float(daily.std(ddof=1) * math.sqrt(TRADING_DAYS)), 4)
        if group["market_price"].notna().all():
            premium = group["market_price"].to_numpy() / nav - 1
            entry["premium_mean"] = round(float(premium.mean()), 4)
            entry["premium_range"] = [round(float(premium.min()), 4), round(float(premium.max()), 4)]
        else:
            assert group["market_price"].isna().all()
        out["funds"][fund_id] = entry
    assert out["funds"]["MWEF"]["total_return"] < out["funds"]["MWEI"]["total_return"] < index_return
    assert abs(out["funds"]["HAEF"]["total_return"] - ((1 + index_return) * 0.975 - 1)) < 1e-3
    assert -0.16 < out["funds"]["CPIT"]["premium_mean"] < -0.06
    # Every bond reprices from its own yield, and yields line up with ratings within each currency.
    settle = pd.Timestamp(PRICE_DATE)
    assert (pd.to_datetime(bonds["issue_date"]) < settle).all(), "a bond is priced before it was issued"
    for row in bonds.itertuples():
        clean, _ = bond_price(row.coupon_rate, row.coupons_per_year, pd.Timestamp(row.maturity_date), settle, row.model_ytm)
        assert abs(round(clean, 3) - row.clean_price) < 1e-9
    corporate = bonds[bonds["ticker"].notna()]
    out["bonds"] = dict(
        count=len(bonds), government=int(bonds["ticker"].isna().sum()), corporate=len(corporate),
        ratings=corporate["rating"].value_counts().to_dict(),
        median_yield_by_rating={r: round(float(v), 4) for r, v in corporate.groupby("rating")["model_ytm"].median().items()},
    )
    latest = macro[macro["month"] == "2026-10"].set_index("currency")
    out["macro_latest"] = latest[["cpi_index", "inflation_yoy", "unemployment_rate"]].to_dict(orient="index")
    return out


# --------------------------------------------------------------------------------------
# 7. Write everything, with a manifest
# --------------------------------------------------------------------------------------


def money_frame(frame: pd.DataFrame) -> pd.DataFrame:
    """Integer cents of a million to millions with two decimals, for writing."""
    out = frame.copy()
    for column in out.columns:
        if column.endswith("_m") and column not in ("shares_weighted_m", "shares_year_end_m"):
            out[column] = out[column] / 100
    return out


def write_csv(frame: pd.DataFrame, path: Path, decimals: dict[str, int] | None = None) -> dict:
    decimals = decimals or {}
    out = frame.copy()
    for column, places in decimals.items():
        out[column] = out[column].map(lambda v, p=places: "" if pd.isna(v) else f"{v:.{p}f}")
    text = out.to_csv(index=False, lineterminator="\n")
    path.write_text(text, encoding="utf-8")
    return dict(rows=len(frame), bytes=len(text.encode("utf-8")), sha256=hashlib.sha256(text.encode("utf-8")).hexdigest())


CONVENTIONS = {
    "fiscal_year": "Every company's fiscal year ends on 31 December. FY2020 appears only as the opening balance sheet.",
    "signs_in_cash_flow": "Cash flow lines carry their sign: outflows (capital expenditure, development, acquisitions, dividends, debt repaid, shares bought back) are negative.",
    "free_cash_flow": "free_cash_flow_m = cash_from_operations_m + capital_expenditure_m + capitalised_development_m (both negative): the fundamentals definition, unchanged.",
    "dividends": "dividend_per_share is the dividend declared for that fiscal year. It is declared and paid early in the following year (IAS 10: no liability at the year end), so FY t's dividend appears in FY t+1's dividends_paid_m and retained earnings.",
    "eps": "eps_basic divides net income by the weighted average of opening and closing shares (shares_weighted_m), as reported. The v1 universe and fundamentals use year-end shares, so the two EPS figures differ where the share count moved.",
    "buy_backs": "shares_issued_repurchased_m is negative for net buy-backs (charged to retained earnings) and positive for net issues (added to share capital).",
    "financials": "Banks and insurers (sector Financials) use the same template: no cost of sales (revenue is total operating income), no receivables, inventory or payables; customer deposits and policy reserves sit in other_non_current_liabilities_m, and loans and investments in other_non_current_assets_m. Their EBITDA is a model quantity, not a figure an analyst would use for a bank.",
    "long_term_assets": "Property, plant and equipment and intangible assets include acquisitions, disposals and currency effects, so they do not roll forward from the cash flow statement alone.",
    "yields": "Government yields per currency. 3M and 6M are money-market yields, simple interest on ACT/360 (USD, EUR) or ACT/365 (GBP, ZAR). 1Y and longer are par yields with semi-annual coupons (USD, GBP, ZAR) or annual coupons (EUR).",
    "policy_rates": "One row per scheduled meeting, changed or not; the new rate applies from the next business day. Moves are 25 basis points.",
    "ratings": "Ratings are the firm's own scale, assigned from interest cover and leverage, with no sovereign ceiling: a strong rand company (Yarrow Provisions, A) can rank above the BB-rated Republic of South Africa, which real agencies rarely allow. Compare yields within a currency: median yields by rating across currencies mix very different government curves.",
    "bonds": "Clean prices per 100 of face value on price_date, for settlement on that date. Coupons are paid coupons_per_year times a year on the maturity date's day of the month. Accrued interest is ACT/ACT within the coupon period; it is not included in clean_price.",
    "funds": "nav is net asset value per share or unit, after the ongoing charge, which accrues as ongoing_charge / 252 on every business day (about 3.6% more than the stated charge over a calendar year of about 261 business days; tracking noise makes any one year's realised drag differ again). market_price is the exchange price for ETFs, ETCs and the investment trust, and empty for open-ended funds, which deal only at NAV.",
    "macro": "currency names the economy (USD United States, GBP United Kingdom, EUR euro area, ZAR South Africa). cpi_index is 100 in January 2021. inflation_yoy is computed from the published index; it is empty for 2021's first twelve months.",
}

IDENTITIES = [
    "gross_profit = revenue - cost_of_sales",
    "ebitda = gross_profit - operating_expenses + other_operating_income",
    "operating_profit = ebitda - depreciation_amortisation - impairment",
    "pre_tax_income = operating_profit - interest_expense;  net_income = pre_tax_income - tax_expense",
    "total_assets = total_liabilities + total_equity (and both match fundamentals.csv)",
    "total_equity = share_capital + retained_earnings;  short_term_debt + long_term_debt = fundamentals total_debt_m",
    "cash_from_operations = net_income + depreciation_amortisation + impairment + other_non_cash + change_in_working_capital",
    "change_in_working_capital = -(change in receivables + inventory - payables) from the balance sheets",
    "net_borrowing = change in short_term_debt + long_term_debt",
    "cash_end = cash_start + operations + investing + financing = balance-sheet cash; cash_start = last year's balance-sheet cash",
    "retained_earnings[t] = retained_earnings[t-1] + net_income - dividends paid - buy-backs",
    "share_capital[t] = share_capital[t-1] + share issues",
    "All identities hold exactly to the cent of a million: the generator asserts them.",
]

COLUMN_NOTES = {
    "income_statement.csv": {
        "ticker": "Company, see v1/market/securities.csv.", "fiscal_year": "2021 to 2025.", "currency": "Listing and reporting currency.",
        "revenue_m": "Revenue (total operating income for financials).", "cost_of_sales_m": "Cost of sales; zero for financials.",
        "gross_profit_m": "Revenue less cost of sales.", "operating_expenses_m": "Selling, general, administrative and research costs expensed.",
        "other_operating_income_m": "One-off operating gains (disposals). Zero unless a story says otherwise.",
        "ebitda_m": "Earnings before interest, tax, depreciation, amortisation and impairment, as in fundamentals.csv.",
        "depreciation_amortisation_m": "Depreciation of property and equipment and amortisation of intangibles.",
        "impairment_m": "Non-cash write-downs.", "operating_profit_m": "EBIT.", "interest_expense_m": "Interest on borrowings.",
        "pre_tax_income_m": "Profit before tax.", "tax_expense_m": "Income tax; zero on a loss.", "net_income_m": "Profit after tax, as in fundamentals.csv.",
        "shares_weighted_m": "Weighted average shares in issue (mean of opening and closing), millions.",
        "eps_basic": "Basic earnings per share, net income / shares_weighted_m, in the listing currency.",
        "dividend_per_share": "Dividend declared for the year, paid the following year.",
    },
    "balance_sheet.csv": {
        "ticker": "Company.", "fiscal_year": "Year end, 31 December; 2020 to 2025.", "currency": "Reporting currency.",
        "cash_m": "Cash and equivalents.", "receivables_m": "Trade receivables.", "inventory_m": "Inventories.",
        "other_current_assets_m": "Prepayments and other current assets.", "total_current_assets_m": "Sum of the four above.",
        "property_plant_equipment_m": "Net property, plant and equipment (investment property for real estate).",
        "intangible_assets_m": "Goodwill and intangible assets, including capitalised development.",
        "other_non_current_assets_m": "Investments and other long-term assets (loans and investments for financials).",
        "total_assets_m": "As in fundamentals.csv.", "payables_m": "Trade and other payables.",
        "short_term_debt_m": "Borrowings due within a year.", "other_current_liabilities_m": "Accruals, tax and other current liabilities.",
        "total_current_liabilities_m": "Payables, short-term debt and other current liabilities.", "long_term_debt_m": "Borrowings due after a year.",
        "other_non_current_liabilities_m": "Provisions, deferred tax, leases and other (deposits and reserves for financials).",
        "total_liabilities_m": "All liabilities.", "share_capital_m": "Share capital and premium.", "retained_earnings_m": "Accumulated profits less dividends and buy-backs (negative: an accumulated deficit).",
        "total_equity_m": "As in fundamentals.csv.", "total_liabilities_and_equity_m": "Equals total_assets_m.", "shares_year_end_m": "Shares in issue at the year end, millions, as in fundamentals.csv.",
    },
    "cash_flow.csv": {
        "ticker": "Company.", "fiscal_year": "2021 to 2025.", "currency": "Reporting currency.",
        "net_income_m": "From the income statement.", "depreciation_amortisation_m": "Added back.", "impairment_m": "Added back.",
        "other_non_cash_m": "Other non-cash items, such as removing a gain whose cash sits in investing.",
        "change_in_working_capital_m": "Negative when working capital absorbed cash.", "cash_from_operations_m": "Operating cash flow.",
        "capital_expenditure_m": "Purchases of property, plant and equipment (negative).", "capitalised_development_m": "Development spending recorded as an intangible asset (negative).",
        "acquisitions_m": "Businesses and investments bought (negative).", "disposals_m": "Proceeds from businesses and investments sold (positive).",
        "cash_from_investing_m": "Investing cash flow.", "net_borrowing_m": "Debt raised less repaid.",
        "shares_issued_repurchased_m": "Positive for issues, negative for buy-backs.", "dividends_paid_m": "Dividends paid (negative).",
        "cash_from_financing_m": "Financing cash flow.", "net_change_in_cash_m": "Operations + investing + financing.",
        "cash_start_m": "Opening cash.", "cash_end_m": "Closing cash.", "free_cash_flow_m": "As in fundamentals.csv; see conventions.",
    },
    "yield_curves.csv": {"date": "Business day, ISO.", "currency": "USD, GBP, EUR or ZAR.", "tenor": "3M, 6M, 1Y, 2Y, 5Y, 10Y or 30Y.", "yield": "Government yield, decimal; see conventions."},
    "policy_rates.csv": {"date": "Meeting date.", "currency": "Central bank's currency.", "rate": "Policy rate after the meeting, decimal.", "change_bps": "Change at this meeting, basis points (0 for a hold)."},
    "macro_monthly.csv": {"month": "YYYY-MM.", "currency": "Economy; see conventions.", "cpi_index": "Consumer price index, January 2021 = 100.", "inflation_yoy": "Twelve-month change in cpi_index, decimal.", "unemployment_rate": "Share of the labour force, decimal."},
    "gdp_quarterly.csv": {"quarter": "YYYYQn.", "currency": "Economy.", "real_gdp_growth_yoy": "Real GDP growth on the same quarter a year earlier, decimal."},
    "commodities.csv": {"date": "Business day.", "commodity": "gold (USD per troy ounce) or brent (USD per barrel).", "price_usd": "Settlement price."},
    "funds.csv": {"fund_id": "Identifier.", "name": "Fund name (fictional).", "structure": "ETF, ETC, open-ended fund or investment trust.", "currency": "Dealing currency.", "benchmark": "What it tracks or is compared with.", "ongoing_charge": "Annual ongoing charge, decimal, accrued daily in the NAV.", "dealing": "How investors buy and sell.", "replication": "How it gets its exposure.", "launched": "Launch date."},
    "fund_prices.csv": {"date": "Business day.", "fund_id": "See funds.csv.", "nav": "Net asset value per share or unit.", "market_price": "Exchange price; empty for open-ended funds."},
    "bonds.csv": {"bond_id": "Identifier.", "issuer": "Issuer (companies match securities.csv).", "ticker": "Issuer's ticker; empty for governments.", "currency": "Currency of the bond.", "kind": "government, or corporate senior unsecured.", "rating": "Credit rating on the firm's scale (AAA to B).", "coupon_rate": "Annual coupon, decimal of face value.", "coupons_per_year": "1 or 2.", "issue_date": "Issue date.", "maturity_date": "Final payment date.", "price_date": "Pricing and settlement date.", "clean_price": "Price per 100 face, excluding accrued interest."},
}


def main() -> None:
    universe = bm.load_universe()
    frozen = pd.read_csv(MARKET_DIR / "fundamentals.csv")
    fund, parts = fundamentals_with_parts(universe)
    pd.testing.assert_frame_equal(
        fund.sort_values(["ticker", "fiscal_year"]).reset_index(drop=True),
        frozen.sort_values(["ticker", "fiscal_year"]).reset_index(drop=True),
        check_exact=True,
    )
    opening = opening_year(fund, parts, universe)
    income, balance, cash = build_statements(fund, parts, opening)
    statement_checks = verify_statements(income, balance, cash, frozen)

    dates, regimes, market = load_market_days()
    paths, decisions = policy_paths(dates, regimes)
    decisions = pd.DataFrame(decisions)
    yields = build_yields(dates, regimes, paths, market)
    rate_checks = verify_rates(yields, decisions, market)
    macro, gdp = build_macro()
    commodities = build_commodities(dates, regimes, market)
    funds = build_funds(dates, regimes, market, yields, commodities)
    bonds = build_bonds(yields, (income, balance, cash), universe)
    market_checks = verify_markets(commodities, funds, bonds, macro, market)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    money = lambda frame: {c: 2 for c in frame.columns if c.endswith("_m") and c not in ("shares_weighted_m", "shares_year_end_m")}
    files = {}
    files["income_statement.csv"] = write_csv(money_frame(income), OUT_DIR / "income_statement.csv", {**money(income), "shares_weighted_m": 4, "eps_basic": 2, "dividend_per_share": 4})
    files["balance_sheet.csv"] = write_csv(money_frame(balance), OUT_DIR / "balance_sheet.csv", {**money(balance), "shares_year_end_m": 4})
    files["cash_flow.csv"] = write_csv(money_frame(cash), OUT_DIR / "cash_flow.csv", money(cash))
    files["yield_curves.csv"] = write_csv(yields, OUT_DIR / "yield_curves.csv", {"yield": 5})
    files["policy_rates.csv"] = write_csv(decisions, OUT_DIR / "policy_rates.csv", {"rate": 4})
    files["macro_monthly.csv"] = write_csv(macro, OUT_DIR / "macro_monthly.csv", {"cpi_index": 2, "inflation_yoy": 4, "unemployment_rate": 4})
    files["gdp_quarterly.csv"] = write_csv(gdp, OUT_DIR / "gdp_quarterly.csv", {"real_gdp_growth_yoy": 4})
    files["commodities.csv"] = write_csv(commodities, OUT_DIR / "commodities.csv", {"price_usd": 2})
    files["funds.csv"] = write_csv(pd.DataFrame(FUNDS), OUT_DIR / "funds.csv", {"ongoing_charge": 4})
    files["fund_prices.csv"] = write_csv(funds, OUT_DIR / "fund_prices.csv", {"nav": 4, "market_price": 4})
    public_bonds = bonds.drop(columns=["model_ytm", "model_accrued"])
    files["bonds.csv"] = write_csv(public_bonds, OUT_DIR / "bonds.csv", {"coupon_rate": 5, "clean_price": 3})

    for name, entry in files.items():
        entry["columns"] = COLUMN_NOTES[name]
    manifest = dict(
        dataset="finance",
        version="v1",
        description=(
            "Company statements consistent with v1/market/fundamentals.csv, plus the rates, macro, commodity, "
            "fund and bond data a lesson on markets, statements or valuation needs, all for Vale & Harrow's world."
        ),
        generator="content/datasets/generators/build_finance.py",
        seed=SEED,
        depends_on={
            "../market/fundamentals.csv": "replayed draw for draw; every published figure appears unchanged",
            "../market/regimes.csv": "drives policy decisions, the yield level factor, commodities and fund premiums",
            "../market/index.csv": "the market factor for yields, commodities and the equity funds",
            "../market/prices.csv": "the property companies behind CPIT",
        },
        notes=[
            "Synthetic data. Companies, funds, clients and issuers are fictional. Nothing here is evidence about real markets or future returns.",
            "Money in the statements is in millions of the company's listing currency (the currency column), to two decimal places.",
            "Rates, yields, coupons, inflation, growth, charges and returns are decimals: 0.0425 is 4.25%.",
            "The firm annualises daily figures with 252 trading days, although this calendar has about 261 business days a year (no holidays).",
            "interest_expense_m is the model's historical cost of debt on year-end borrowings (about 4 to 7%). For rand companies it sits well below today's government yields: a book rate is stale, and a cost of debt for valuation comes from market yields (bonds.csv, yield_curves.csv).",
        ],
        conventions=CONVENTIONS,
        identities=IDENTITIES,
        stories={**{t: STORIES[t]["summary"] for t in STORIES}, **NON_CASH_STORIES},
        rate_model={c: {k: v for k, v in m.items() if k != "name"} | {"policy_rate": m["name"]} for c, m in RATE_MODEL.items()},
        files=files,
        verification=dict(statements=statement_checks, rates=rate_checks, markets=market_checks),
    )
    (OUT_DIR / "manifest.json").write_text(json.dumps(manifest, indent=1, default=str) + "\n", encoding="utf-8")
    print(json.dumps({k: v["rows"] for k, v in files.items()}, indent=1))


if __name__ == "__main__":
    main()
