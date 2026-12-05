import numpy as np
import pandas as pd

from qcheck import check, expect, short

ROWS = pd.read_csv("monthly_holdings.csv")
FX = pd.read_csv("monthly_fx.csv")
FACTORS = pd.read_csv("monthly_factors.csv")
STRUCTURE = ["allocation", "selection", "interaction", "currency"]
FIELDS = {
    "portfolio_total": "number",
    "benchmark_total": "number",
    "active_total": "number",
    "allocation": "number",
    "selection": "number",
    "interaction": "number",
    "currency": "number",
    "factor_alpha": "number",
    "factor_equity": "number",
    "factor_value": "number",
    "factor_quality": "number",
    "factor_residual": "number",
    "largest_decision": ("allocation", "selection", "interaction", "currency"),
    "limitations": "text",
}


def month_reference(rows, fx):
    p_w, b_w = rows["portfolio_weight"].to_numpy(float), rows["benchmark_weight"].to_numpy(float)
    rates = fx.set_index("currency")
    move = rates["end_usd_per_unit"] / rates["start_usd_per_unit"] - 1
    p_local, b_local = rows["portfolio_local_return"].to_numpy(float), rows["benchmark_local_return"].to_numpy(float)
    fx_row = rows["currency"].map(move).to_numpy(float)
    p_base = (1 + p_local) * (1 + fx_row) - 1
    b_base = (1 + b_local) * (1 + fx_row) - 1
    sectors = sorted(rows["sector"].unique())
    p_group = np.array([p_w[rows["sector"].to_numpy() == g].sum() for g in sectors])
    b_group = np.array([b_w[rows["sector"].to_numpy() == g].sum() for g in sectors])
    p_group_return, b_group_return, currency = [], [], []
    for sector in sectors:
        ix = rows["sector"].to_numpy() == sector
        p_group_return.append(float(p_w[ix] @ p_local[ix] / p_group[sectors.index(sector)]))
        b_group_return.append(float(b_w[ix] @ b_local[ix] / b_group[sectors.index(sector)]))
        local_active = float(p_w[ix] @ p_local[ix] - b_w[ix] @ b_local[ix])
        base_active = float(p_w[ix] @ p_base[ix] - b_w[ix] @ b_base[ix])
        currency.append(base_active - local_active)
    p_group_return, b_group_return = np.array(p_group_return), np.array(b_group_return)
    b_total = float(b_group @ b_group_return)
    allocation = (p_group - b_group) * (b_group_return - b_total)
    selection = b_group * (p_group_return - b_group_return)
    interaction = (p_group - b_group) * (p_group_return - b_group_return)
    p_total = float(p_w @ p_base)
    b_total = float(b_w @ b_base)
    return {
        "portfolio_return": p_total,
        "benchmark_return": b_total,
        "active_return": p_total - b_total,
        "allocation": float(allocation.sum()),
        "selection": float(selection.sum()),
        "interaction": float(interaction.sum()),
        "currency": float(sum(currency)),
    }


def timeline_reference(rows, fx):
    out = []
    for date in sorted(rows["date"].astype(str).unique()):
        out.append({"date": date, **month_reference(
            rows[rows["date"].astype(str) == date], fx[fx["date"].astype(str) == date]
        )})
    return pd.DataFrame(out).set_index("date")


def linked_reference(periods, columns):
    effects = periods.sort_index()[columns].to_numpy(float)
    p = periods.sort_index()["portfolio_return"].to_numpy(float)
    b = periods.sort_index()["benchmark_return"].to_numpy(float)
    linked = np.zeros(len(columns))
    growth = 1.0
    result = []
    for row, rp, rb in zip(effects, p, b):
        linked = linked * (1 + rb) + growth * row
        growth *= 1 + rp
        result.append(linked.copy())
    return pd.DataFrame(result, index=periods.sort_index().index, columns=columns)


def checked_timeline(s, rows=ROWS, fx=FX, label="monthly files"):
    got = s.call("attribute_timeline", rows, fx)
    expected = timeline_reference(rows, fx)
    expect.true(
        isinstance(got, pd.DataFrame) and list(got.columns) == [
            "portfolio_return", "benchmark_return", "active_return", "allocation", "selection", "interaction", "currency"
        ] and list(got.index) == list(expected.index),
        f"`attribute_timeline({label})` should return seven named columns at every date in ascending order; it is {short(got)}.",
    )
    for date in expected.index:
        for column in expected.columns:
            expect.close(float(got.loc[date, column]), float(expected.loc[date, column]), kind="closed_form",
                         what=f"attribute_timeline({label}).loc[{date!r}, {column!r}]")
    expect.seq_close(
        list(got[STRUCTURE].sum(axis=1)),
        list(got["active_return"]),
        tol=1e-11,
        what=f"attribute_timeline({label}) monthly structural reconciliation",
    )
    return got


