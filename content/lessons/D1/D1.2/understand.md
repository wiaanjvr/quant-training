# Training, testing and generalisation

## Three datasets have three different jobs

The dividend model produces 97% accuracy on the rows used to fit it. That number is evidence about memorisation until Tobias can see performance on observations excluded from fitting. Training data estimate parameters. Validation data guide preprocessing, features and model choice. The test set is opened once after that procedure is fixed. A fourth category, deployment data, will contain conditions and issuers the three historical sets never represented.

For a company-quarter panel, random rows are not a safe shortcut. The same issuer has leverage, sector and accounting policies that persist across quarters. If Alden Metals appears in both train and test, the test contains familiar company fingerprints. A sound first split trains on earlier quarters and tests on later quarters. For a question about transfer to new issuers, group the rows so every company is wholly on one side. These answer different kinds of generalisation and should not be silently combined.

## Generalisation is the performance gap

Suppose $L_{\text{train}}$ and $L_{\text{test}}$ are the same loss on different data. A tiny training loss is irrelevant when test loss is large. Generalisation error is the error on future draws from the intended population, but a historical test window estimates only that population and regime. The estimate improves when preprocessing, feature selection and tuning are all fitted inside the training side.

The metric must match the target and unit. For an operating-margin forecast use RMSE or MAE in percentage points:

$$
\operatorname{RMSE}=\sqrt{\frac{1}{n}\sum_{i=1}^{n}(y_i-\hat y_i)^2},
\qquad
\operatorname{MAE}=\frac{1}{n}\sum_{i=1}^{n}|y_i-\hat y_i|.
$$

RMSE penalises a major error more strongly because the residual is squared. MAE gives a direct average miss. For classification, accuracy alone is weak under class imbalance; that issue becomes central in later lessons. $R^2$ is dimensionless and compares squared error with a baseline that predicts the mean, but a high training $R^2$ still says nothing about a held-out quarter.

## A small held-out example

Observed margins are 18, 21 and 16. A candidate predicts 19, 19 and 17. Its residuals are $-1$, $2$ and $-1$ percentage points, so MSE is $(1+4+1)/3=2$ and RMSE is $\sqrt{2}=1.41$. A baseline forecast of 20, 20 and 20 has MSE $(4+1+16)/3=7$, hence RMSE 2.65. The candidate improves the held-out error by about 1.23 points for this test period.

That arithmetic is testable, but the conclusion is deliberately narrow. Three observations do not establish a production model. A longer test must show its dates, company count, whether any labels were corrected later and the distribution of errors by sector. A candidate can beat the baseline on average while performing badly on loss-making companies the advisers care about.

## Leakage happens before fitting

The split does not protect data if the pipeline looks across it. A scaler's mean and standard deviation, an imputed median, a categorical encoder and a feature selector belong inside each training fit. If those objects are fitted on all rows first, the validation or test distribution has informed the model. Likewise, a "latest" company ratio computed with filings after the decision date contains future information even when the row itself is on the training side.

The order of operations is: split identities and dates; fit all learned transformations on the train fold; transform the untouched fold; score; record. `fit_transform` on train and `transform` on later rows makes this distinction visible. Reusing the final test to modify a feature or threshold silently converts it to validation evidence.

## Evaluation evidence for Research

Report candidate and baseline together, one unit at a time. For the margin model, report RMSE, MAE and the baseline model name. Add the test dates and company count. Inspect a chart or table of residuals rather than celebrating only the aggregate. Then state the one failure that could plausibly invalidate use, such as a change in accounting policy, scarce filings or an extreme rate regime.

A model with a small test improvement is not yet an allocation rule. It may warrant a research question if the reduction survives later periods and is larger than practical execution and data costs. Historical prediction is supporting evidence, not proof of future profitability or suitability. The test set becomes useful when it constrains the story rather than advertising it.
