import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

from qcheck import check, expect, short

BOOK = json.load(open("cap05_book.json", encoding="utf-8"))
MARKET = json.load(open("cap05_market.json", encoding="utf-8"))
SCENARIOS = json.load(open("cap05_scenarios.json", encoding="utf-8"))
RETURNS = pd.read_csv("cap05_factor_returns.csv", index_col="date")
RECORD = pd.read_csv("cap05_backtest.csv", parse_dates=["date"]).set_index("date")


@check("All designed stresses are fully repriced in file order", category="numerical",
       concept="risk.historical_scenarios", feedback="Copy the market, apply the full named shocks and price every "
       "instrument again. The percentage is P&L / today's value, and order is the scenario list's order.")
def stresses(s):
    got = s.call("stress_results", BOOK, MARKET, SCENARIOS["scenarios"])
    expect.true(isinstance(got, pd.DataFrame) and list(got.columns) == ["name", "type", "pnl", "pnl_pct"],
                f"`stress_results` has the wrong shape: {short(got)}.")
    expect.equal(list(got["name"]), [x["name"] for x in SCENARIOS["scenarios"]], what="scenario names and order")
    expected = [-11_258_997.291_542, -14_608_002.998_320, -8_613_747.892_517]
    expect.seq_close(list(got["pnl"]), expected, tol=5.0, what="fully repriced scenario P&L")
    total = float(s.call("price_book", BOOK, MARKET)["value_base"].sum())
    for (_, row), pnl in zip(got.iterrows(), expected):
        expect.close(float(row["pnl_pct"]), pnl / total, rel=1e-8, tol=1e-10, what="scenario P&L percentage")


@check("The reverse stress is found by full repricing and closes to the target", concept="risk.reverse_stress",
       feedback="Scale every component of the direction, bracket the requested positive loss and bisect. Return the "
       "P&L at the resulting scale, not a linear sensitivity approximation to it.")
def reverse(s):
    got = s.call("reverse_stress", BOOK, MARKET, SCENARIOS["reverse_direction"], 0.15, 4.0, 1e-10)
    expect.true(set(got) == {"scale", "pnl", "pnl_pct", "target_loss"}, f"reverse stress fields: {short(got)}")
    total = float(s.call("price_book", BOOK, MARKET)["value_base"].sum())
    expect.close(got["target_loss"], 0.15 * total, rel=1e-12, what="the target money loss")
    expect.close(-got["pnl"], got["target_loss"], rel=1e-8, tol=1.0, what="the repriced reverse loss")
    shocks = {name: float(value * got["scale"]) for name, value in SCENARIOS["reverse_direction"].items()}
    direct = float(s.call("scenario_pnl", BOOK, MARKET, shocks).sum())
    expect.close(got["pnl"], direct, rel=1e-9, what="reverse stress against direct full repricing")
    expect.close(got["pnl_pct"], direct / total, rel=1e-9, what="reverse stress percentage")


@check("An unreachable or invalid reverse direction is rejected", category="edge", concept="risk.reverse_stress",
       feedback="A non-positive target or one outside the requested search scale is an error. Do not return a scale at the "
       "ceiling when that scale still misses the target.")
def reverse_edges(s):
    expect.raises(ValueError, s.fn("reverse_stress"), BOOK, MARKET, {}, 0.20, 2.0)
    expect.raises(ValueError, s.fn("reverse_stress"), BOOK, MARKET, SCENARIOS["reverse_direction"], 0.0, 2.0)


@check("The overnight function reuses common scenarios and is reproducible", concept="stat.correlated_sampling",
       feedback="Build one factor path matrix from the supplied covariance and rng. Process client loadings one row at a "
       "time; do not construct or return the clients-by-scenarios matrix.")
