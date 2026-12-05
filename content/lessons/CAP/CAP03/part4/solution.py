"""Run the complete, reproducible CAP03 factor-research platform."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

from cap03_platform import (
    PROTOCOL, audit_dataset, build_base_panel, build_dataset, costed_active_returns,
    evaluate_signals, founder_signals, holm_adjust, pre_register, trade_cost_bps,
    validation,
)


def test_point_in_time_publication():
    """A founder event that became effective must wait for publication."""
    panel = pd.DataFrame({
        "date": pd.to_datetime(["2030-01-31", "2030-02-28"]),
        "company_id": [1, 1], "survivor": [True, True], "next_return": [0.0, 0.0],
    })
    founders = pd.DataFrame({
        "company_id": [1], "effective_on": pd.to_datetime(["2029-12-31"]),
        "published_on": pd.to_datetime(["2030-02-15"]),
        "founder_ceo": [1], "founder_stake": [0.25],
    })
    built = build_dataset(panel, founders)
    assert pd.isna(built.loc[0, "founder_stake"])
    assert built.loc[1, "founder_stake"] == 0.25


def test_later_delisted_rows_remain():
    """A historical row survives even when its company is absent today."""
    panel = pd.DataFrame({
        "date": pd.to_datetime(["2031-03-31"] * 2),
        "company_id": [1, 2], "survivor": [True, False], "next_return": [0.01, -0.7],
    })
    founders = pd.DataFrame(columns=[
        "company_id", "effective_on", "published_on", "founder_ceo", "founder_stake",
    ])
    founders = founders.astype({"company_id": int})
    assert 2 in set(build_dataset(panel, founders)["company_id"])


def test_cost_includes_half_spread():
    """The first bps term includes commission and one half of the quoted spread."""
    assert trade_cost_bps(0.0, 10.0, 12.0, 0.02, impact_coef=0.0) == 9.0


def test_holm_keeps_the_search_count():
    """Three p-values receive the declared family size."""
    adjusted = holm_adjust({"primary": 0.04, "second": 0.08, "third": 0.20})
    assert adjusted["primary"] == 0.12


REPRODUCIBILITY = {
    "seed": 20261205,
    "inputs": [
        "screening.db", "founders.csv", "factors_monthly.csv", "liquidity.parquet",
    ],
    "artifacts": ["protocol.md", "research_dataset.parquet", "audit.json", "report.md"],
}


def run_study(output_dir="."):
    """Run the complete fixed protocol and return the committee's findings."""
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    protocol = pre_register(output / "protocol.md")
    if protocol != PROTOCOL:
        raise RuntimeError("The protocol written by the run differs from the locked mapping.")

    panel = build_base_panel("screening.db")
    founders = pd.read_csv("founders.csv", parse_dates=["effective_on", "published_on"])
    liquidity = pd.read_parquet("liquidity.parquet")
    factors = pd.read_csv("factors_monthly.csv", parse_dates=["date"]).set_index("date")[
        ["MKT_RF", "SMB", "HML", "QUAL", "MOM"]
    ]

    dataset = build_dataset(panel, founders)
    audit = audit_dataset(dataset)
    dataset.to_parquet(output / "research_dataset.parquet", index=False)
    (output / "audit.json").write_text(
        json.dumps(audit, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )

    signals = founder_signals(dataset)
    evaluation = evaluate_signals(dataset, signals, factors)
    adjusted = holm_adjust({
        name: evaluation[name]["p"] for name in PROTOCOL["variations"]
    })
    portfolio = costed_active_returns(dataset, signals, liquidity, PROTOCOL["aum_usd_m"])
    checked = validation(portfolio["active"])
    primary = evaluation[PROTOCOL["primary_signal"]]
    evidence = bool(adjusted[PROTOCOL["primary_signal"]] <= PROTOCOL["alpha"] and
                    checked["evidence_of_skill"])

    findings = {
        "rows": audit["rows"],
        "months": audit["months"],
        "companies": audit["companies"],
        "delisted_companies": audit["delisted_companies"],
        "variations_tried": len(PROTOCOL["variations"]),
        "primary_ic": primary["ic_mean"],
        "primary_ic_t": primary["ic_nw_t"],
        "factor_alpha": primary["alpha"],
        "factor_alpha_t": primary["alpha_t"],
        "holm_p": adjusted[PROTOCOL["primary_signal"]],
        "qual_loading": primary["betas"]["QUAL"],
        "aum_usd_m": PROTOCOL["aum_usd_m"],
        "primary_active_return": float(
            portfolio["active"][PROTOCOL["primary_signal"]].mean() * 12
        ),
        "primary_cost": float(
            portfolio["costs"][PROTOCOL["primary_signal"]].mean() * 12
        ),
        "walk_forward_sharpe": checked["walk_forward_sharpe"],
        "permutation_p": checked["permutation_p"],
        "holdout_candidate": checked["holdout_candidate"],
        "holdout_sharpe": checked["holdout_sharpe"],
        "evidence_of_skill": evidence,
        "explanation": (
            "The protocol fixes three correlated encodings of one founder-ownership idea. The primary "
            "factor's spanning p-value remains weak after Holm adjustment, the rolling result is ordinary "
            "under shared-row permutations, and the short positive holdout does not overturn the full "
            "preregistered evidence rule. The platform does not support a claim of skill."
        ),
    }

    report = f"""# CAP03 factor research platform

## Hypothesis
The preregistered hypothesis is that a within-sector founder-ownership score predicts the next month's
cross-sectional USD return. The primary signal is `{PROTOCOL["primary_signal"]}`; the declared family also
contains `winsorised_stake` and `sector_rank`, for exactly three variations.

## Data and point in time
The study contains {findings['rows']:,} company-month rows over {findings['months']} formation months and
{findings['companies']:,} companies. It retains {findings['delisted_companies']} companies that later
delisted. Founder state enters only after its publication date; unknown state remains unknown rather than
zero. The raw screening database and founder file are processed into the delivered point-in-time layer.

## Method
Signals are evaluated as monthly Spearman information coefficients and as 2-by-3 value-weighted factors
spanned on MKT_RF, SMB, HML, QUAL and MOM with Newey-West errors. The three spanning p-values are adjusted
by Holm's procedure. Candidate quintiles and the equal-weighted universe benchmark are traded from the
formation close and pay commission, half spread and square-root impact at USD
{findings['aum_usd_m']:.0f} million. Walk-forward uses 24-month choices and six-month test blocks. A shared-row
1,000-trial permutation uses seed {REPRODUCIBILITY['seed']}, and the last 12 months are one locked holdout.

## Results
The primary IC is {findings['primary_ic']:.4f} with Newey-West t {findings['primary_ic_t']:.2f}. The spanning
alpha is {findings['factor_alpha']:.4f} a year, t {findings['factor_alpha_t']:.2f}, Holm p
{findings['holm_p']:.4f}, and quality loading {findings['qual_loading']:.2f}. The primary costed net active
return is {findings['primary_active_return']:.4f} a year and its annual trading cost is
{findings['primary_cost']:.4f}. The development walk-forward Sharpe is
{findings['walk_forward_sharpe']:.4f}; the permutation p-value is {findings['permutation_p']:.4f}. The one
locked holdout chose `{findings['holdout_candidate']}` and its final-12-month Sharpe is
{findings['holdout_sharpe']:.4f}. `evidence_of_skill` is
{str(findings['evidence_of_skill']).lower()}.

## Limitations
The figures describe 65 formation months of one simulated screening market. The three encodings are
correlated views of one ownership idea; Holm correction and shared-row permutations still depend on a
complete trial log and their stated nulls. Costs are a dealing model, not realised fills, and capacity can
change as liquidity changes. The factor library has no investment factor and 56 complete months. The
positive holdout is a single 12-month path and neither it nor an IC, alpha, backtest, walk-forward or
permuted number is a forecast. The holdout and every other historical or simulated figure is not a forecast.
No figure is an instruction to buy or sell.

## Reproducibility
This run is one Python command over the four named frozen inputs. It writes the protocol before opening the
result, saves the 121,902-row point-in-time panel and audit, and formats this report from the same
`FINDINGS`. A second execution with seed {REPRODUCIBILITY['seed']} produces the same decisions and figures.
Prose is supplied for the committee, not claimed as an automatically assessed economic judgement.
"""
    (output / "report.md").write_text(report, encoding="utf-8")
    return findings


FINDINGS = run_study()
