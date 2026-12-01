# Returns on capital

Two brokers have pitched two banks to Eleanor for the firm's income portfolios. Hawkridge Bank and Selwood
Bank both reported a return on equity of 0.12 in FY2025, to four decimal places. Eleanor's instinct is that
one of them earns its 12% by being a better bank and the other by borrowing more, and that a family
holding the second is taking a risk the headline does not show.

## Return on equity

$$
\text{ROE} = \frac{\text{net income}}{\text{total equity}}
$$

ROE is the profit shareholders earned per unit of the capital that belongs to them. The firm uses
**year-end** equity, as the universe's `roe` column does; some analysts use the average of the opening and
closing balance sheets, which matters when equity changes a lot during the year. Say which you used.

## The DuPont decomposition

ROE can be split into three ratios that multiply back to it exactly, because the extra terms cancel:

$$
\text{ROE} = \underbrace{\frac{\text{net income}}{\text{revenue}}}_{\text{net margin}}
\times \underbrace{\frac{\text{revenue}}{\text{total assets}}}_{\text{asset turnover}}
\times \underbrace{\frac{\text{total assets}}{\text{total equity}}}_{\text{equity multiplier}}
$$

- **Net margin**: how much of each unit of revenue becomes profit (lesson C2.1).
- **Asset turnover**: how much revenue each unit of assets produces.
- **Equity multiplier**: how many units of assets each unit of equity supports, the rest being funded by
  liabilities. It is leverage, measured on the whole balance sheet.

The first two multiplied together are the **return on assets**, $\text{ROA} = \text{net income} / \text{total
assets}$: how good the business is at earning on everything it controls. The third is how far that return
is stretched across the shareholders' slice. Use year-end figures for both assets and equity, or the
product will not equal the ROE.

| FY2025 | Net margin | Asset turnover | ROA | Equity multiplier | ROE |
|---|---:|---:|---:|---:|---:|
| Hawkridge Bank | 0.2500 | 0.0600 | 0.0150 | 8.0 | 0.1200 |
| Selwood Bank | 0.2000 | 0.0375 | 0.0075 | 16.0 | 0.1200 |

(These two banks are constructed for the lesson, with round numbers, so that their ROEs are exactly equal.)

Hawkridge earns twice the return on its assets. Selwood matches its ROE by running twice the balance sheet
on the same equity.

## Why leverage changes the risk, not only the return

Losses on assets fall first on equity. If a bank's assets lose a fraction $x$ of their value, its equity
loses $x$ times the equity multiplier:

$$
\text{share of equity lost} = x \times \frac{\text{total assets}}{\text{total equity}}
$$

A 3% loss on loans (a bad recession) costs Hawkridge 24% of its equity and Selwood 48%. A 6.25% loss wipes
Selwood out entirely; Hawkridge could absorb 12.5%. The two banks report the same ROE in good years and are
not remotely the same investment.

## Return on invested capital

ROE mixes how good the business is with how it is financed. **Return on invested capital** removes the
financing:

$$
\text{ROIC} = \frac{\text{NOPAT}}{\text{invested capital}}, \qquad
\text{NOPAT} = \text{EBIT} \times (1 - t), \qquad
\text{invested capital} = \text{total equity} + \text{net debt}
$$

NOPAT, net operating profit after tax, is what the business would earn with no debt: operating profit,
taxed at the company's rate $t$ (tax expense over pre-tax income, and 0 when there is no pre-tax profit, as
in C2.3). Invested capital is all the money lenders and shareholders have put into the operations, net of
the cash sitting idle. Year-end figures again.

```python
both = income.merge(balance, on=["ticker", "fiscal_year", "currency"])
t = (both["tax_expense_m"] / both["pre_tax_income_m"]).where(both["pre_tax_income_m"] > 0, 0.0)
nopat = both["operating_profit_m"] * (1 - t)
invested = both["total_equity_m"] + both["short_term_debt_m"] + both["long_term_debt_m"] - both["cash_m"]
both["roic"] = nopat / invested
```

Tamar Homeware in FY2025: NOPAT of 75.88m on invested capital of 605.42m, a ROIC of 0.1253, against an ROE
of 0.1364. Where ROE is well above ROIC, debt is doing part of the work. For a bank ROIC means nothing: its
debt and deposits are the raw material of the business, not a way of financing it.

## Reinvestment and capital allocation

A company's profits can be paid out or reinvested. What reinvestment is worth depends on what it earns:

$$
\text{reinvestment rate} = \frac{\text{increase in invested capital}}{\text{NOPAT}}, \qquad
\text{growth in NOPAT} \approx \text{reinvestment rate} \times \text{ROIC on the new capital}
$$

The return on the **new** capital, the incremental ROIC, is $\Delta\text{NOPAT} / \Delta\text{invested
capital}$ over a period. A company reinvesting all its profit at 4% grows slowly and destroys value if its
investors could earn 8% elsewhere; one reinvesting half at 30% compounds quickly. Capital allocation is the
management decision between those options: invest, acquire, pay dividends, buy back shares or repay debt.
It is the single most important thing a fundamental investor judges a management team on.

The grouped view shows the pattern across the universe:

```python
fy = both[both["fiscal_year"] == 2025].merge(securities[["ticker", "sector"]], on="ticker")
fy.groupby("sector")[["roe", "roic"]].median()
```

Ratios are unitless, so medians across currencies are fine; money is not, and is never added across them.

## Caveats

Returns on capital use accounting book values. Old assets depreciated to little flatter ROIC; acquisitions
add goodwill that depresses it; buy-backs shrink equity and lift ROE without the business changing at all.
A high return over the past five years says what management achieved with that capital, not what the next
investment will earn.
