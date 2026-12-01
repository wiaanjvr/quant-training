# The cash flow statement and free cash flow

Linnet Software (LNT) reported a record profit for the fifth year running: USD 28.98 million in FY2025. At the
end of that year it had USD 5.05 million of cash, down from 51.95 million three years earlier, and 21.00
million drawn on a revolving credit line. Both statements are true. Tobias wants the reconciliation between
them laid out line by line, because a company can report profits all the way to the day it cannot pay its
staff.

## Profit is an opinion, cash is a fact

The income statement uses **accrual accounting**: revenue is recorded when it is earned, whether or not the
customer has paid, and a cost when it is incurred, whether or not the bill has been settled. Equipment is not
expensed when bought; its cost is spread over its life as depreciation. All of that makes profit a better
measure of a year's performance, and a worse measure of cash. The gap between them is the **accruals**:

$$
\text{accruals} = \text{net income} - \text{cash from operations}
$$

Linnet's accruals went from -4.00m in FY2021 to +6.02m in FY2025: a growing share of its profit was never
received in cash that year.

## Three sections, and their signs

`cash_flow.csv` follows the statement's own convention: **every line carries its sign**. Inflows are
positive and outflows are negative, so capital expenditure, dividends and debt repaid appear as negative
numbers. Every subtotal is a plain sum: add the lines, never subtract them.

| Section | Columns | Linnet FY2025 (USD m) |
|---|---|---:|
| operating | `net_income_m`, `depreciation_amortisation_m`, `impairment_m`, `other_non_cash_m`, `change_in_working_capital_m` | 22.96 |
| investing | `capital_expenditure_m`, `capitalised_development_m`, `acquisitions_m`, `disposals_m` | -50.20 |
| financing | `net_borrowing_m`, `shares_issued_repurchased_m`, `dividends_paid_m` | 6.00 |
| net change in cash | the three sections added | -21.24 |

## From profit to operating cash: the indirect method

Start from net income and undo everything that was not cash:

$$
\text{CFO} = \text{net income} + \text{D\&A} + \text{impairment} + \text{other non-cash} + \Delta\text{WC}
$$

Depreciation, amortisation and impairments reduced profit without any cash leaving, so they are added back.
$\Delta\text{WC}$ is the change in working capital (receivables plus inventory less payables, from lesson
C2.2) **with the sign of its effect on cash**: when working capital grows, cash is absorbed and the line is
negative.

$$
\Delta\text{WC}_y = -\big(\text{WC}_y - \text{WC}_{y-1}\big)
$$

```python
balance = balance.sort_values("fiscal_year").set_index("fiscal_year")
working_capital = balance["receivables_m"] + balance["inventory_m"] - balance["payables_m"]
change_in_wc = -working_capital.diff()          # NaN for FY2020: there is no earlier balance sheet
```

Linnet in FY2025: net income 28.98, plus depreciation 16.40, less 22.42 of working capital (its receivables
rose from 47.90m to 71.27m), gives cash from operations of 22.96. Customers who take 121 days to pay, against
47 days four years ago, are the difference between a profit and a cash flow.

## The three statements articulate

The cash flow statement is the bridge between two balance sheets, and the bridge must land:

| Link | Identity |
|---|---|
| opening cash | `cash_start_m` this year = `cash_m` on last year's balance sheet |
| closing cash | `cash_start_m` + operating + investing + financing = `cash_end_m` = this year's `cash_m` |
| working capital | `change_in_working_capital_m` = minus the change in receivables + inventory - payables |
| debt | `net_borrowing_m` = the change in short-term plus long-term debt |
| retained earnings | last year's + net income + `dividends_paid_m` + buy-backs (both negative) = this year's |
| share capital | last year's + share issues = this year's |

In `shares_issued_repurchased_m`, buy-backs are negative and charged to retained earnings; issues are
positive and added to share capital. In this data every identity holds to the hundredth of a million. In a
spreadsheet built by hand, the one that fails tells you where to look.

## Free cash flow

The firm's definition, the `free_cash_flow_m` column:

$$
\text{FCF} = \text{CFO} + \text{capex} + \text{capitalised development}
$$

with both investment lines negative as filed. It is the cash the business produced after keeping and growing
its assets, before acquisitions and before anything paid to lenders or shareholders beyond interest.

Valuation (module C3) needs two refinements:

$$
\text{FCFF} = \text{FCF} + \text{interest} \times (1 - t), \qquad \text{FCFE} = \text{FCF} + \text{net borrowing}
$$

where $t$ is the tax rate, `tax_expense_m / pre_tax_income_m` when pre-tax income is positive and 0 otherwise.
**Free cash flow to the firm** is available to all providers of capital, lenders and shareholders together.
Cash from operations was struck after interest, so FCFF adds it back, net of the tax that interest saved.
Equivalently, $\text{FCFF} = \text{EBIT}(1 - t)$ plus the non-cash items, $\Delta\text{WC}$, capex and capitalised
development. **Free cash flow to equity** is what is left for shareholders after lenders: new borrowing
counts as cash for them this year, and repayments count against them.

Linnet in FY2025: FCF -27.24, FCFF -25.95, FCFE -14.24. Its FCFE looks better than its FCF only because it
borrowed 13.00m, and a loan is not a profit.

## Caveats

Negative free cash flow is not a verdict. A company building a data centre that will earn well for a decade
should consume cash while it builds, as Linnet's capex of 50.20m against depreciation of 16.40m suggests it
is. The questions are whether the investment earns its keep (lesson C2.4) and how the gap is being funded.
Linnet's answer, borrowing to pay a dividend while its own cash runs out, is the one Tobias does not like.

And timing matters. In this data a dividend declared for FY2024 is paid in FY2025, so FY2025's
`dividends_paid_m` belongs to last year's dividend.
