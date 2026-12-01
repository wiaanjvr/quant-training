import pandas as pd

DAYS = 365

OPENING = {"revenue_m": 400.0, "cash_m": 35.0, "receivables_m": 55.0, "inventory_m": 40.0, "ppe_m": 220.0,
           "payables_m": 30.0, "debt_m": 120.0, "equity_m": 200.0}
DRIVERS = {"gross_margin": 0.40, "opex_ratio": 0.22, "capex_ratio": 0.06, "depreciation_rate": 0.10,
           "dso": 50.0, "dio": 60.0, "dpo": 45.0, "interest_rate": 0.05, "tax_rate": 0.25,
           "payout_ratio": 0.40, "debt_repayment_m": 20.0}


def three_statement(opening, drivers, growth):
    """A linked three-statement forecast; `balance_check` is zero by construction."""
    revenue, cash, ppe, debt, equity = (opening[k] for k in ("revenue_m", "cash_m", "ppe_m", "debt_m", "equity_m"))
    receivables, inventory, payables = opening["receivables_m"], opening["inventory_m"], opening["payables_m"]
    rows = []
    for g in growth:
        revenue = revenue * (1 + g)
        cost_of_sales = revenue * (1 - drivers["gross_margin"])
        ebitda = revenue - cost_of_sales - revenue * drivers["opex_ratio"]
        depreciation = drivers["depreciation_rate"] * ppe
        pre_tax = ebitda - depreciation - drivers["interest_rate"] * debt
        net_income = pre_tax - (drivers["tax_rate"] * pre_tax if pre_tax > 0 else 0.0)

        new_receivables = revenue * drivers["dso"] / DAYS
        new_inventory = cost_of_sales * drivers["dio"] / DAYS
        new_payables = cost_of_sales * drivers["dpo"] / DAYS
        increase = (new_receivables + new_inventory - new_payables) - (receivables + inventory - payables)
        receivables, inventory, payables = new_receivables, new_inventory, new_payables

        cfo = net_income + depreciation - increase
        capex = drivers["capex_ratio"] * revenue
        dividends = drivers["payout_ratio"] * net_income if net_income > 0 else 0.0
        repaid = min(drivers["debt_repayment_m"], debt)

        ppe = ppe + capex - depreciation
        debt = debt - repaid
        equity = equity + net_income - dividends
        cash = cash + cfo - capex - dividends - repaid
        assets = cash + receivables + inventory + ppe
        rows.append({
            "revenue_m": revenue, "net_income_m": net_income, "cash_from_operations_m": cfo,
            "capital_expenditure_m": -capex, "dividends_paid_m": -dividends, "debt_repaid_m": -repaid,
            "cash_m": cash, "receivables_m": receivables, "inventory_m": inventory, "ppe_m": ppe,
            "payables_m": payables, "debt_m": debt, "equity_m": equity,
            "balance_check": assets - payables - debt - equity,
        })
    return pd.DataFrame(rows, index=pd.RangeIndex(1, len(rows) + 1, name="year"))


def test_balance_sheet_balances():
    model = three_statement(OPENING, DRIVERS, [0.05, -0.20, 0.10, 0.0])
    assert (model["balance_check"].abs() < 1e-9).all()


def test_equity_grows_by_net_income_less_dividends():
    model = three_statement(OPENING, DRIVERS, [0.05, 0.05])
    before = [OPENING["equity_m"]] + list(model["equity_m"][:-1])
    for start, (_, row) in zip(before, model.iterrows()):
        assert abs(row["equity_m"] - (start + row["net_income_m"] + row["dividends_paid_m"])) < 1e-9


def test_ppe_rolls_forward():
    model = three_statement(OPENING, DRIVERS, [0.05])
    depreciation = DRIVERS["depreciation_rate"] * OPENING["ppe_m"]
    expected = OPENING["ppe_m"] - model["capital_expenditure_m"].iloc[0] - depreciation
    assert abs(model["ppe_m"].iloc[0] - expected) < 1e-9


def test_working_capital_build_absorbs_cash():
    faster = dict(DRIVERS, dso=80.0)
    slow = three_statement(OPENING, DRIVERS, [0.05])
    fast = three_statement(OPENING, faster, [0.05])
    assert fast["cash_from_operations_m"].iloc[0] < slow["cash_from_operations_m"].iloc[0]


print(three_statement(OPENING, DRIVERS, [0.05, 0.05, 0.05]).round(2).T)
