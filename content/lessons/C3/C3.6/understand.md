# From enterprise value to equity value

A note on Tobias's desk says that Carrick Freight Lines is worth ZAR 4.2 billion on the firm's DCF, that its
shares trade as if the company were worth 3.1 billion, and that the shares are therefore 35% cheap. Both
numbers are right. The conclusion is wrong, because they measure two different things. The DCF values the
**business**; the share price values **one of several claims on it**. Getting from one to the other is a
short, unglamorous calculation called the bridge, and it is where many valuations quietly go wrong.

## Two values, two sets of owners

A DCF that discounts free cash flow to the firm at the WACC gives the **enterprise value**: what the
operations are worth to everyone who has financed them, lenders and shareholders together. The shareholders
own only what is left after every other claim has been settled, plus anything the company owns that the
cash flows did not include. That residual is the **equity value**.

$$
\text{Equity value} = \text{EV} - \text{borrowings} + \text{cash} - \text{leases} - \text{NCI} + \text{non-operating assets}
$$

| Item | Sign | Why |
|---|---|---|
| Borrowings (short and long term) | minus | Lenders are paid before shareholders. |
| Cash and equivalents | plus | It belongs to the company, and FCFF never counted it. |
| Lease liabilities | minus | A promise to pay for assets, exactly like a loan (see below). |
| Non-controlling interests (NCI) | minus | Minority shareholders of a subsidiary own part of cash flows the DCF counted in full. |
| Associates and other non-operating assets | plus | Assets whose income is not in FCFF, such as a 25% stake accounted for below EBITDA. |

`borrowings - cash` is the net debt you met in C2.2. The bridge is net debt plus the claims and assets a
headline net-debt figure leaves out.

```python
enterprise_value = 4200.0            # ZAR m, from the DCF
equity = enterprise_value - 1050.0 + 240.0 - 310.0 - 95.0 + 60.0
print(equity)                        # 3045.0
```

Carrick's equity is worth ZAR 3,045 million, not 4,200 million. Compared with the market's 3,100 million,
the shares look slightly dear, not 35% cheap.

## Count each claim once, and consistently

The bridge must match the cash flows that produced the enterprise value. The rule is simple: a claim whose
payments were already deducted in FCFF must not be deducted again in the bridge, and a claim whose payments
were not deducted must be.

**Leases** are the usual trap. Under IFRS 16 a lease payment is split into depreciation and interest, so
EBITDA, EBIT and an FCFF built from them are *before* lease payments. The lease liability is then a debt
like any other: subtract it in the bridge and count it as debt in the WACC weights. If an analyst instead
deducts lease payments as an operating cost when forecasting FCFF, the liability has already been paid for
and subtracting it again counts it twice.

The same logic decides the other items. An FCFE valuation (C3.4) discounts cash flow *after* interest and
debt repayments at the cost of equity, so it produces equity value directly: subtracting debt from it would
pay the lenders twice.

## Per share: which shares

Divide the equity value by the shares in issue **at the valuation date**: in the firm's statements,
`shares_year_end_m` on the balance sheet. The income statement's `shares_weighted_m` is the average over the
year, correct for earnings per share (profit was earned across the year) and wrong for a value per share
(the shareholders who own the company today are the ones in issue today). When a company has been issuing
shares, the weighted average is smaller and flatters the value per share.

## Options and the treasury-stock method

Management options are a claim on equity: if the shares are worth more than the strike $K$, the holder will
exercise, pay $K$ and receive a share worth more. The **treasury-stock method** counts the dilution as if the
company used the exercise proceeds to buy back shares at the price $P$. A tranche of $n$ options adds

$$
n\left(1 - \frac{K}{P}\right) \quad \text{shares, when } K < P,
$$

and nothing when it is out of the money. So the diluted share count is
$N + \sum_{K_i < P} n_i (1 - K_i/P)$, where $N$ is the shares in issue.

```python
options = [{"number": 9.0, "strike": 12.0}, {"number": 4.0, "strike": 22.0}, {"number": 3.0, "strike": 31.0}]
price = 25.0
extra = sum(o["number"] * (1 - o["strike"] / price) for o in options if o["strike"] < price)
print(124.0 + extra)    # 129.16: the 31.00 tranche is out of the money
```

Which price? Reported diluted EPS uses the market price. A valuation can use its own value per share
$v$, since that is the price at which you are claiming holders would rationally exercise. Then the
equation has a closed form: for the tranches in the money at $v$, exercise brings in $\sum n_i K_i$ of cash
and $\sum n_i$ new shares, so

$$
v = \frac{E + \sum n_i K_i}{N + \sum n_i},
$$

where $E$ is the equity value. It is the treasury-stock method evaluated at $v$, rearranged. If you believe
the shares are worth more than the market says, options that are out of the money at the market price may be
in the money at your value, and they dilute your answer.

## Carrick, end to end

| Step | ZAR m |
|---|---|
| Enterprise value (DCF) | 4,200.0 |
| less borrowings | 1,050.0 |
| plus cash | 240.0 |
| less lease liabilities | 310.0 |
| less non-controlling interests | 95.0 |
| plus associates | 60.0 |
| **Equity value** | **3,045.0** |
| Diluted shares (m), at the market price of 25.00 | 129.16 |
| **Value per share (ZAR)** | **23.58** |

Divided by the weighted-average 121.5 million shares, the same equity would show 25.06 per share, just above
the price. That is the wrong share count manufacturing a buy signal.

## The caveat a professional adds

The bridge uses book values for debt, leases and minorities, which are proxies for what those claims are
worth. It treats all cash as surplus, though a business needs some to operate. And every item is measured at
the balance-sheet date while the share price moves daily. None of this rescues a 35% gap built on comparing
an enterprise value with a market capitalisation, but all of it is a reason to report the result as an
estimate rather than as a fact.
