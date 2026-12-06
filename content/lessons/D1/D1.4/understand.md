# Data leakage

## The feature must exist at the decision time

The vendor's strongest dividend-cut variable is a flag filled after the cut is announced. A model that reaches 94% accuracy with that flag is reading the outcome, not forecasting it. Data leakage is any use of information in training, preprocessing or evaluation that the deployed model would not have had when it had to decide.

Three classes matter. **Target leakage** uses the target itself or a proxy created after the event. A "payout status" field filled the day after an announcement is a direct example. **Preprocessing leakage** fits a learned transformation on observations outside the training side, including a scaler median, word vocabulary or category encoder. **Temporal leakage** uses an otherwise legitimate field that was published, revised or restated after the as-of date. A current database can be historically wrong because it overwrites the value that was visible.

For feature $j$, a minimal date rule is

$$
\operatorname{available\_on}_{j,i}\leq \operatorname{decision\_date}_i.
$$

For a transformed fold, every parameter of $T$ must satisfy

$$
T = \operatorname{fit}(\{x_i:i\in\text{train fold}\}),
\qquad
X_{\text{valid}}' = \operatorname{transform}(T,X_{\text{valid}}).
$$

The rules apply to derived data too. If a 90-day rolling ratio is shifted correctly but its denominator comes from a restated filing received later, the feature is still leaked.

## Pipelines are the unit of fitting

A scikit-learn `Pipeline` can package imputation, scaling, encoding and the estimator. In cross-validation, fitting the pipeline on each train fold prevents the imputer or scaler from seeing the validation rows. The pipeline is not magic: the observations must already be split by time or group, and its source fields must be point-in-time. It cannot fix a target column hidden under another name.

```python
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression

pipeline = Pipeline([
    ("impute", SimpleImputer(strategy="median")),
    ("scale", StandardScaler()),
    ("model", LogisticRegression()),
])
```

`cross_validate` clones and fits this whole object independently in each fold. A separately pre-fitted scaler bypasses that protection even if the same pipeline-looking code appears later.

## A point-in-time audit

For a decision on 31 July, list candidate fields with their original publication timestamps. Debt at 15 July is usable if the value belongs to the same reporting period and no correction is needed. A vendor dividend-cut notice dated 3 August is not usable. A current "days_to_cut" field is impossible because it counts back from the outcome. An imputation dictionary fitted before 31 July may be usable, but only if it excluded future issuers and revisions.

The audit needs lineage as well as names. A column called `payout_ratio` can be safe if built from point-in-time dividends and income, or unsafe if the vendor recomputed historic ratios after each restatement. Compare the date of the field, source, formula version and target definition.

## Common ways leakage survives an audit

Target encodings are often the culprit: a category mean computed across all labelled rows turns a company label into a future feature. Oversampling or feature selection performed before splitting also lets information from validation rows affect the training distribution. Keeping one quarter from each year but leaving the same company's later quarter in train creates a future-to-past contamination.

The test can look excellent while the train-test gap is small because both sides used the same leaked signal. A leakage check must therefore inspect provenance and run counterfactuals: remove the suspected field; fit the same procedure; compare the fold scores. A small decline suggests redundancy. A collapse suggests that the model never learned an available signal.

## What a clean result means

A leak-free backtest demonstrates that the defined information boundary is reproducible for the historic vendor files. It does not prove that the vendor will always publish as early, that filings will not be revised or that the next regime keeps the relationship. The deployment code should fail closed when a required as-of timestamp is absent and record which feature versions were used.

Eleanor should receive the repaired score, the contaminated score, the list of excluded fields and the baseline on the same folds. If the model's advantage disappears, the correct decision can be to stop. Removing leakage may lower a headline, but it raises the quality of the question and prevents a false research claim from becoming an investment instruction.
