# Weighted Average Cost of Capital

Tobias's team discounts every company at "about 9 per cent". It is quick, it is consistent, and Tobias suspects it
is quietly wrong in both directions: too low for some companies, so that they look more valuable than they are,
and too high for others, so that good ideas are rejected. The fix is a discount rate built for each company from
the parts lesson C3.2 taught.

## One rate for the whole firm

A company is financed by shareholders and lenders. Its operating cash flows, before anyone is paid, belong to
both, and the return they must earn is the average of what each group requires, weighted by how much each has
provided. That is the **weighted average cost of capital**:

$$
r_{\text{WACC}} = \frac{E}{D + E}\, r_E + \frac{D}{D + E}\, r_D (1 - t)
$$

| Symbol | Meaning |
|---|---|
| $E$ | market value of equity: share price times shares in issue |
| $D$ | value of debt: borrowings, at market value where it can be observed |
| $r_E$ | cost of equity (C3.2) |
| $r_D$ | pre-tax cost of debt (C3.2) |
| $t$ | the tax rate at which interest is deducted |

The debt term carries $(1 - t)$ because interest reduces tax. The **tax shield** lives in the rate, which is why the
cash flows a WACC discounts must be computed **as if the company had no debt** (lesson C3.4).

## The weights: market values, gross debt

Weights describe how investors finance the company **today**, so they use market values. Equity is easy: Blackwater
Logistics (BKL) has 23.4896 million shares at ZAR 82.56 on 30 October 2026, a market value of ZAR 1,939.30 million.
BKL's borrowings do not trade, so their book value, short-term plus long-term debt of ZAR 440.67 million, stands in
for their market value. That is the usual proxy, and a good one when rates have not moved far since the debt was
agreed.

Three choices need stating, because analysts make them differently:

- **Gross debt, not net.** Cash is an asset; the house deals with it once, adding it back when enterprise value is
  bridged to equity value (C3.6), and keeps it out of the weights. Some analysts net it here instead.
- **Borrowings only.** `other_non_current_liabilities_m` mixes provisions, deferred tax and leases. The house WACC
  leaves them out, and the bridge in C3.6 deals with leases explicitly.
- **Book equity never.** Equity's book value is an accounting residue. BKL's is ZAR 688.54 million, about a third
  of what investors would have to pay for the shares.

```python
equity, debt = 82.56 * 23.4896, 64.45 + 376.22     # ZAR millions
w_e, w_d = equity / (equity + debt), debt / (equity + debt)   # 0.815, 0.185
```

## BKL's WACC, part by part

| Part | Source | BKL |
|---|---|---|
| $r_f$ | rand 10-year yield, annual effective (C3.2) | 0.09397 |
| $r_E$ | $r_f + 1.30 \times 0.05$ | 0.15897 |
| $r_D$ | rand 10-year plus an A-rated spread, annual effective | 0.10814 |
| $t$ | FY2025 tax expense over pre-tax income | 0.26494 |
| $r_{\text{WACC}}$ | the formula | 0.14425 |

BKL has no bonds of its own, so its cost of debt needs a proxy. The house rule rates a company by its **interest
cover**, operating profit over interest expense: 6.5 or more is A, 4 to 6.5 is BBB, 2 to 4 is BB, below 2 is B. It
reproduces the actual rating of 16 of the 20 companies in `bonds.csv` that have one. Each rating takes a house
spread close to the median spread of the firm's bonds with that rating: 1.35 points for A, 1.65 for BBB, 3.40 for BB and 4.80 for B, added to
the quoted 10-year yield before converting to annual effective. BKL's cover is 7.2: A. Its accounts, interest
expense over average debt, suggest 5.1 per cent, below the rand government's own rate; as with Yarrow, that is
history, not a price.

## What "about 9 per cent" does

At its own rate, BKL is worth what its cash flows are worth at 14.4 per cent. At 9 per cent, a perpetuity growing at
5 per cent is worth $1 / (0.09 - 0.05) = 25$ times next year's cash flow; at 14.4 per cent, $1 / 0.094 = 10.6$ times.
The flat rate more than doubles the value of every rand of BKL's cash flow. Across the 54 non-financial companies,
house WACCs run from about 5 per cent (low-beta dollar and euro companies) to 14 per cent (high-beta rand ones).
The single rate flatters every rand company and penalises most of the others.

Financial companies are left out of the table altogether. For a bank, deposits and borrowing are the raw material
of the business, not a way of financing it, so a WACC that treats them as capital is meaningless. Banks are valued
on equity cash flows at the cost of equity.

## The pitfalls

**Circularity.** The weights need the market value of equity. For a listed company the price supplies it. For a
private company, or when you value a company in order to judge its price, the equity value is the answer you are
computing, and the WACC depends on it. The consistent answer is a fixed point: a value whose own weights produce
the rate that produces it. Iterate (guess the weights, compute the value, recompute the weights) or solve directly.
Using book weights instead breaks the circle by giving the wrong answer.

**Matching.** A discount rate must match the cash flows it discounts:

| Cash flow | Rate |
|---|---|
| free cash flow to the firm, before interest | $r_{\text{WACC}}$ |
| free cash flow to equity, after interest and borrowing | $r_E$ |
| rand amounts | a rand rate |
| nominal amounts, including inflation | a nominal rate |

Discount equity cash flows at the WACC and you charge too little for a riskier claim; deduct interest from the cash
flows and also put the tax shield in the WACC and you count the benefit of debt twice.

**A rate is not a constant of nature.** BKL's beta reflects its current leverage. Change the capital structure and
the cost of equity changes with it, which is why a "target" structure needs a beta consistent with it. Even done
well, a WACC is an estimate within a point or so either way, and the next lessons show how much value a point moves.
