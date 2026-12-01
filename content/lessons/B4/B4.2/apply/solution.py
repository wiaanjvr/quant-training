import numpy as np
import pandas as pd


def active(table):
    """Annual active returns (fund minus benchmark, decimals) of a table of fund-years."""
    return table["fund_return"] - table["benchmark_return"]


def survivorship_report(database, archive):
    """The database's average active return against the population's (database plus closed funds).

    Every fund-year counts once. Returns a dict of decimals: database_average, population_average, bias,
    population_se and survival_rate.
    """
    everyone = pd.concat([database, archive], ignore_index=True)
    sample_active, all_active = active(database), active(everyone)
    return {
        "database_average": float(sample_active.mean()),
        "population_average": float(all_active.mean()),
        "bias": float(sample_active.mean() - all_active.mean()),
        "population_se": float(all_active.std() / np.sqrt(len(all_active))),
        "survival_rate": database["fund_id"].nunique() / everyone["fund_id"].nunique(),
    }


database = pd.read_csv("fund_database.csv")
archive = pd.read_csv("closed_funds.csv")
for key, value in survivorship_report(database, archive).items():
    print(f"{key:<20}{value: .5f}")
