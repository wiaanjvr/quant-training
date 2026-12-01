"""Linnet Software (LNT, USD): a constructed company whose three statements articulate exactly, in cents.

Story: record profits every year while cash runs out. Large enterprise customers on long payment terms push
receivable days from 45 to 110; a data-centre build lifts capex far above depreciation; a dividend starts in
FY2023 (for FY2022); a revolving credit facility is drawn in FY2024 and FY2025. No capitalised development,
no acquisitions, no impairments: the mechanism is generic, not Brightwater's.
"""
import csv
import sys
from pathlib import Path

YEARS = [2021, 2022, 2023, 2024, 2025]
C = lambda m: int(round(m * 100))  # noqa: E731  millions -> cents

# Income statement drivers (millions)
revenue = {2020: 104.0, 2021: 120.0, 2022: 138.0, 2023: 160.0, 2024: 186.0, 2025: 215.0}
gross_margin = 0.70
opex_share = {2021: 0.452, 2022: 0.448, 2023: 0.444, 2024: 0.440, 2025: 0.436}
da = {2021: 6.10, 2022: 7.00, 2023: 8.80, 2024: 12.20, 2025: 16.40}
receivable_days = {2020: 45, 2021: 47, 2022: 56, 2023: 72, 2024: 94, 2025: 121}
payable_days = 40   # on cost of sales
capex = {2021: 8.40, 2022: 12.60, 2023: 26.30, 2024: 41.80, 2025: 50.20}
dps = {2021: 0.0, 2022: 0.10, 2023: 0.12, 2024: 0.14, 2025: 0.16}
shares = 50.0
draw_short = {2020: 0.0, 2021: 0.0, 2022: 0.0, 2023: 0.0, 2024: 8.0, 2025: 21.0}   # revolving credit
long_debt = 20.0
rate = 0.05
TAX = 0.25

# Constant lines (millions)
other_ca, intangibles, other_nca = 4.10, 15.30, 3.20
other_cl, other_ncl, share_capital = 7.80, 2.40, 40.00

inc, bal, cfl = [], [], []
cs = lambda d: {k: C(v) for k, v in d.items()}  # noqa: E731

# Opening balance sheet FY2020 (cents)
rec = {2020: C(revenue[2020] * receivable_days[2020] / 365)}
cos20 = C(revenue[2020] * (1 - gross_margin))
pay = {2020: int(round(cos20 * payable_days / 365))}
cash = {2020: C(30.00)}
ppe = {2020: C(31.50)}
std = {2020: 0}
ltd = {y: C(long_debt) for y in [2020] + YEARS}
assets20 = cash[2020] + rec[2020] + C(other_ca) + ppe[2020] + C(intangibles) + C(other_nca)
liab20 = pay[2020] + std[2020] + C(other_cl) + ltd[2020] + C(other_ncl)
re = {2020: assets20 - liab20 - C(share_capital)}


def row_bs(y):
    tca = cash[y] + rec[y] + 0 + C(other_ca)
    ta = tca + ppe[y] + C(intangibles) + C(other_nca)
    tcl = pay[y] + std[y] + C(other_cl)
    tl = tcl + ltd[y] + C(other_ncl)
    te = C(share_capital) + re[y]
    assert ta == tl + te, (y, ta, tl, te)
    return dict(ticker="LNT", fiscal_year=y, currency="USD", cash_m=cash[y], receivables_m=rec[y], inventory_m=0,
                other_current_assets_m=C(other_ca), total_current_assets_m=tca, property_plant_equipment_m=ppe[y],
                intangible_assets_m=C(intangibles), other_non_current_assets_m=C(other_nca), total_assets_m=ta,
                payables_m=pay[y], short_term_debt_m=std[y], other_current_liabilities_m=C(other_cl),
                total_current_liabilities_m=tcl, long_term_debt_m=ltd[y], other_non_current_liabilities_m=C(other_ncl),
                total_liabilities_m=tl, share_capital_m=C(share_capital), retained_earnings_m=re[y], total_equity_m=te,
                total_liabilities_and_equity_m=tl + te, shares_year_end_m=shares)


