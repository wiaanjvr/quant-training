# Comparable company analysis

A broker's note on Blackwater Logistics says the shares are cheap: 10.4 times EBITDA against a peer average
of 11.6. Tobias read the appendix. The "peers" are an engineering group, an aircraft-parts maker the note
calls an airline, a machinery company and a cloud-software firm. A comparison is only as good as the things
compared, and this lesson is about choosing them so that the comparison can be defended.

## What a multiple says

A valuation multiple divides a price by something the price is supposedly paying for. Relative valuation
assumes that similar businesses should sell at similar multiples, so the multiples of a set of peers,
applied to the target's own figures, give an estimate of what the market would pay for the target.

Match the numerator to the denominator (C2.6):

| Multiple | Numerator | Denominator | Whose claim |
|---|---|---|---|
| EV/EBITDA | enterprise value | EBITDA | all capital providers |
| P/E | market capitalisation | net income | shareholders |
| P/B | market capitalisation | book equity | shareholders |

EBITDA is earned for lenders and shareholders together, so it pairs with enterprise value; net income and
book equity belong to the shareholders, so they pair with market capitalisation. An implied value from
EV/EBITDA is an *enterprise* value and must cross the bridge before it becomes a price per share:

$$
\hat{P} = \frac{\tilde{m}_{\text{EV/EBITDA}} \times \text{EBITDA} - \text{net debt}}{\text{shares}},
\qquad
\hat{P} = \tilde{m}_{\text{P/E}} \times \text{EPS},
$$

where $\tilde{m}$ is the peer median. For the comparison to be fair, the target's enterprise value and the
peers' are defined identically: here market capitalisation plus borrowings less cash, for everyone.

A multiple is undefined, not small, when its denominator is not positive. A P/E of -35 does not make a
loss-maker the cheapest company in the sector; it means P/E has nothing to say about it. Banks and insurers
are a second case: their debt is raw material, not financing, so EV/EBITDA means nothing for them (and our
statements fit them into an industrial template, so their EBITDA is a model quantity). Set such multiples
to `NaN` and let pandas skip them.

```python
import pandas as pd
pe = pd.Series({"ASE": 12.2, "FLM": 23.5, "HLD": -24.0})
print(pe.median())                      # 12.2: the loss-maker drags the median down
print(pe.where(pe > 0).median())        # 17.85: NaN is skipped
```

## Median, not mean

Peer groups are small and multiples are skewed: in the broker's four peers, a single fast-growing software
company at 21 times pulls the mean up to 11.6, while the median is 9.5. The median is the robust summary you
met in A3.7. It
is what the firm reports, with the number of peers that contributed a meaningful value beside it.

## Choosing peers you can defend

A peer is a company whose multiple would be the same as the target's if the market priced both fairly. That
requires the things that *drive* a multiple to be similar:

| Criterion | Why it matters | Blackwater |
|---|---|---|
| Business model | Asset intensity, cyclicality and reinvestment needs differ by industry | road freight and warehousing |
| Currency and economy | Discount rates differ: the rand ten-year yield is 9.2%, sterling's 3.6% | ZAR |
| Size | Small companies carry more risk and less liquidity | USD 0.11bn market value |
| Growth | Faster growth justifies a higher multiple | 9.0% a year, FY2021 to FY2025 |
| Margins and returns | More profit per unit of revenue, more value per unit of EBITDA | 17.7% EBITDA margin |

A multiple is dimensionless, so a rand company can be compared with sterling peers without converting
anything. Currency still matters, through the discount rate: a business valued at 14.4% should trade on a
lower multiple than an identical one valued at 8%. Size, by contrast, *is* measured in money: compare market
values in one currency.

In practice the criteria conflict. Dovedale Rail is Blackwater's closest business and its only rand
industrial, but it has barely grown in four years. The universe has nothing Blackwater's size. A defensible
peer set is a documented judgement: state the rules, apply them mechanically, and then say what they cost
you.

## What justifies a multiple

The Gordon growth model (C3.1) explains why the criteria matter. If a company pays out a fraction $b$ of next
year's earnings $E_1$ forever, growing at $g$, and shareholders require $r_E$,

$$
\frac{P_0}{E_1} = \frac{b}{r_E - g}.
$$

Higher growth raises the justified P/E, higher risk lowers it, and better returns on capital allow the same
growth with a higher payout. The same logic in enterprise terms gives $\text{EV}/\text{FCFF}_1 = 1/(r_{\text{WACC}} - g)$.
So a company that trades above its peers is not necessarily expensive: it may grow faster, earn more, or be
safer. Blackwater grows twice as fast as the screened peers, which explains part of its premium. Whether it
explains all of it is the question a DCF answers and a multiple cannot.

## Comparables and the terminal value

The exit-multiple terminal value in C3.5 applies a peer EV/EBITDA to the final forecast year. Comps are
therefore not only a cross-check on a DCF but often an input to it. If the peer group is wrong, the terminal
value is wrong too, and it is usually most of the value.

## The caveat

Comparables measure *relative* price: what the market pays today for businesses that look alike. If the
whole sector is mispriced, comps inherit the mispricing. A company can be cheap against its peers and still
expensive, and a defensible peer set makes the comparison fair without making the market right.
