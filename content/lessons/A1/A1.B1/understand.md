# Briefing: Screener v0

**From:** Tobias Harrow, Head of Research
**For:** the Quant Corner
**Commissioned by:** Eleanor Vale

## The problem

Every Monday the custodian sends a snapshot of the sixty companies Research follows. Before anyone reads an
annual report, an analyst filters that list by hand: nothing too expensive, nothing over-borrowed, only the
sectors under review that week. It takes a morning, it is done slightly differently by each analyst, and it
goes wrong. Last month a company with **no earnings at all** was passed to Eleanor as the cheapest share in
the universe, because a spreadsheet had quietly turned an undefined P/E into a zero.

You are to replace the morning with a tool. This is the first piece of software the investment team will
rely on, so it will be judged the way their own work is judged: on the cases nobody thought to mention.

## The data, as it arrives

The export is a text file, `universe.csv`: one company per line, fields separated by commas. It is in your
workspace, and each part's starter code reads it into a list of text lines for you (reading files yourself
is lesson A1.7). A few lines exactly as they arrive:

```text
ticker,name,sector,currency,price,market_cap_m,eps,pe,pb,roe,dividend_yield,debt_to_equity,one_year_return
ALD,Aldermoor Systems,Technology,USD,66.43,4392.4,3.70,18.0,2.40,0.1338,0.0000,0.39,0.0116
 BWS,Brightwater Software,Technology,GBP,10.59,2009.9,0.32,33.1,8.97,0.2737,0.0000,0.17,-0.0421
HLD,Halcyon Data,Technology,EUR,46.14,4419.9,-1.92,n/a,4.16,-0.1735,0.0000,0.46,0.1844
jnf,Juniper Foods,Consumer Staples,USD,132.57,1467.8,3.93,33.7,9.08,0.2695,0.0116,1.02,0.6991
```

| Field | Meaning |
|---|---|
| `ticker` | exchange ticker, three or four letters |
| `name`, `sector`, `currency` | text; names never contain a comma |
| `price` | last share price, in the listing currency |
| `market_cap_m` | market capitalisation, in millions |
| `eps` | earnings per share; **negative for a loss-making company** |
| `pe` | price divided by EPS; **`n/a` when EPS is not positive** |
| `pb` | price-to-book ratio |
| `roe` | return on equity, as a decimal (`0.1338` is 13.38%) |
| `dividend_yield` | as a decimal |
| `debt_to_equity` | total debt divided by shareholders' equity |
| `one_year_return` | share price return over twelve months, as a decimal |

The custodian's file is not clean, and it is not clean in the same way twice:

- the first line is always a header, never data;
- tickers arrive with stray spaces and in lower case (` BWS`, `jnf`); any field may carry stray spaces;
- an undefined value is written `n/a`, in whatever capitalisation the custodian's system chose that day;
- there are blank lines, some of them empty and some containing only spaces;
- now and then a company appears twice.

## What is to be built

Three parts, delivered in order. Each part's brief states its functions precisely; this is the shape of the
whole.

| Part | Delivers | In one sentence |
|---|---|---|
| 1. Parse | `parse_line`, `parse_universe` | Raw text lines in; a list of clean records out, one dict per company, correctly typed. |
| 2. Screen | `screen`, `rank` | Apply any combination of criteria to the records, then order the survivors. |
| 3. Report | `sector_breakdown`, `median_pe`, `format_report` | Turn a screen's result into an aligned text report with a summary line. |

## Constraints

1. **Undefined is not zero.** A company with no P/E has no P/E. It must never be treated as cheap, never be
   averaged in as nought, and never be printed as `0.0`.
2. **Nothing dropped, nothing invented.** Every company in the export appears exactly once in the parsed
   universe. No function may alter the data it is given: a screen returns a new list and leaves the
   universe as it found it.
3. **Same input, same output.** Orderings are fully specified, including what happens on ties. Two analysts
   running the same screen must get the same report, character for character.
4. **Decimals inside, percentages only on paper.** Returns and ratios stay as decimals until the report
   formats them.
5. **Only what you have.** Plain Python: strings, lists, dicts, sets, loops, functions. No libraries.

## How it will be assessed

Each part is an independent assessment: three hint levels, hidden cases, and no solution to reveal. The
hidden cases are the ordinary awkwardness listed above, plus the boundaries of each rule. If a rule in a
brief says "at most", ask yourself what happens at exactly that value before the checks ask you.

You may solve each part however you see fit. From part 2 onwards the starter code includes the reference
solution to the earlier parts, so you can build on it or keep your own.

## What this tool is for

A screen narrows sixty companies to the handful worth an analyst's week. It does not say that any of them
should be bought. The numbers in the export are a single snapshot, taken on one day, of companies that
happen to be listed today. Keep that in mind when the report looks convincing: the questions at the end of
part 3 will ask what your own output does and does not show.

T.H.
