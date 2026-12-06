# Multiple regression

## The model matrix carries the business contrast

The margin model says that debt is associated with higher margins. Utilities also carry debt and regulated margins, and sector was omitted. The apparent debt coefficient therefore compares unlike businesses, not one controlled contrast. Multiple regression addresses this only by representing the relevant structure in a design matrix.

For company $i$,

$$
y_i=
\beta_0+\beta_1\text{debt}_i+
\beta_2 1(\text{sector}_i=\text{Utility})
\,+\,
\beta_3\text{debt}_i1(\text{sector}_i=\text{Utility})
\,+\epsilon_i.
$$

The second term is a sector indicator. The third is an interaction: the debt slope for utilities is $\beta_1+\beta_3$, while the reference sector's slope is $\beta_1$. With an intercept, a two-level sector needs one indicator. Encoding both levels creates exact collinearity because the two indicators sum to the intercept column.

## Dummy variables, reference levels and interactions

A row with 1.5 debt and sector Utility, using Industrial as reference, is

$$
[1,\ 1.5,\ 1,\ 1.5]
$$

when the interaction is included. The reference interpretation is operational. Replacing it with Utility would change the coding and the meaning of each displayed coefficient without changing fitted predictions in a saturated two-sector model.

Interactions require enough examples in each cell. A ten-company utility group cannot support a noisy cluster of weak interactions merely because the code can construct columns. Plan interactions from domain reasoning and inspect out-of-sample stability.

## Prediction and inference are different jobs

For prediction, the key question is held-out error under the same feature availability and preprocessing. For inference, a coefficient is an estimate of a conditional relationship whose standard error depends on an assumed data-generating process. Company-quarter observations are clustered, residuals are often heteroscedastic and omitted events may correlate with predictors.

A multiple regression coefficient is not a causal lever. It states the expected change in the model when holding represented columns fixed, while all unrepresented confounding stays as it is. Standardising coefficients can aid comparison but not restore causality.

## A sector-confounding example

Imagine Industrial companies have debt around 1.0 and margins around 10%, while Utilities have debt around 2.0 and margins around 15%. A one-variable line may show a positive slope because it travels from one sector cloud to another. Add the sector indicator and the debt slope within each sector becomes much smaller.

The visible contrast can be diagnosed by fitting two models on identical rows: one with debt only and one with debt, sector and the planned interaction. The omitted-sector coefficient is not "wrong" in a purely predictive sense if it helps separate groups; it is wrong as an assertion that leverage itself explains the margin.

## Omitted variables

An omitted-variable explanation requires a confounder associated with both predictor and outcome. Sector is the example. If a variable affects the outcome but is unrelated to debt, omitting it increases residual noise but need not bias the debt coefficient. If it affects debt but not margin, it is not the same confounding source.

Good controls are not everything that happens to be available. Controlling for a post-treatment mediator can hide the very path of interest, and controlling for an outcome proxy can introduce leakage. The as-of and economic role of each column comes before the regression.

## Fit and challenge the matrix

Before fitting, inspect rank, categories and scale. Reject unseen categories rather than silently mapping them to the reference. After fitting, calculate an ordinary least-squares solution, compare training and later prediction errors, and check whether sector-specific residuals remain. A condition number can reveal near-collinearity among debt and close variants of leverage.

Analysts can use a coefficient table only alongside the matrix coding, reference group and sample. The sign of a debt coefficient under sector control may help frame a question. It does not say that increasing leverage by 1.0 will add the displayed number of margin points to a real company.

## Honest use

The final model should compare the omitted-sector and controlled specifications on the same time split. A smaller within-sector effect and better or worse held-out loss are separate findings. Report both the model definition and uncertainty.

A multiple regression can support forecasting and challenge an analyst's composition hypothesis. It cannot recover an omitted economic experiment from observational accounting data. Client or investment decisions require that additional judgement, and no coefficient should be presented as a universal action rule.