def checked_factor(s, periods, factors=FACTORS):
    got = s.call("factor_attribution", periods, factors)
    keys = {"betas", "intercept", "period_effects", "linked"}
    expect.true(isinstance(got, dict) and keys <= set(got),
                f"`factor_attribution(...)` should return betas, intercept, period_effects and linked; it is {short(got)}.")
    aligned = periods.join(factors.set_index("date"), how="inner")
    X = np.column_stack([np.ones(len(aligned)), aligned[["EQUITY", "VALUE", "QUALITY"]].to_numpy(float)])
    coef = np.linalg.lstsq(X, aligned["active_return"].to_numpy(float), rcond=None)[0]
    betas = got["betas"]
    expect.true(isinstance(betas, pd.Series) and list(betas.index) == ["EQUITY", "VALUE", "QUALITY"],
                f"`factor_attribution(...)[betas]` should be a Series in factor-column order; it is {short(betas)}.")
    expect.seq_close(list(betas), list(coef[1:]), tol=1e-12, what="factor attribution betas")
    expect.close(got["intercept"], coef[0], kind="closed_form", what="factor attribution monthly intercept")
    period_effects = got["period_effects"]
    expect.true(
        isinstance(period_effects, pd.DataFrame)
        and list(period_effects.columns) == ["alpha", "EQUITY", "VALUE", "QUALITY", "residual"]
        and list(period_effects.index) == list(periods.index),
        f"`factor_attribution(...)[period_effects]` has the wrong shape or columns; it is {short(period_effects)}.",
    )
    expect.seq_close(list(period_effects.sum(axis=1)), list(periods["active_return"]), tol=1e-10,
                     what="factor monthly period-effect reconciliation")
    linked = linked_reference(pd.concat([periods, period_effects], axis=1), list(period_effects.columns)).iloc[-1]
    for column in linked.index:
        expect.close(float(got["linked"][column]), float(linked[column]), kind="closed_form",
                     what=f"factor attribution linked {column}")
    expect.close(float(got["linked"].sum()), float((1 + periods["portfolio_return"]).prod()
                                                    - (1 + periods["benchmark_return"]).prod()), kind="closed_form",
                 what="factor attribution linked total")
    return got


@check("Twelve monthly base-currency attributions", concept="port.brinson_attribution",
       feedback="Run the Part 2 function at each date with that date's rows and FX, then keep the portfolio, benchmark, "
       "active and four totals in date order.")
def timeline(s):
    checked_timeline(s)


@check("The monthly structural lines reconcile", category="numerical", concept="port.contribution",
       feedback="Allocation, selection, interaction and currency must sum to active base-currency return on every date. "
       "A separate plug would hide an implementation error.")
def monthly_reconcile(s):
    got = checked_timeline(s)
    for date, row in got.iterrows():
        expect.close(float(row[STRUCTURE].sum()), float(row["active_return"]), tol=1e-12,
                     what=f"structural effects on {date}")


@check("Linking closes to the compound active result", concept="port.twr",
       feedback="For each next month, grow the prior linked vector at the benchmark return and add the portfolio's growth "
       "before that month times the current arithmetic effects.")
def link_identity(s):
    periods = checked_timeline(s)
    got = s.call("link_effects", periods, STRUCTURE)
    expected = linked_reference(periods, STRUCTURE)
    for date in expected.index:
        for column in STRUCTURE:
            expect.close(float(got.loc[date, column]), float(expected.loc[date, column]), kind="closed_form",
                         what=f"linked {column} at {date}")
    active = (1 + periods["portfolio_return"]).prod() - (1 + periods["benchmark_return"]).prod()
    expect.close(float(got.iloc[-1].sum()), active, kind="closed_form", what="final linked structural total")


@check("A component set that does not add is refused", category="edge", concept="port.brinson_attribution",
       feedback="A linked attribution is exact only when its current-period components already add to the active return. "
       "Validate that identity before starting the recurrence.")
def bad_link(s):
    periods = pd.DataFrame(
        {
            "portfolio_return": [0.02, -0.01],
            "benchmark_return": [0.01, -0.02],
            "active_return": [0.01, 0.01],
            "one": [0.004, 0.003],
            "two": [0.004, 0.004],
        },
        index=["2026-01-30", "2026-02-27"],
    )
    expect.raises(ValueError, s.fn("link_effects"), periods, ["one", "two"],
                  what="link_effects(periods whose components do not reconcile)")