def batch(s):
    cov_result = s.call("robust_covariance", RETURNS)
    cov = cov_result["covariance"]
    priced = s.call("price_book", BOOK, MARKET)
    base = priced[list(cov.columns)].sum()
    clients = pd.DataFrame({i: base * (0.8 + 0.04 * i) for i in range(20)}).T
    clients.index = [f"C{i:03d}" for i in range(20)]
    args = (clients, cov, 0.99, 20_000)
    first = s.call("overnight_risk", *args, np.random.default_rng(20261263), 5)
    again = s.call("overnight_risk", *args, np.random.default_rng(20261263), 5)
    expect.equal(list(first.index), list(clients.index), what="overnight client order")
    expect.equal(list(first.columns), ["var", "es", "volatility"], what="overnight output columns")
    expect.seq_close(first["var"], again["var"], tol=0, what="reproduced batch VaR")
    expect.true(not s.uses_global_random(within="overnight_risk"),
                "`overnight_risk` uses global random state instead of the supplied rng.")


@check("The overnight design has linear client work and no giant retained matrix", category="efficiency",
       concept="se.reproducibility", feedback="Generate the common scenarios once. For each client calculate one P&L Series, "
       "take its quantile and mean tail loss, then release it. No client-by-scenario container belongs in the function.")
def benchmark(s):
    cov = s.call("robust_covariance", RETURNS)["covariance"]
    base = s.call("price_book", BOOK, MARKET)[list(cov.columns)].sum()
    clients = pd.DataFrame(np.tile(base.to_numpy(), (60, 1)), columns=base.index)
    seconds = s.seconds("overnight_risk", clients, cov, 0.99, 12_000, np.random.default_rng(20261264), 5)
    expect.true(seconds < 6.0, f"60 client books and 12,000 paths took {seconds:.2f}s; the overnight design should be much faster.")


@check("The engine findings reproduce the marks, tails, record and risk owners", category="numerical",
       concept="risk.var_backtesting", feedback="Do not type a favourable result into FINDINGS. Recompute price, risk, "
       "backtests, decomposition, liquidity and stresses from the objects used in the report.")
def findings(s):
    found = s.var("FINDINGS")
    keys = {"portfolio_value", "historical_var", "historical_es", "parametric_var", "parametric_es",
            "monte_carlo_var", "monte_carlo_es", "breaches", "kupiec_p", "independence_p",
            "daily_volatility", "hhi", "effective_holdings", "wrw_days", "worst_stress_name",
            "worst_stress_loss", "reverse_scale", "overnight_clients", "overnight_scenarios",
            "overnight_bound_seconds", "overnight_memory_mb", "assumptions", "limitations"}
    expect.true(isinstance(found, dict) and set(found) == keys,
                f"`FINDINGS` should have exactly {sorted(keys)}; got {short(found)}.")
    expect.close(found["portfolio_value"], 84_891_317.647_013, rel=1e-8, what='FINDINGS["portfolio_value"]')
    expect.equal(found["breaches"], 9, what='FINDINGS["breaches"]')
    expect.equal(found["worst_stress_name"], "rate_credit_break", what='FINDINGS["worst_stress_name"]')
    expect.close(found["worst_stress_loss"], 14_608_002.998_320, rel=2e-7, what='FINDINGS["worst_stress_loss"]')
    expect.equal(found["overnight_clients"], 250, what='FINDINGS["overnight_clients"]')
    expect.equal(found["overnight_scenarios"], 50_000, what='FINDINGS["overnight_scenarios"]')
    expect.true(found["overnight_bound_seconds"] <= 1_800 and found["overnight_memory_mb"] <= 64,
                "The report's stated overnight design misses the CAP05 bound.")
    expect.true(len(str(found["assumptions"]).split()) >= 12 and len(str(found["limitations"]).split()) >= 12,
                "Assumptions and Limitations must be substantive text, not labels.")


@check("report.md contains all nine required sections", concept="risk.sensitivity_analysis",
       feedback="Write the report from the computed values. Scope, methods, evidence, stresses, operations and caveats must "
       "each stand as their own headed section with at least 30 words.")
