# Financial statement forecasting

Tobias's forecasts live in a spreadsheet with forty tabs. Revenue growth is typed into one cell, margins
into others, and the balance sheet balances for two years and then, in year three, stops: total assets
exceed liabilities and equity by a few million and nobody can find where. Every number he publishes rests
on that spreadsheet. He wants a model that is **driven** by a few stated assumptions, **linked** so that it
cannot fail to balance, **tested** so that it stays that way, and **honest** about how wrong forecasts
usually are.

## Drivers, not numbers

A driver-based forecast never types in a future revenue or a future profit. It types in the assumptions
that produce them, and lets arithmetic do the rest:

| Driver | Produces |
|---|---|
| revenue growth $g_t$ | revenue: $R_t = R_{t-1}(1 + g_t)$ |
| gross margin, operating expense ratio | cost of sales, operating expenses, EBITDA |
| D&A, as a share of revenue or of opening PP&E | operating profit |
| interest rate on opening debt | interest expense |
| tax rate | tax, zero on a loss |

Every assumption is visible and arguable, and a change to one flows through everything else. With NumPy the
whole revenue path is one line, because compounding is a cumulative product:

```python
growth = np.array([0.06, 0.05, 0.04])
revenue = 1203.22 * np.cumprod(1 + growth)    # three years of revenue, no loop
```

## Linking the three statements

The income statement, cash flow statement and balance sheet are three views of one set of transactions, so
a forecast must move them together:

1. **Net income** flows into equity, less any dividends: $E_t = E_{t-1} + NI_t - \text{Div}_t$.
2. **Working capital** follows from days: receivables $= R_t \times \text{DSO}/365$, inventory and payables
   from cost of sales. Their change is a cash flow: more receivables means cash not yet collected.
3. **Fixed assets** roll forward: $\text{PP\&E}_t = \text{PP\&E}_{t-1} + \text{capex}_t - \text{D\&A}_t$.
4. **Operating cash flow** is net income, plus D&A (no cash left), minus the increase in working capital:
   $\text{CFO}_t = NI_t + \text{D\&A}_t - \Delta(\text{receivables} + \text{inventory} - \text{payables})$.
5. **Cash** is last year's cash plus every cash flow: operations, minus capex, minus dividends, minus debt
   repaid.

Cash is the **balancing item**: it is never typed in, it is whatever the cash flows leave. If every flow is
recorded once, on both statements it touches, then

$$
\text{cash} + \text{receivables} + \text{inventory} + \text{PP\&E} = \text{payables} + \text{debt} + \text{equity}
$$

holds every year, to the cent, by construction. When a model fails to balance, some flow touched one
statement and not the other: a dividend taken from cash but not from equity, depreciation added back to
cash flow but never taken off PP&E. Tobias's year-three gap is exactly that kind of error.

Charging interest on **opening** debt avoids a circular reference (interest depends on debt, debt on cash,
cash on interest), at a small cost in accuracy that is far below the forecast's real uncertainty.

## Tests that keep it linked

A balance check is a test that runs on every forecast. Write it, and others, as functions, so that a change
that breaks a link fails loudly:

```python
def test_balance_sheet_balances():
    model = three_statement(OPENING, DRIVERS, [0.05, 0.05, 0.05])
    assert (model["balance_check"].abs() < 1e-9).all()
```

Good tests pin down the links one at a time: equity grows by net income less dividends; PP&E moves by capex
less D&A; with zero growth and unchanged days, working capital does not move. A test that only checks "the
output is a DataFrame" would pass a broken model.

## Humility: how wrong forecasts usually are

A perfectly linked model can still be badly wrong, because its drivers are guesses. Before trusting a
forecast, ask how well simple forecasts have done on similar companies: the **base rate**.

In this universe, forecasting next year's revenue by assuming last year's growth continues misses by about
4% for the typical company, and that is the most predictable line in the accounts. Profit, which is revenue
minus nearly as large a number of costs, is far harder: a 4% error in revenue on a 10% margin business can
be a 40% error in profit. Forecasting with the typical company's growth, rather than this company's, does
about as well: a company's own recent growth is less informative than it feels.

Two rules follow. Use only what was known when the forecast was made: a "forecast" of FY2025 that uses the
FY2025 median growth is not a forecast. And quote a forecast as a range, with the width that history says it
deserves.

## The caveat

A model that balances is internally consistent; it is not therefore correct. The balance check tests the
plumbing, never the assumptions. The most dangerous forecast is the one whose precision, four decimal
places from a perfectly linked model, makes its readers forget that every number in it began as a guess.
