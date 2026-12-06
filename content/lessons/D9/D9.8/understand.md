# Model explainability, SHAP and feature importance

## The decision behind the method

The classifier has downgraded a company Tobias has owned for a decade; he wants to know exactly why, in terms of the business, and whether the explanation would survive a change of random seed. The firm must establish exactly how local contributions are allocated relative to a background, while permutation importance changes held-out loss; that is the test which turns model-attributed explanation into a reproducible calculation. A missing or misscaled quantity in model-attributed explanation can invalidate correlated-feature swaps, local residual and explanation stability across background samples, changing the sign, boundary or usable meaning of the result.

## Mechanism

SHAP uses Shapley-value ideas to allocate a prediction relative to a background expectation across features, averaging marginal contributions over coalitions. Global importance summarizes many rows, while a local explanation decomposes one decision. Permutation importance asks how much model loss changes when one observed feature is shuffled.

The governing relationship can be written as

$$
\phi_i=\sum_{S\subseteq F\setminus\{i\}}\frac{|S|!(|F|-|S|-1)!}{|F|!}[v(S\cup\{i\})-v(S)]
$$

In the worked interface, local contributions are allocated relative to a background, while permutation importance changes held-out loss. The first checks therefore target correlated-feature swaps, local residual and explanation stability across background samples; failure is reported before a later average, optimiser step or allocation can disguise it.

## A small worked case

On correlated debt and size features, permuting debt can create company profiles never seen in the data. The resulting importance can describe a model response, but not an isolated causal debt effect. A hand check gives a precise invariant: contributions 0.2 and minus 0.05 on baseline 0.1 reproduce a prediction of 0.25 when additive. The expected intermediate comes from the invariant “contributions 0.2 and minus 0.05 on baseline 0.1 reproduce a prediction of 0.25 when additive”. Preserve its sign, shape and scale so a refactor cannot disguise a change in the model-attributed explanation mechanism.

## From mechanism to a firm workflow

In Implement, you expose the smallest calculation for model-attributed explanation: local contributions are allocated relative to a background, while permutation importance changes held-out loss. Apply changes the concrete values for model-attributed explanation; the learner must recompute each returned field from the governing quantities, rather than retrieve the worked numbers by position. Master changes the data entering model-attributed explanation and withholds a second ordinary case plus a failure such as correlated-feature swaps, local residual and explanation stability across background samples.

The private-wealth handoff uses the same concrete invariant: contributions 0.2 and minus 0.05 on baseline 0.1 reproduce a prediction of 0.25 when additive. A reviewer can reconstruct the model-attributed explanation intermediate from the case where contributions 0.2 and minus 0.05 on baseline 0.1 reproduce a prediction of 0.25 when additive, then ask which control isolates the mechanism from its input scale. The function returns named fields rather than a flourish, because correlated-feature swaps, local residual and explanation stability across background samples must remain visible when the case changes.

## Diagnostics

Repeat SHAP backgrounds and random seeds, validate additivity, show local and global summaries, and compare correlated-feature groups. Pair every explanation with model quality and population scope. The decisive diagnostic is correlated-feature swaps, local residual and explanation stability across background samples. For model-attributed explanation, place correlated-feature swaps, local residual and explanation stability across background samples beside the worked intermediate; that pairing reveals whether the defect is in the data, the local mechanism or the comparison boundary.

## Failure modes and honest limits

SHAP is not the data-generating story. It is local to the model, sample and background; a high contribution may be mathematically correct yet economically unstable, so the committee should hear the sensitivity as part of the answer.

For model-attributed explanation, the main honest limit is this: SHAP-style attribution explains the fitted computation, not a causal company mechanism. For model-attributed explanation, a correct value cannot resolve the substantive limit that SHAP-style attribution explains the fitted computation, not a causal company mechanism; it can only narrow the next calculation or research decision. The relevant stop condition is a failure of correlated-feature swaps, local residual and explanation stability across background samples, or a future procedure that no longer matches the information boundary taught here. If that diagnostic fails, record which model-attributed explanation values were affected, then stop, simplify or retire the procedure instead of averaging the failure away. The small implementation remains useful because every named field traces the governing model-attributed explanation mechanism; it is not a substitute for production or economic validation. Before accepting model-attributed explanation, trace a normal case, the boundary implied by correlated-feature swaps, local residual and explanation stability across background samples, and one invalid input through the local calculation; a final portfolio statistic would miss those defects.
