import math

import numpy as np
import pandas as pd

from qcheck import check, expect, short

DATABASE = pd.read_csv("fund_database.csv")
ARCHIVE = pd.read_csv("closed_funds.csv")
KEYS = ["database_average", "population_average", "bias", "population_se", "survival_rate"]


def reference(database, archive):
    """From plain arrays: every fund-year counts once."""
    a_db = database["fund_return"].to_numpy(float) - database["benchmark_return"].to_numpy(float)
    a_ar = archive["fund_return"].to_numpy(float) - archive["benchmark_return"].to_numpy(float)
    a_all = np.concatenate([a_db, a_ar])
    sd = math.sqrt(((a_all - a_all.mean()) ** 2).sum() / (len(a_all) - 1))
    funds_db = set(database["fund_id"])
    return {
        "database_average": a_db.mean(),
        "population_average": a_all.mean(),
        "bias": a_db.mean() - a_all.mean(),
        "population_se": sd / math.sqrt(len(a_all)),
        "survival_rate": len(funds_db) / len(funds_db | set(archive["fund_id"])),
    }


def report(s, database, archive, label):
    got = s.call("survivorship_report", database, archive)
    expect.true(isinstance(got, dict), f"`survivorship_report({label})` should return a dict, but it returned {short(got)}.")
    missing = [k for k in KEYS if k not in got]
    expect.true(not missing, f"`survivorship_report({label})` is missing {', '.join(repr(k) for k in missing)}.")
    return got


def compare(s, database, archive, label, keys):
    got, ref = report(s, database, archive, label), reference(database, archive)
    for key in keys:
        expect.close(got[key], ref[key], kind="closed_form", what=f'survivorship_report({label})["{key}"]')


@check("The database's average against the population's, and the bias", concept="stat.population_sample",
       feedback="The population is every fund that existed: the database's funds and the archive's together. Average "
       "the active return (fund minus benchmark) over every fund-year in each set; the bias is the difference.")
def averages(s):
    compare(s, DATABASE, ARCHIVE, "database, archive", ["database_average", "population_average", "bias"])


@check("The standard error of the population average", concept="prob.standard_error",
       feedback="The standard error of a mean is the sample standard deviation (ddof=1) of the observations divided by "
       "the square root of how many there are: here, all the fund-years in both tables.")
def standard_error(s):
    compare(s, DATABASE, ARCHIVE, "database, archive", ["population_se"])


@check("The survival rate counts funds, not fund-years", concept="stat.population_sample",
       feedback="A fund has many rows, one per year. Count distinct `fund_id` values in the database and in both tables "
       "together.")
def survival(s):
    compare(s, DATABASE, ARCHIVE, "database, archive", ["survival_rate"])


@check("Six fund-years by hand: every fund-year counts once", concept="stat.estimators",
       feedback="Weight each fund-year equally in the averages: averaging each fund's years first, and then the funds, "
       "gives a fund with one year the weight of a fund with ten. The survival rate counts funds (two of three here), "
       "not rows.")
def by_hand(s):
    database = pd.DataFrame({"fund_id": ["A", "A", "A", "B", "B", "B"], "year": [2023, 2024, 2025] * 2,
                             "fund_return": [0.12, 0.05, 0.09, 0.10, 0.02, 0.12],
                             "benchmark_return": [0.10, 0.04, 0.08, 0.10, 0.04, 0.08]})
    archive = pd.DataFrame({"fund_id": ["C"], "year": [2023], "fund_return": [0.01], "benchmark_return": [0.10]})
    got = report(s, database, archive, "a seven-row example")
    expect.close(got["database_average"], 0.01, kind="closed_form", what='survivorship_report(example)["database_average"]')
    expect.close(got["population_average"], -0.03 / 7, kind="closed_form", what='survivorship_report(example)["population_average"]')
    expect.close(got["survival_rate"], 2 / 3, kind="closed_form", what='survivorship_report(example)["survival_rate"]')


@check("No closed funds: no bias, and everyone survived", category="edge", concept="stat.population_sample",
       feedback="With an empty archive the sample is the population: the bias is 0 and the survival rate 1. Make sure "
       "an archive with no rows, but the same columns, does not break the stacking.")
def empty_archive(s):
    empty = ARCHIVE.iloc[0:0]
    got = report(s, DATABASE, empty, "database, an empty archive")
    expect.close(got["bias"], 0.0, tol=1e-15, what='survivorship_report(database, empty)["bias"]')
    expect.close(got["survival_rate"], 1.0, tol=1e-15, what='survivorship_report(database, empty)["survival_rate"]')


@check("The columns may come in any order", category="edge", concept="stat.population_sample",
       feedback="Select columns by name, never by position: the archive's export puts them in a different order.")
def column_order(s):
    plain = report(s, DATABASE, ARCHIVE, "database, archive")
    shuffled = report(s, DATABASE, ARCHIVE[["benchmark_return", "year", "fund_return", "fund_id"]],
                      "database, archive with its columns reordered")
    for key in KEYS:
        expect.close(shuffled[key], plain[key], kind="closed_form",
                     what=f'survivorship_report(database, archive with its columns reordered)["{key}"]')


@check("Neither table is changed", category="quality", concept="stat.population_sample",
       feedback="Build the combined table and the active returns as new objects; do not add a column to `database` or "
       "`archive`.")
def no_mutation(s):
    s.expect_no_mutation("survivorship_report", DATABASE.copy(), ARCHIVE.copy())
