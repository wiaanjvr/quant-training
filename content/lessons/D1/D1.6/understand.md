# Feature engineering

## Preserve economics across scale

Raw revenue tells a model that one issuer is larger than another. That may be relevant, but a private-wealth analyst usually asks how efficiently the company converts that scale into cash, margin and financing capacity. Feature engineering translates an accounting question into a point-in-time numerical representation. The representation must mean the same thing through the period and must not embed information published later.

Scaling and construction answer different questions. Standardisation subtracts a train-fitted mean and divides by a train-fitted standard deviation:

$$
z_i=\frac{x_i-\mu_{\text{train}}}{s_{\text{train}}}.
$$

It changes units for an algorithm without changing rank. A ratio such as debt-to-equity or sales-to-market-capitalisation changes the economic object by removing part of the raw scale:

$$
D/E=\frac{\text{net debt}}{\text{book equity}},
\qquad
S/M=\frac{\text{sales}}{\text{market capitalisation}}.
$$

The ratio can be more comparable across companies, but it can become undefined or unstable when the denominator approaches zero.

## Choose training statistics once

Fit scaling statistics on the training fold. Applying full-sample statistics leaks the validation distribution even though no target is present. In a panel with annual market regimes, a training-only mean can also reveal how difficult deployment is: if the later distribution shifts, the transformed values become more extreme.

Categorical values need the same care. A one-hot encoder must use a known vocabulary and define how an unseen sector is handled. A target encoder must be fit inside the fold because its category mean is target leakage when fit on all labels. High-cardinality company identifiers should not become ordinary categories unless the task is explicitly about transfer among company observations; an identifier can let the model memorise a repeating issuer.

## Work one balance sheet

Suppose a company has GBP 8 billion sales, GBP 3 billion debt, GBP 2 billion equity and GBP 4 billion market capitalisation. Construct:

- debt/equity: $3/2=1.5$;
- sales/market capitalisation: $8/4=2.0$.

The first represents capital structure and the second a size- and price-sensitive sales multiple. Neither ratio is universally "better" or stable. Negative equity can invert the meaning. Tiny market capitalisation can dominate. A distressed-company flag may be a more honest feature than a ratio forced through an unhelpful denominator.

For missing inputs, define a rule with domain meaning. Do not replace a missing debt number with zero, because zero can state a real all-equity balance sheet. Use a fold-fitted imputer plus a missingness indicator if absence is economically informative, and record the accounting rules.

## Cross-sectional ranks

A rank expresses a company relative to peers on one date. It is useful when raw levels drift with inflation or market regimes. Rank 0.95 in profitability means the fifth percentile from the top among the stated universe. It only remains point-in-time if the universe and metric were known then. Adding companies that listed later changes historical ranks retroactively and can leak membership information.

Windows for rolling growth, volatility or margin should end at or before the decision date. Use a published filing date, not the statement period-end, when building the timestamp. A filing ending 30 June may have been unavailable on 1 July.

## Stability matters more than cleverness

A feature set should be monitored for unit, missing rate, range and correlation. If a currency field switches between USD and EUR without conversion, a fitted model will learn a meaningless discontinuity. If an accounting restatement systematically alters five years of ratios, historical validation must use the correct point-in-time values.

Interaction terms and logs can add value, but only where they answer an economic question. $\log(1+x)$ can tame a positive skewed ratio; taking a log of a negative cash-flow value is undefined. Do not let the transformation hide the range in which the model is trained. Analysts need a reverse mapping back to understandable magnitudes.

## A feature is a research decision

The strong feature engineering workflow is: define the economic quantity, locate its first available timestamp, choose a stable denominator or scaling, fit all learned pieces on training data, and test the output on later folds. Then compare the model with the same target using the raw or simpler feature baseline.

These steps do not prove that the ratio causes performance. A low debt-to-equity firm can outperform because it is also in a particular sector, has low rates or owns unmeasured intangible assets. The features improve or constrain a prediction. Analysts still decide what the relationship means, and any client-facing inference must respect uncertainty and suitability.
