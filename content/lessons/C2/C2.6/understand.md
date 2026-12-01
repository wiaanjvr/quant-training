# Valuation multiples

Tobias's Materials screen sorts the six companies by P/E, lowest first, and every Monday it puts **Tarn
Steel** at the top. Tarn Steel is not cheap. It lost GBP 69.37 million in FY2025, so its P/E is about
$-21$, and minus twenty-one is the smallest number in the column. Three years ago the opposite mistake
was waiting: in November 2023, on its record FY2022 profits, the same steelmaker traded at about five
times earnings, one of the lowest P/Es in the sector. Its profits then fell by more than four fifths in a
year.

A multiple is a price divided by one year's measure of what the buyer gets. Used carefully it is the
fastest way to compare companies; used carelessly it ranks losses as bargains and peaks as value.

## Two prices: equity and the whole business

**Market capitalisation** is the price of the equity: the share price times the shares in issue.

$$
\text{market cap} = P \times N
$$

Here $N$ is `shares_year_end_m` from the balance sheet of the year you use, and the result is in millions
of the listing currency. A buyer of the *whole business* also takes on its debt and gets its cash, so the
price of the business is the **enterprise value**:

$$
\text{EV} = \text{market cap} + \text{net debt}, \qquad
\text{net debt} = \text{short-term debt} + \text{long-term debt} - \text{cash}
$$

A company with more cash than debt has negative net debt, and an EV below its market cap. Match the
numerator to the denominator: earnings belong to shareholders, so they go with market cap; EBITDA is
earned for lenders and shareholders together, so it goes with EV.

## P/E and earnings yield

$$
\text{P/E} = \frac{\text{market cap}}{\text{net income}}, \qquad
\text{earnings yield} = \frac{\text{net income}}{\text{market cap}}
$$

A **trailing** P/E uses the last reported year; a **forward** P/E uses a forecast of next year's, which is
only as good as the forecast. Dividing market cap by net income on year-end shares is the same as dividing
the price by earnings per share *on year-end shares*. The reported `eps_basic` divides by the weighted
average number of shares and is rounded to cents, so `close / eps_basic` can differ by a few per cent for a
company whose share count moved. Pick one definition and say which.

What does a P/E of 20 imply? An earnings yield of 0.05. If profits never grew and were all paid out, an
owner would earn 5% a year. Compare that with a government bond yield of about 4%: a P/E of 20 is a bet
that profits will grow, and a P/E of 40 is a much bigger bet.

The earnings yield has one great advantage for a screen. It passes smoothly through zero: a loss gives a
**negative** yield, which sorts to the bottom, where a loss belongs. P/E explodes as profits approach zero
and changes sign when they become a loss, so a loss-maker's P/E must be treated as **undefined** (`NaN`),
never ranked.

```python
pe = {"AMM": 8.6, "TRS": -21.0, "KMP": 17.1}
min(pe, key=pe.get)        # 'TRS': the screen's mistake
```

## P/B and its link to return on equity

$$
\text{P/B} = \frac{\text{market cap}}{\text{total equity}}, \qquad
\text{ROE} = \frac{\text{net income}}{\text{total equity}}
$$

Multiply P/E by ROE and net income cancels:

$$
\text{P/B} = \frac{\text{market cap}}{\text{net income}} \times \frac{\text{net income}}{\text{total equity}} = \text{P/E} \times \text{ROE}
$$

So a low P/B is not a bargain in itself: it is what a low ROE looks like at a sensible P/E. Kestrel Capital
trades at 0.53 times book and earns 7.5% on its equity; Marlow Mutual trades at 2.07 times book and earns
13.4%. P/B is the natural multiple for banks, insurers and property companies, whose assets are mostly
financial or revalued property, so book value means something close to market value. It needs positive
equity: a company with negative equity has no meaningful P/B. (ROE here uses the same year-end equity as
P/B so that the identity holds exactly.)

## EV/EBITDA

$$
\frac{\text{EV}}{\text{EBITDA}}
$$

Two otherwise identical companies, one funded with debt and one with equity, have different P/Es (interest
is deducted before net income) but similar EV/EBITDA. That makes it the multiple of choice for comparing
industrial companies with different balance sheets. It has two blind spots. EBITDA ignores the capital
spending a business needs to stand still, so a capital-hungry company looks cheaper than it is. And for a
**bank or insurer** debt and deposits are the raw material of the business, not its financing: EV/EBITDA
means nothing for Financials, whose EBITDA in this data is a modelling artefact anyway. A company with
negative EBITDA has no EV/EBITDA.

## The traps

| Trap | What goes wrong | The fix |
|---|---|---|
| Losses | A negative P/E ranks as cheapest | P/E undefined; rank on earnings yield |
| Near-zero profits | P/E of 300 drags a sector average | Use the sector **median**, not the mean |
| Cyclical peaks | Peak profits make a low P/E | **Normalised** earnings: average over a cycle |
| One-off gains | A disposal gain inflates one year | Strip it out (lesson C2.8) |
| Wrong pairing | Net income over EV, EBITDA over market cap | Equity measures with market cap, firm measures with EV |
| Wrong template | EV/EBITDA for a bank | P/B for Financials |

A **normalised P/E** divides market cap by average net income over several years, typically a full cycle.
For Tarn Steel, five years of net income average GBP 135.95 million: at today's market cap of GBP 1,458.50
million that is a normalised P/E of about 10.7. Not a bargain, not a disaster: an ordinary price for a
cyclical business in a bad year.

In pandas, `Series.where(condition)` keeps values where the condition holds and leaves `NaN` elsewhere,
which is exactly what "undefined" needs:

```python
pe = (market_cap / net_income).where(net_income > 0)
sector_median = table.groupby("sector")["ev_ebitda"].transform("median")   # skips NaN
```

## The caveat

A multiple is a price, not a value. A company on half its sector's multiple may be a bargain, or may
deserve the discount because it grows more slowly, carries more risk or is about to have a worse year.
The multiple tells you where to look. Reading the accounts tells you what you found.