bal.append(row_bs(2020))
for y in YEARS:
    r = C(revenue[y])
    cos = C(revenue[y] * (1 - gross_margin))
    gp = r - cos
    opex = C(revenue[y] * opex_share[y])
    ebitda = gp - opex
    d = C(da[y])
    ebit = ebitda - d
    std[y] = C(draw_short[y])
    interest = C(rate * (long_debt + (draw_short[y - 1] + draw_short[y]) / 2))
    pti = ebit - interest
    tax = int(round(pti * TAX)) if pti > 0 else 0
    ni = pti - tax
    eps = round(ni / 100 / shares, 2)
    inc.append(dict(ticker="LNT", fiscal_year=y, currency="USD", revenue_m=r, cost_of_sales_m=cos, gross_profit_m=gp,
                    operating_expenses_m=opex, other_operating_income_m=0, ebitda_m=ebitda,
                    depreciation_amortisation_m=d, impairment_m=0, operating_profit_m=ebit, interest_expense_m=interest,
                    pre_tax_income_m=pti, tax_expense_m=tax, net_income_m=ni, shares_weighted_m=shares,
                    eps_basic=eps, dividend_per_share=dps[y]))
    # Balance sheet movements
    rec[y] = C(revenue[y] * receivable_days[y] / 365)
    pay[y] = int(round(cos * payable_days / 365))
    ppe[y] = ppe[y - 1] + C(capex[y]) - d
    dwc = -((rec[y] - rec[y - 1]) - (pay[y] - pay[y - 1]))
    cfo = ni + d + 0 + 0 + dwc
    cfi = -C(capex[y])
    net_borrowing = (std[y] + ltd[y]) - (std[y - 1] + ltd[y - 1])
    div_paid = -C(dps[y - 1] * shares) if y - 1 in dps else 0
    cff = net_borrowing + 0 + div_paid
    cash[y] = cash[y - 1] + cfo + cfi + cff
    re[y] = re[y - 1] + ni + div_paid
    fcf = cfo - C(capex[y])
    cfl.append(dict(ticker="LNT", fiscal_year=y, currency="USD", net_income_m=ni, depreciation_amortisation_m=d,
                    impairment_m=0, other_non_cash_m=0, change_in_working_capital_m=dwc, cash_from_operations_m=cfo,
                    capital_expenditure_m=-C(capex[y]), capitalised_development_m=0, acquisitions_m=0, disposals_m=0,
                    cash_from_investing_m=cfi, net_borrowing_m=net_borrowing, shares_issued_repurchased_m=0,
                    dividends_paid_m=div_paid, cash_from_financing_m=cff, net_change_in_cash_m=cfo + cfi + cff,
                    cash_start_m=cash[y - 1], cash_end_m=cash[y], free_cash_flow_m=fcf))
    bal.append(row_bs(y))
    assert cash[y] > 0, (y, cash[y])

INC_COLS = list(inc[0]); BAL_COLS = list(bal[0]); CF_COLS = list(cfl[0])
NOT_MONEY = {"ticker", "fiscal_year", "currency", "shares_weighted_m", "eps_basic", "dividend_per_share", "shares_year_end_m"}


def fmt(row):
    return {k: (f"{v / 100:.2f}" if k not in NOT_MONEY else (f"{v:.4f}" if k.startswith("shares") else
                (f"{v:.2f}" if k == "eps_basic" else (f"{v:.4f}" if k == "dividend_per_share" else v))))
            for k, v in row.items()}


def write(folder: Path):
    folder.mkdir(parents=True, exist_ok=True)
    for name, rows, cols in [("linnet_income_statement.csv", inc, INC_COLS), ("linnet_balance_sheet.csv", bal, BAL_COLS),
                             ("linnet_cash_flow.csv", cfl, CF_COLS)]:
        with open(folder / name, "w", newline="", encoding="utf-8") as h:
            w = csv.DictWriter(h, fieldnames=cols, lineterminator="\n")
            w.writeheader()
            for r in rows:
                w.writerow(fmt(r))


if __name__ == "__main__":
    for r in inc:
        print(r["fiscal_year"], "rev", r["revenue_m"] / 100, "ebitda", r["ebitda_m"] / 100, "ni", r["net_income_m"] / 100,
              "int", r["interest_expense_m"] / 100)
    for r in cfl:
        print(r["fiscal_year"], "cfo", r["cash_from_operations_m"] / 100, "dwc", r["change_in_working_capital_m"] / 100,
              "fcf", r["free_cash_flow_m"] / 100, "nb", r["net_borrowing_m"] / 100, "div", r["dividends_paid_m"] / 100,
              "cash_end", r["cash_end_m"] / 100, "accruals", (r["net_income_m"] - r["cash_from_operations_m"]) / 100)
    for r in bal:
        print(r["fiscal_year"], "rec", r["receivables_m"] / 100, "pay", r["payables_m"] / 100, "ppe",
              r["property_plant_equipment_m"] / 100, "re", r["retained_earnings_m"] / 100, "ta", r["total_assets_m"] / 100)
    for target in sys.argv[1:]:
        write(Path(target))
