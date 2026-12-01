# Per-share measures

Several of the firm's income-seeking families hold Cinder Gas (CDG), a South African gas producer, for its
dividend: 6.119 rand a share on a price of 85.58, a yield of 7.15%. Camille Laurent's clients rely on that
income to live on. Her question is the one every income investor should ask: is the dividend paid from the
cash the business makes, or from money it borrows?

## Earnings per share

Shareholders own the company one share at a time, so profit is also reported per share:

$$
\text{basic EPS} = \frac{\text{net income}}{\text{weighted average shares in issue}}
$$

The **weighted average** counts each share for the part of the year it existed. In this data it is the
mean of the opening and closing share counts, `shares_weighted_m`, and `eps_basic` is net income divided by
it, rounded to the cent. The universe file and `fundamentals.csv` use a simpler figure, net income over
**year-end** shares. The two differ whenever the share count moved during the year:

| Cinder Gas FY2025 | Shares (m) | EPS (ZAR) |
|---|---:|---:|
| basic, weighted average (`eps_basic`) | 10.4397 | 10.84 |
| year-end shares (the universe's `eps`) | 10.1168 | 11.19 |

Cinder Gas bought back shares all year, so the year-end count is lower than the average and year-end EPS is
3% higher. Neither is wrong; mixing them is. Compare EPS across companies and years on one definition.

**Diluted EPS** adds the shares that could be created from options, warrants and convertible bonds. Under
the **treasury stock method**, options with exercise price $K$ are assumed exercised when the average share
price $\bar{P}$ is above $K$, and the cash received is assumed to buy back shares at $\bar{P}$. The net new
shares are

$$
\text{extra shares} = \text{options} \times \left(1 - \frac{K}{\bar{P}}\right) \quad \text{when } \bar{P} > K,
\quad \text{otherwise } 0
$$

and diluted EPS divides net income by the weighted shares plus the extra shares. Options under water add
nothing, and when net income is negative, extra shares would make the loss per share smaller, so diluted EPS
is then the same as basic.

## Dividends

The data's `dividend_per_share` (DPS) is the dividend **declared** for a fiscal year, paid early in the
following year. So FY2024's dividend is the cash in FY2025's `dividends_paid_m`: DPS times the shares in
issue at the end of FY2024.

| Measure | Formula | Cinder Gas FY2025 |
|---|---|---:|
| dividend yield | DPS / share price | 0.0715 |
| payout ratio | DPS / EPS | 0.564 |
| earnings cover | EPS / DPS | 1.77 |
| free cash flow cover | `free_cash_flow_m` / dividends paid in the year | 1.53 |

The yield uses the universe price of 30 October 2026, after FY2025's accounts were published on 1 March
2026: never set a fiscal year's dividend beside a price from before its accounts were known. Earnings cover
asks whether profit could pay the dividend; **free cash flow cover** asks whether cash did. Profit is an
opinion and cash a fact (C2.3), and a dividend is paid in cash. Cover below 1 means the dividend took more
cash than the business freed up that year, so the rest came from the cash balance, from borrowing or from
selling something.

```python
flows = cash_flow[cash_flow["ticker"] == "CDG"].set_index("fiscal_year")
paid = -flows["dividends_paid_m"]                       # positive: cash out to shareholders
cover = flows["free_cash_flow_m"] / paid
```

## Buy-backs

A buy-back returns cash by purchasing shares, which reduces the share count. In `shares_issued_repurchased_m`
buy-backs are negative. Cinder Gas spent 47.99m on its shares in FY2025 and has cut its share count from
12.63m to 10.12m since FY2021, so each remaining share owns about 25% more of the company:

$$
1 + g_{\text{EPS}} = \frac{1 + g_{\text{net income}}}{1 + g_{\text{shares}}}
$$

When shares fall, EPS grows faster than profit, or here falls more slowly: Cinder Gas's net income fell 46%
from FY2021 to FY2025 and its basic EPS 35%. A buy-back is a capital allocation decision (C2.4): it is good
for remaining owners when the shares are bought below what they are worth, and bad when they are bought
dear, or with borrowed money the business cannot spare.

The test for Camille's question adds both kinds of payout together:

$$
\text{free cash flow after payouts} = \text{FCF} - \text{dividends paid} - \text{buy-backs}
$$

In FY2025 Cinder Gas's free cash flow covered its dividend 1.53 times, but not the dividend and the
buy-backs together: 100.89 - 65.86 - 47.99 = -12.96m, in a year when it borrowed a net 30.59m.

## Yield is not return

A dividend yield is one part of total return (C1.1). Cinder Gas's price fell from 98.25 to 85.58 rand over the
year to 30 October 2026; with the 6.119 dividend paid in between, a holder's total return was about -6.7%,
not +7%. A high yield often reflects a falling price, which is the market doubting the dividend.

## Caveats

- **Splits and other corporate actions** change every per-share figure. After a 2-for-1 split the EPS and DPS
  halve and the history is restated so that every year is per today's share; a client's income does not
  change. Compare per-share series only once they are on the same basis.
- Banks' and insurers' free cash flow in this template is a model quantity, so their FCF cover means little.
- One year's cover can be flattered or hurt by timing. Look at several years, and at whether net borrowing
  keeps rising while the dividend holds.
