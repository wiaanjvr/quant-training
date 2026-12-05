# Building a research dataset: survivorship and look-ahead bias

Tobias could not wait for Friday. He joined `founders.csv` to the vendor's price file and ran the plan's statistic: the
monthly information coefficient (IC) between the founding family's stake and the next month's return, among
companies whose family owns shares. The result looked spectacular: a mean IC of 0.017 with $t = 2.9$, and the fifth of
companies with the largest family stakes beat the fifth with the smallest by 5.5% a year. Eleanor asked two questions:
which companies were in the data, and on which day could anyone have known each number? This lesson answers both.

## Survivorship: the companies that are missing

`vendor_prices.csv` holds 1,858 companies: those still listed on 30 October 2026. The research database has 2,000; the
other 142 were taken over, withdrew or failed during the period, and a vendor that sells "the current universe" has
quietly deleted their history. A backtest on it trades only companies that it already knows will survive. The
research manifest measures the damage: the average monthly return of every company-month is 0.739%, of the survivors'
0.861%.

Survivorship bias is worse than that average suggests when the companies that disappear are not a random sample. In
the founder data, a third of the companies that later failed were founder-led at the start, against a fifth of those
that survived. Delete the failures and a founder signal loses its worst months first.

A **point-in-time universe** fixes it: at each month end $t$, every company listed on $t$, whatever happened to it
later, and in the month it delists, its **delisting return** (its last close over the previous month end's, from
c4_definitions.md section 10). `research_panel.parquet` is built that way: one row per company and formation month end,
`survivor` saying whether the company lasted to October 2026.

## Look-ahead: two clocks

A5.6 gave every fact two clocks: when it was **true** and when the firm **knew** it. `founders.csv` keeps both.

| Row | `effective_on` | `published_on` |
|---|---|---|
| the family's stake at a year end | 31 December | the annual report, a median of 65 days later |
| a founder stepping down | the day it happened | the next annual report: a median of 235 days later |
| a newly listed company | the listing day | the same day, in the prospectus |

Joining on `effective_on` is **year-end dating**: on 2 January it uses a stake that nobody will publish until March. It
looks harmless, but the family's year-end stake carries information about the year that has just ended (C8.3 and C8.4
will show what), and every month from January to March uses it before the market could. The vendor's fundamentals
make the same mistake twice: stamped at `period_end` and restated with corrections published months or years later.

The rule for a date $t$ is the one C4.8 used for filings: among a company's rows with `published_on` $\le t$, the one
with the latest `effective_on`. In this file every company's rows are published in the order they became true, so
the latest **published** row is the one in force, and pandas can do it in one as-of join:

```python
left = panel.sort_values("date")
right = founders.sort_values(["published_on", "effective_on"])
joined = pd.merge_asof(left, right[["company_id", "published_on", "founder_ceo", "founder_stake"]],
                       left_on="date", right_on="published_on", by="company_id")
```

`merge_asof` takes, for each left row, the last right row whose key is at or before the left key, within the same
`company_id`. It needs both sides sorted by their keys, and it reorders the rows, so restore the panel's order if the
caller expects it. Sort the founder rows by `effective_on` as well: a founder's step down and the year-end stake are
often published in the same annual report, on the same day, and the later state must come last. A company with no published row yet gets NaN: unknown, not zero. In SQL the same rule is a
correlated subquery:

```sql
SELECT p.date, p.company_id, f.founder_stake
FROM panel AS p
LEFT JOIN founders AS f
  ON f.company_id = p.company_id
 AND f.published_on = (SELECT MAX(g.published_on) FROM founders AS g
                       WHERE g.company_id = p.company_id AND g.published_on <= p.date)
```

## Measuring each trap

Fix one statistic (the plan's IC) and change one thing at a time:

| Universe | Founder data dated by | Mean IC | $t$ |
|---|---|---|---|
| survivors only | `effective_on` (Tobias's test, in US dollars) | 0.018 | 3.1 |
| survivors only | `published_on` | 0.013 | 2.3 |
| every company | `effective_on` | 0.016 | 2.7 |
| every company | `published_on` (point in time) | 0.010 | 1.8 |

Survivorship alone adds about 0.003 to the IC and look-ahead alone about 0.005; together they account for the whole
gap, and the honest result is not significant even at 1.96, let alone at the plan's hurdle. Fixing one trap is not
enough. These figures describe this simulated market; they are not evidence about real founders.

## The look-ahead auditor

A dataset that uses the future often looks perfectly ordinary. The firm's test is mechanical: compute the result on
the full history, then again on the history cut off at a date $t$, with every dated input cut too (founder rows by
`published_on`, prices by date). Anything reported for $t$ must not change. A join on `effective_on` fails it at once:
cut at $t$, the rows published after $t$ are gone, and the value for $t$ moves. The checks run this auditor on your join.

## The caveat

A point-in-time dataset removes the biases you know about. It cannot tell you that a publication date is itself
right, that a company missing from every file ever existed, or that a vendor's "as published" history was not quietly
cleaned. Clean data is necessary, not sufficient: the IC of 0.010 is honest, and it is still only an estimate from 65
months of one market.
