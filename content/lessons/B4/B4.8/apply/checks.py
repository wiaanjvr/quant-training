import numpy as np
import pandas as pd

from qcheck import check, expect, short

_data = pd.read_csv("six_indices.csv").set_index("month")
FUND = _data["ashby_fund"]
INDICES = _data.drop(columns="ashby_fund")
NAMES = list(INDICES.columns)
FIELDS = {"flipped": "number", "largest_vif": "number", "r2_before": "number", "r2_after": "number",
          "sum_before": "number", "sum_after": "number", "universe_beta_after": "number",
          "september_verified": "bool", "fault": ("code", "data", "model")}


def ref_fit(y, F):
    """QR route: coefficients, classical standard errors, R-squared."""
    X = np.column_stack([np.ones(len(y)), F])
    q, r = np.linalg.qr(X)
    coef = np.linalg.solve(r, q.T @ y)
    e = y - X @ coef
    r_inv = np.linalg.inv(r)
    se = np.sqrt(e @ e / (X.shape[0] - X.shape[1]) * np.sum(r_inv**2, axis=1))
    return coef, se, 1 - e @ e / ((y - y.mean()) ** 2).sum()


def ref_vif(F):
    return np.diag(np.linalg.inv(np.corrcoef(np.asarray(F, dtype=float).T)))


def table(s, fund, indices, label):
    got = s.call("stability", fund, indices)
    expect.true(isinstance(got, pd.DataFrame), f"`stability({label})` should return a DataFrame, but it returned {short(got)}.")
    expect.equal(list(got.index), list(indices.columns), what=f"list(stability({label}).index)")
    expect.equal(list(got.columns), ["before", "after", "se_after", "vif"], what=f"list(stability({label}).columns)")
    return got


def table_agrees(got, fund, indices, label):
    y, F = fund.to_numpy(float), indices.to_numpy(float)
    before, after, (_, se, _) = ref_fit(y[:-1], F[:-1])[0], ref_fit(y, F)[0], ref_fit(y, F)
    vifs = ref_vif(F)
    for i, name in enumerate(indices.columns):
        for column, want in (("before", before[i + 1]), ("after", after[i + 1]), ("se_after", se[i + 1]), ("vif", vifs[i])):
            expect.close(got.loc[name, column], want, rel=1e-6, tol=1e-9, what=f'stability({label}).loc["{name}", "{column}"]')


@check("vif_table for the six indices", concept="stat.multicollinearity",
       feedback="One VIF per column, 1 / (1 - R_j squared) from each index regressed on the other five with an intercept, "
       "as a Series indexed by the column names.")
def vifs(s):
    got = s.call("vif_table", INDICES)
    expect.true(isinstance(got, pd.Series), f"`vif_table(indices)` should return a Series, but it returned {short(got)}.")
    expect.equal(list(got.index), NAMES, what="list(vif_table(indices).index)")
    for name, want in zip(NAMES, ref_vif(INDICES)):
        expect.close(got[name], want, rel=1e-6, what=f'vif_table(indices)["{name}"]')


@check("The flip reproduces", concept="stat.ols",
       feedback="Fit the fund on an intercept and all six indices on the first 33 months (before) and on all 34 (after). "
       "The universe index's coefficient should go from about -0.60 to about +2.95.")
def reproduces(s):
    got = table(s, FUND, INDICES, "fund, indices")
    table_agrees(got, FUND, INDICES, "fund, indices")


@check("Another fund and a smaller set of indices", category="edge", concept="stat.multicollinearity",
       feedback="`stability` must work for any fund and any set of index columns: before is every row but the last.")
def other(s):
    sub = INDICES[["equal_weight", "large_cap", "cyclical"]].iloc[:20]
    fund = (0.5 * sub["large_cap"] + 0.5 * sub["cyclical"] + 0.001).rename("other")
    fund.iloc[::3] += 0.004
    table_agrees(table(s, fund, sub, "another fund, three indices, 20 months"), fund, sub, "another fund, three indices, 20 months")


@check("Without the universe index the VIFs fall", category="edge", concept="stat.multicollinearity",
       feedback="Remove the most redundant regressor and recompute: every VIF is measured against the regressors that remain.")
def without_universe(s):
    sub = INDICES.drop(columns="universe")
    got = s.call("vif_table", sub)
    for name, want in zip(sub.columns, ref_vif(sub)):
        expect.close(got[name], want, rel=1e-6, what=f'vif_table(indices without universe)["{name}"]')


@check("FINDINGS: the three suspects examined", concept="stat.assumption_checks",
       feedback="Count the sign changes among the six coefficients; take R-squared and the coefficients' sum from both "
       "fits; fit the fund on the universe index alone over every month; and compare September's universe return with "
       "the month-end return of index.csv.")
def findings(s):
    found = s.findings(FIELDS)
    y, F = FUND.to_numpy(float), INDICES.to_numpy(float)
    b0, _, r0 = ref_fit(y[:-1], F[:-1])
    b1, _, r1 = ref_fit(y, F)
    expect.equal(int(found["flipped"]), int((np.sign(b0[1:]) != np.sign(b1[1:])).sum()), what='FINDINGS["flipped"]')
    expect.close(found["largest_vif"], ref_vif(F).max(), rel=1e-6, what='FINDINGS["largest_vif"]')
    expect.close(found["r2_before"], r0, kind="numerical", what='FINDINGS["r2_before"]')
    expect.close(found["r2_after"], r1, kind="numerical", what='FINDINGS["r2_after"]')
    expect.close(found["sum_before"], b0[1:].sum(), rel=1e-6, what='FINDINGS["sum_before"]')
    expect.close(found["sum_after"], b1[1:].sum(), rel=1e-6, what='FINDINGS["sum_after"]')
    expect.close(found["universe_beta_after"], ref_fit(y, F[:, :1])[0][1], kind="numerical", what='FINDINGS["universe_beta_after"]')


@check("The data check and the verdict", concept="se.debugging",
       feedback="September's universe return in the file matches index.csv, and an independent fit reproduces the flip: "
       "neither the data nor the code is at fault. What is left is a model asked to separate indices that are nearly "
       "the same thing.")
def verdict(s):
    found = s.findings(FIELDS)
    lv = pd.read_csv("index.csv", parse_dates=["date"]).set_index("date")["level"]
    month_end = lv[lv.index < "2026-10-01"]
    september = month_end.iloc[-1] / lv[lv.index < "2026-09-01"].iloc[-1] - 1
    expect.true(abs(round(september, 4) - INDICES.loc["2026-09", "universe"]) < 1e-9, "internal: September should verify")
    expect.true(bool(found["september_verified"]), '`FINDINGS["september_verified"]` is False. The file holds returns to four decimal places: does index.csv\'s September month-end return, rounded the same way, agree with it?')
    expect.true(found["fault"] == "model", f'`FINDINGS["fault"]` is {found["fault"]!r}. Which suspect did your checks fail to clear?')


@check("Nothing passed in is changed", category="quality", concept="stat.ols",
       feedback="Build new arrays for each fit; never append a column of ones to the caller's DataFrame.")
def no_mutation(s):
    s.expect_no_mutation("stability", FUND.copy(), INDICES.copy())
    s.expect_no_mutation("vif_table", INDICES.copy())
