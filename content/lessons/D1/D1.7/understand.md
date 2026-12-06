# Feature selection

## More columns multiply the chance to be fooled

The vendor file contains 400 fields for 600 companies. Looking at all fields first, retaining the best 20 and then cross-validating the model makes each validation fold less independent. The 400 candidates provide 400 chances for a lucky correlation, and the selection step has already seen outcomes from every fold.

Feature selection has three broad forms. A **filter** ranks fields without fitting the final predictive model, for example by absolute correlation or mutual information. It is quick but can miss an interaction and prefers strong univariate associations. A **wrapper** repeatedly trains and evaluates subsets, such as recursive elimination. It can target model performance but consumes more validation opportunities. An **embedded** method selects while fitting, as L1 regularisation or a tree may do. It is not free of tuning: the penalty or depth is still selected.

The objective is often written as

$$
S^\star=
\underset{S\subseteq F,\ |S|\leq k}{\arg\max}
\operatorname{CVScore}(M(\,S\,)),
$$

but this compact expression hides the search. If an outer fold is exposed while $S^\star$ is searched, the apparent CV score is an optimistically selected score.

## Keep selection inside the fold

A defensible pipeline trains the selector on each outer training side and applies the chosen columns to that fold's validation rows. When feature or penalty choice is itself being tuned, use an inner loop. The outer fold estimates the procedure: "rank fields, select the top $k$, fit this model." It does not report the score of the specific lucky set as if it arrived independently.

For a simple filter, calculate correlations on train rows only. If the winner set is `roe` and `debt`, a second fold may choose `roe` and `cash_conversion`. Selection frequency is useful evidence. A feature that appears in one of eight folds is less dependable than one appearing in seven. Stability never proves causation, but it tells the analyst which names can be discussed without inventing a fixed story.

## Work a small filter

The absolute train correlations are 0.31 for return on equity, -0.22 for debt, and 0.07 for cash conversion. Selecting $k=2$ returns `roe` and `debt`. The negative sign is retained in the data for interpretation; ranking by absolute strength asks which relation is strongest, not which direction is positive.

If 20 such fields tie on a rounded display, define the tie rule or use another model. Do not let dictionary order silently choose the shortlist. Check non-finite correlations and a requested $k$ that exceeds the number of available fields.

## The curse of dimensionality

In high-dimensional spaces, the distance to the nearest neighbour can approach the distance to the farthest one. Small samples cannot cover interactions, and a flexible model can allocate separate patterns to many accidental combinations. PCA or regularisation can reduce dimension, but PCA components also need to be fitted inside the training fold and may mix economically different variables.

Correlated fundamentals create a second issue: selection can choose one representative from a group and call it uniquely important. A `debt` variable and `net_debt_to_ebitda` carry overlapping information. Lasso or wrapper searches can alternate between them from sample to sample. Use grouped features or assess selection stability by fold or bootstrap.

## Multiple testing

Each tried feature subset is another opportunity to fit noise. Report the number of searched fields and configurations. A feature selection CV with 400 filters, then model and threshold tuning, is not equivalent to one predeclared analyst feature set. Nested CV and a held-out final period limit optimism, but do not turn a spurious relation into an economic fact.

The final shortlist should be assessed by usefulness, availability, data quality and stability. A field whose vendor history begins in 2024 cannot support a 2015 backtest. A field available for only 12% of companies may introduce survivorship through complete-case filtering.

## The firm conclusion

Feature selection is a predictive procedure and a communication tool. It is appropriate to say "return on equity entered seven of eight folds and the selected model improved the baseline by 0.02 log-loss units". It is not appropriate to say "return on equity causes returns" on that evidence. Omitted common factors and selection history remain.

Keep a baseline with the economically plausible full set or fixed analyst shortlist. If selection does not improve held-out performance or stable interpretation, use the simpler set. The objective is to reduce implementation and review burden without moving the validation boundary, not to produce the shortest list at any cost.
