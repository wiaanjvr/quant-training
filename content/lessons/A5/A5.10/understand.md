# Data quality

On 25 June the vendor's feed closed Highveld Utilities at 337.07, and then closed it at 337.07 again on
each of the next five days. The repeated price went into the database, onto the valuation and onto a
client's statement, and sat there for nine days until the client asked Camille why their holding had not
moved. Every load that week succeeded. Nothing was checking whether what it loaded was plausible, and a
pipeline that only checks whether files arrive will load a wrong number as calmly as a right one.

## Checks as code, failures as rows

A data quality check is a query whose rows are the failures. No rows means it passed; anything else is a
list someone can act on, with the date and ticker already attached. Written as code, a check runs every
morning, costs nothing to repeat, and gives the same answer whoever runs it. Five dimensions cover most
of what goes wrong:

| Dimension | Question | Failure query, in outline |
|---|---|---|
| Completeness | is everything there? | expected keys anti-joined with actual; `close IS NULL` |
| Uniqueness | is anything there twice? | `GROUP BY date, ticker HAVING COUNT(*) > 1` |
| Validity | is every value possible? | `close <= 0 OR volume < 0` |
| Freshness | is it current, and still moving? | latest date per ticker; runs of identical closes |
| Referential integrity | does every reference point at something? | `LEFT JOIN securities ... WHERE securities.ticker IS NULL` |

### Completeness needs a definition of "everything"

You cannot select the missing rows from the table that lacks them. Build what should exist, then
anti-join (A5.2). Here that is every weekday times every ticker; the market has no holidays:

```sql
WITH RECURSIVE days(day) AS (
    SELECT MIN(date) FROM feed_prices
    UNION ALL
    SELECT date(day, '+1 day') FROM days WHERE day < (SELECT MAX(date) FROM feed_prices)
)
SELECT d.day, t.ticker
FROM days AS d CROSS JOIN (SELECT DISTINCT ticker FROM feed_prices) AS t
WHERE strftime('%w', d.day) NOT IN ('0', '6')          -- 0 is Sunday, 6 Saturday
  AND NOT EXISTS (SELECT 1 FROM feed_prices AS f WHERE f.date = d.day AND f.ticker = t.ticker);
```

SQLite keeps dates as text and does arithmetic with `date()` and `strftime()`; PostgreSQL has a date type
and `generate_series`. Taking the calendar from the dates the feed happens to contain would miss a day
the vendor skipped entirely.

### Freshness: runs, not repeats

A close equal to yesterday's is normal. Six in a row is not. Number the runs with the gaps-and-islands
technique: flag each row whose close differs from the previous one (`LAG`, A5.5), and a running sum of
the flags gives every run its own number:

```sql
SUM(CASE WHEN close = LAG_close THEN 0 ELSE 1 END)
    OVER (PARTITION BY ticker ORDER BY date ROWS UNBOUNDED PRECEDING) AS run
```

Group by ticker and run, and keep the long ones. A NULL close compares as unknown, so it starts a new run.

### Calibrate on clean data

A check that fails good data trains everyone to ignore it. Choose thresholds by running the check on data
you trust. In this feed's clean history, Queensway Land closed at 6.45 three days running in March, and the
largest genuine one-day move of the twelve shares is 12.4%. A stale threshold of four days and a spike
threshold of 50% catch every planted fault and nothing genuine. Lower either and the checks cry wolf;
raise them and the next fault passes. The same thinking as the outlier rules of A3.7: an error and an
event can look alike, and the rule has to be set where they differ.

## Reconciliation

Checks compare data with rules. **Reconciliation** compares it with an independent source: our book with
the custodian's statement, our prices with a second vendor's. Two steps:

1. **Control totals** first: row counts and summed quantities on each side, and the total the source states
   about itself (a statement's TOTAL line, a file's trailer). Equal totals are necessary, not sufficient:
   errors of 1,000 shares in opposite directions cancel.
2. **Position by position**: a `FULL OUTER JOIN` on the key (SQLite has it from 3.39, as PostgreSQL always
   has), keeping rows whose quantities differ, with a missing side counted as zero. The breaks must add up
   to the difference in the totals; when they do, the reconciliation closes.

Both sides must describe a position the same way first: trimmed tickers, quantities without separators,
repeated lines counted once. Otherwise every cleaning fault becomes a break that is not there.

## Lineage

**Lineage** records where each published row came from: batch, file, line, and the checks it passed.
With it, "where did this price on the statement come from?" is a query rather than an investigation: the
vendor's line, when it arrived, and whether anything flagged it. A published table that carries its
lineage can be defended line by line, and re-checked exactly when a rule changes.

## What checks cannot tell you

A clean report says that no rule you wrote found a problem. A file that is wrong consistently, such as a
price history the vendor forgot to adjust for a split, passes every rule that compares the file with
itself. Only reconciliation against something independent catches that kind of error.
