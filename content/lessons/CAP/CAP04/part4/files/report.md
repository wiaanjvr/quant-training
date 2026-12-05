# Portfolio optimiser

## Method
The default is robust_utility. The target combines C5 Black-Litterman inputs with an ellipsoid uncertainty penalty and a mandate-constrained transition.

## Constraints
The final target beta is 0.827153. Every position, sector, beta, currency, exclusion and turnover rule is checked at tolerance 0.0002.

## Results
- Target volatility: 0.108207
- Largest robustness scenario turnover: 0.336538
- Net objective improvement over naive FIFO: 0.01461391

## Trades
Trading cost is USD 306.06, tax is USD 2,956.00, and turnover is 0.414893. The full trade list is in the returned `plan` and each weight is explained as a binding rule or an interior objective trade-off.

## Limitations
The expected returns are committee assumptions, the covariance is one sample estimate and the robustness set covers only the stated input errors. Transaction costs are proportional and omit market impact and timing risk. The tax calculation is a simplified positive-gain rule without loss offsets or allowances. The objective comparison is not a forecast of investment performance and the target must be reviewed by the adviser before orders are accepted.
