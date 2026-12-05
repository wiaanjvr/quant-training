# Vale & Harrow comprehensive portfolio risk report

## Scope
The book is priced at 30 October 2026 in GBP and contains ten multi-asset and multi-currency instruments. The portfolio value is 84,891,317.65. The report covers instrument marks and sensitivities, 1-day 99% market risk, the live VaR record, decomposition, liquidity and designed stress. It is a control report, not a trading instruction.

## Pricing and sensitivities
Equities and funds are marked at quantity times local value and converted to GBP. Bonds are scheduled cash flows discounted at risk-free yield plus spread. The USD/GBP forward uses its two curves, and the put uses Black-Scholes-Merton delta, gamma and vega. The first-order map is checked against small full reprices; large stresses do not rely on it.

## VaR and Expected Shortfall
For the GBP 1-day 99% horizon, historical VaR is 1,903,119.12 and historical ES is 2,456,441.34. Parametric VaR is 1,378,422.79 and parametric ES is 1,579,210.08. Monte Carlo VaR is 1,536,538.07 and Monte Carlo ES is 2,029,945.57. Historical P&L uses 314 complete rows. The pairwise sample covariance winsorises each factor at 2.5% and has minimum pair count 379; repair required was false and the minimum eigenvalue after repair was 1.22591884621e-09. The 100,000-path simulation is covariance-matched Student t with five degrees of freedom and keeps option curvature. No method is a maximum loss.

## Backtests
The record has VaR breaches: 9 on 250 forecasts, a breach rate of 0.0360, with 2.5 expected. The Kupiec likelihood ratio is 10.2290 and Kupiec p is 0.001382; the independence likelihood ratio is 4.6201 and independence p is 0.031600. Mean breach loss is GBP 0.03. Breach dates were 2025-11-20, 2025-12-12, 2026-02-09, 2026-02-10, 2026-04-30, 2026-07-14, 2026-07-15, 2026-09-11, 2026-10-05. The count, severity and clustering test the model's behaviour. A low p-value is not removed by presenting the lowest tail estimate.

## Decomposition
The component construction reconciles one-day daily volatility: 592,526.51 GBP by holding, factor, currency and asset class. Concentration HHI is 0.153920, with 6.50 effective holdings. A contribution is not an independent stress loss: category views allocate the same cross-correlations in different ways, and each view sums to the same total.

## Stress and liquidity
The worst designed stress is rate_credit_break, with worst stress loss: GBP 14,608,003.00. The requested 15% reverse loss occurs at reverse stress scale: 0.958207. Windrush Water requires WRW days: 30 at 20% of average volume. A stress is a stated story, not a forecast, and crisis volume and spreads can be worse than today's observation.

## Overnight bounds
The sensitivity engine processes 250 clients using 50000 common paths. Its overnight bound: 1,800 seconds and retained scenario state of 64 MB, for 250 books of 50 holdings, excluding ingestion. Common paths are generated once and each client's P&L vector is released after measurement. Full nonlinear repricing of every client at every scenario has not been covered by this bound.

## Assumptions
The 1-day 99% delta-normal view assumes zero mean and a stable covariance; the simulation uses a covariance-matched Student t with five degrees of freedom, common scenarios for every client, a 20% participation rate and fixed stress labels. Each factor is mapped to a money sensitivity, fixed weights are current, the repaired covariance is used for all clients and the 1-day horizon is not scaled by square-root rules into a crisis month. Stale marks and omitted basis risks are possible where the fixture names none. The scenario labels describe designed shocks, not estimated probabilities.

## Limitations
The history is short, gappy and winsorised; covariance repair is numerical not empirical; liquidity and spreads can deteriorate; the overnight bound is sensitivity-based rather than full nonlinear repricing, and no VaR, ES or designed stress is a future worst case. Historical VaR, Monte Carlo ES and stress can all be wrong for reasons outside the fitted sample. Correlations change, fat-tail shape is uncertain, gap repair cannot recover absent data and liquidity can disappear exactly when risk matters. The report must retain these qualifications when any single figure is quoted to a client.
