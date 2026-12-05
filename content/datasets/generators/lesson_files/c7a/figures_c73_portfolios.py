"""C7.3's bullet and barbell figures and the spline comparison, using the C7.3 reference solutions.

Run from a folder holding yield_curves.csv and bonds.csv (copied from v1/finance) with the sandbox interpreter:
    python figures_c73_portfolios.py <path to content/lessons/C7/C7.3>
"""
import sys
from pathlib import Path

lesson = Path(sys.argv[1])
exec((lesson / "master" / "solution.py").read_text())                       # prints KRDs, steepener, since-March
exec((lesson / "apply" / "solution.py").read_text().split("\n\ncurves = pd.read_csv")[0])
curves = pd.read_csv("yield_curves.csv")
for currency in ("USD", "GBP", "EUR", "ZAR"):
    q = quotes_on(curves, currency, "2026-10-30")
    w = 1.0 if currency == "EUR" else 0.5
    for name, c in (("straight", bootstrap_curve(q, currency)), ("spline", spline_curve(q, currency))):
        jump = forward_rate(c, 10, 10 + w) - forward_rate(c, 10 - w, 10)
        print(currency, name, "forward jump at 10y", round(jump * 1e4, 1), "bp; z(7)", round(-np.log(discount_factor(c, 7.0)) / 7, 6))
q = quotes_on(curves, "USD", "2026-10-30")
for name, h in (("bullet", {"VHB035": 2_000_000}), ("barbell", {"VHB033": 1_430_000, "VHB038": 555_000})):
    print(name, "parallel +100bp", round(portfolio_change(h, bonds, "2026-10-30", q, "USD", {k: 0.01 for k in q}), 5))
