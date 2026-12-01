# Earnings quality

Eleanor has a question about Ribble Instruments, a company several families hold. For nine quarters in a
row it has beaten the analysts' consensus forecast of earnings per share by exactly one penny. Over the same
period its receivables have grown about twice as fast as its sales. "I do not believe in that kind of
luck," she says. "Tell me whether the profits are real."

**Earnings quality** is the answer to that question: how well reported profit is backed by cash, and how
much of it will recur. It is never one number. It is a set of measurements that each ask a specific
question of the accounts.

## Accruals: profit that has not yet been cash

Accrual accounting records revenue when it is earned and costs when they are incurred, not when cash moves.
The gap between net income and operating cash flow is the **accruals**:

$$
\text{accrual ratio} = \frac{\text{net income} - \text{CFO}}{\tfrac{1}{2}\left(\text{total assets}_{t-1} + \text{total assets}_{t}\right)}
$$

where CFO is `cash_from_operations_m` and the denominator is the average of the opening and closing total
assets, which scales the gap to the size of the business. Its partner is **cash conversion**,
$\text{CFO} / \text{net income}$, meaningful only when net income is positive.

In this universe the ratio is negative for almost every company, because depreciation is a cost with no
cash outflow, so CFO exceeds net income. That does not make every company's earnings high quality. The
level depends on how capital-hungry the business is; the warning sign is a ratio **rising** against the
company's own history and against its peers. Profit is running ahead of cash.

An **impairment** pushes the ratio the other way. Sable Therapeutics wrote down EUR 2,177.51 million in
FY2025: net income was a loss of EUR 1,209.73 million while CFO was a positive EUR 1,429.91 million. Its
accrual ratio fell to about -0.09. A large negative accrual is a loss on paper, a judgement about the past,
and not a cash drain.

## Working capital: where the gap hides

Most accruals live in working capital, measured in days on year-end balances and a 365-day year:

$$
\text{DSO} = \frac{\text{receivables}}{\text{revenue}} \times 365, \quad
\text{DIO} = \frac{\text{inventory}}{\text{cost of sales}} \times 365, \quad
\text{DPO} = \frac{\text{payables}}{\text{cost of sales}} \times 365
$$

| Rising measure | Innocent reading | Worrying reading |
|---|---|---|
| DSO (days sales outstanding) | a large customer on longer terms | sales booked but not collected, or not real |
| DIO (days inventory outstanding) | stocking up for a launch | goods that are not selling and may be written down |
| DPO (days payables outstanding) | better terms from suppliers | paying suppliers late to flatter this year's cash flow |

Tamar Homeware's DIO went from 63 days in FY2021 to 103 days in FY2025, and its DPO from 32 to 72: the
inventory build was funded by suppliers, not by cash, so CFO barely noticed. A payables stretch cannot go on
for ever. When it reverses, the cash it borrowed from suppliers has to be paid back.

For banks and insurers the template has no receivables, inventory or payables at all, so their working
capital days are not zero: they are **undefined**.

## Capitalised costs

A company can record some spending (development, software, customer acquisition) as an asset instead of an
expense. Within the rules that is legitimate. Its effects are not neutral: the cost leaves the income
statement (EBITDA rises), and the cash leaves through **investing** rather than operating cash flow (CFO
rises). The accrual ratio, built on CFO, cannot see it. Free cash flow can, because it subtracts the
capitalised spending. A rising share of spending capitalised is a red flag to be read in the notes.

## One-off items

Some items will not recur: an impairment, a gain on selling a business, a restructuring charge. To judge the
business that will continue, take them out:

$$
\text{underlying operating profit} = \text{operating profit} + \text{impairment} - \text{other operating income}
$$

using `impairment_m` (a non-cash charge, added back) and `other_operating_income_m` (here, one-off gains
such as disposals, taken out). A disposal gain is never cash from operations: its cash arrives as
`disposals_m` in investing, and the cash flow statement removes the gain through `other_non_cash_m`.

Two cautions. Items that are "one-off" every year are part of the business. And when a company's own
"adjusted" profit always removes the bad items and keeps the good ones, the adjustment is the red flag.

## Outliers among peers

To flag a rise in accruals that is unusual, compare each company's change with everyone else's, using the
interquartile rule from A3:

$$
\text{flag if } x > Q_3 + 1.5 \times (Q_3 - Q_1)
$$

where $Q_1$ and $Q_3$ are the 25th and 75th percentiles of the changes. The rule is robust: the extreme
values being tested do not set the fence.

## The caveat

A red flag is a question, not a verdict. Most have innocent answers, and many frauds were invisible in
ratios until the day they collapsed. Beating a forecast by exactly a penny nine times is improbable by
chance, but "improbable" is a reason to ask management, the auditor and the notes, not a finding of fact.
