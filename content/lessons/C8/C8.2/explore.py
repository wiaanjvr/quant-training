# Explore: the plan's statistic on four datasets. Nothing here is graded.
import pandas as pd

panel = pd.read_parquet("research_panel.parquet")
founders = pd.read_csv("founders.csv", parse_dates=["effective_on", "published_on"])


def join(panel, founders, on="published_on"):
    """The founder row in force at each panel date, dating the founder rows by `on`."""
    right = founders.sort_values([on, "effective_on"])[["company_id", on, "founder_ceo", "founder_stake"]]
    joined = pd.merge_asof(panel.sort_values("date"), right, left_on="date", right_on=on, by="company_id")
    return joined.sort_values(["date", "company_id"]).reset_index(drop=True)


def mean_ic(frame):
    """The mean over months of the Spearman correlation between the family stake and next month's return."""
    family = frame[frame["founder_stake"] > 0]
    ics = family.groupby("date").apply(lambda g: g["founder_stake"].corr(g["next_return"], method="spearman"),
                                       include_groups=False)
    return ics.mean()


clean = join(panel, founders, on="published_on")
ic_clean = mean_ic(clean)
print(f"Point in time, every company: mean IC {ic_clean:.4f} over {clean['date'].nunique()} months")