@check("The in-sample factor lens reconciles", concept="port.factor_models",
       feedback="Fit active monthly return on all factors with an intercept. Then build alpha, factor and residual returns "
       "and link those five period effects by the same recurrence.")
def factors(s):
    checked_factor(s, checked_timeline(s))


@check("The Marchand findings reproduce from the report functions", concept="port.twr",
       feedback="Use the final structural link for decision effects and the final factor link for the other lens. Compound "
       "the portfolio and benchmark returns separately; never add monthly returns.")
def findings(s):
    found = s.findings(FIELDS)
    periods = checked_timeline(s)
    structure = linked_reference(periods, STRUCTURE).iloc[-1]
    fit = checked_factor(s, periods)
    p = float((1 + periods["portfolio_return"]).prod() - 1)
    b = float((1 + periods["benchmark_return"]).prod() - 1)
    expected = {
        "portfolio_total": p,
        "benchmark_total": b,
        "active_total": p - b,
        **structure.to_dict(),
        "factor_alpha": float(fit["linked"]["alpha"]),
        "factor_equity": float(fit["linked"]["EQUITY"]),
        "factor_value": float(fit["linked"]["VALUE"]),
        "factor_quality": float(fit["linked"]["QUALITY"]),
        "factor_residual": float(fit["linked"]["residual"]),
    }
    for key, value in expected.items():
        expect.close(found[key], value, kind="closed_form", what=f'FINDINGS["{key}"]')
    expect.equal(found["largest_decision"], structure.idxmax(), what='FINDINGS["largest_decision"]')


@check("report.md: two lenses and their figures", category="quality", concept="port.brinson_attribution",
       feedback="Write the four required sections from FINDINGS, report each linked line to visible precision and label "
       "the factor lens in-sample. Never add the structural and factor lenses together.")
def report(s):
    found = s.findings(FIELDS)
    s.report(["Summary", "Structural attribution", "Factor attribution", "Limitations"], min_words=30)
    s.expect_figures_reported(
        {
            "portfolio": found["portfolio_total"],
            "benchmark": found["benchmark_total"],
            "active": found["active_total"],
            "allocation": found["allocation"],
            "selection": found["selection"],
            "interaction": found["interaction"],
            "currency": found["currency"],
            "factor alpha": found["factor_alpha"],
            "equity factor": found["factor_equity"],
            "value factor": found["factor_value"],
            "quality factor": found["factor_quality"],
            "factor residual": found["factor_residual"],
        },
        rel=1e-5,
    )


@check("The holdings, FX and factors are left unchanged", category="quality", concept="port.contribution",
       feedback="All grouping, conversion, joining and regression should be done on working tables, never on the caller's "
       "three inputs in place.")
def no_mutation(s):
    s.expect_no_mutation("attribute_timeline", ROWS.copy(), FX.copy())
    periods = timeline_reference(ROWS, FX)
    s.expect_no_mutation("factor_attribution", periods.copy(), FACTORS.copy())


@check("Hidden check", hidden=True, category="edge", concept="port.twr",
       feedback="A hidden two-month case has months in reverse input order and one negative return. Linking must sort "
       "chronologically, grow earlier components and end at the difference of the two compounded wealth paths.")
def hidden_link(s):
    periods = pd.DataFrame(
        {
            "portfolio_return": [0.01, 0.025],
            "benchmark_return": [-0.02, 0.01],
            "active_return": [0.03, 0.015],
            "first": [0.02, 0.01],
            "second": [0.01, 0.005],
        },
        index=["2026-02-27", "2026-01-30"],
    )
    got = s.call("link_effects", periods, ["first", "second"])
    expected = linked_reference(periods, ["first", "second"])
    for date in expected.index:
        for column in expected.columns:
            expect.close(float(got.loc[date, column]), float(expected.loc[date, column]), tol=1e-12,
                         what=f"hidden linked {column} at {date}")


@check("Hidden check", hidden=True, category="edge", concept="port.factor_models",
       feedback="A hidden factors file omits one period; the factor lens requires exactly the common dates and must say "
       "so rather than fit on a silently shortened sample.")
def hidden_missing_date(s):
    periods = timeline_reference(ROWS, FX)
    expect.raises(ValueError, s.fn("factor_attribution"), periods, FACTORS.iloc[:-1],
                  what="factor_attribution(periods, factors missing one date)")