def sections(s):
    s.report(["Scope", "Pricing and sensitivities", "VaR and Expected Shortfall", "Backtests", "Decomposition",
              "Stress and liquidity", "Overnight bounds", "Assumptions", "Limitations"], min_words=30)


@check("The report prints the code's figures, including the bad record and the operational limit",
       concept="risk.var_backtesting", feedback="Every required figure should appear in report.md as generated text. Include "
       "the breach record and the longer stress loss, not only the smallest VaR.")
def figures(s):
    found = s.var("FINDINGS")
    s.expect_figures_reported({
        "portfolio value": found["portfolio_value"],
        "historical VaR": found["historical_var"],
        "historical ES": found["historical_es"],
        "parametric VaR": found["parametric_var"],
        "parametric ES": found["parametric_es"],
        "Monte Carlo VaR": found["monte_carlo_var"],
        "Monte Carlo ES": found["monte_carlo_es"],
        "VaR breaches": float(found["breaches"]),
        "Kupiec p": found["kupiec_p"],
        "daily volatility": found["daily_volatility"],
        "HHI": found["hhi"],
        "WRW days": float(found["wrw_days"]),
        "worst stress loss": found["worst_stress_loss"],
        "reverse stress scale": found["reverse_scale"],
        "overnight bound": float(found["overnight_bound_seconds"]),
    })


@check("build_report is callable and reproduces the complete report", category="quality",
       concept="se.reproducibility", feedback="Call build_report with the fixture and a fixed seed rather than "
                "depending on a correct report created at import. Every returned finding and required section "
                "must be regenerated.")
def report_function(s):
    repeated = s.call(
        "build_report", BOOK, MARKET, RETURNS, RECORD, SCENARIOS,
        np.random.default_rng(20261205),
    )
    expect.equal(set(repeated), set(s.var("FINDINGS")), what="build_report(...) keys")
    s.report(["Scope", "Pricing and sensitivities", "VaR and Expected Shortfall", "Backtests", "Decomposition",
              "Stress and liquidity", "Overnight bounds", "Assumptions", "Limitations"], min_words=30)
    text = Path("report.md").read_text(encoding="utf-8")
    expect.true("100,000-path" in text, "The report must state the 100,000 Monte Carlo paths.")


@check("Hidden check", hidden=True, category="edge", concept="risk.hypothetical_scenarios",
       feedback="A hidden designed stress changes only one factor. Unknown scenario structure, a hard-coded scenario name "
       "or an assumed sign will fail the independent full repricing check.")
def hidden_stress(s):
    hidden = [{"name": "only_credit", "type": "hypothetical", "shocks": {"credit": 0.01}}]
    got = s.call("stress_results", BOOK, MARKET, hidden)
    direct = float(s.call("scenario_pnl", BOOK, MARKET, hidden[0]["shocks"]).sum())
    expect.close(float(got.iloc[0]["pnl"]), direct, rel=1e-10, what="hidden credit-only stress")


@check("Hidden check", hidden=True, category="efficiency", concept="se.reproducibility",
       feedback="Hidden client loadings use another count and label order. Output rows follow the input index, and common "
       "scenarios must be reproducible without globally shared random state.")
def hidden_batch(s):
    cov = pd.DataFrame([[0.0004, 0.0001], [0.0001, 0.0001]],
                       index=["equity", "rates"], columns=["equity", "rates"])
    clients = pd.DataFrame([[1000.0, -500.0], [200.0, -400.0], [-50.0, -10.0]],
                           index=["Z", "A", "M"], columns=["equity", "rates"])
    got = s.call("overnight_risk", clients, cov, 0.95, 10_000, np.random.default_rng(55), 5)
    expect.equal(list(got.index), ["Z", "A", "M"], what="hidden batch index order")
    expect.true(np.all(np.isfinite(got.to_numpy())), "A hidden batch returned a non-finite value.")
    expect.true(np.all(got["volatility"] >= 0), "A volatility was negative.")
