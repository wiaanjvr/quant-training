# Support vector machines

## Maximise a geometric margin

The sector has only sixty companies and many ratios. A support vector machine (SVM) is worth testing because it focuses on the examples near a separating boundary. For linearly separable, standardised data a hard-margin classifier selects $w,b$ to separate classes while maximising

$$
\operatorname{margin}=\frac{2}{\lVert w\rVert_2}.
$$

Equivalently it minimises $\lVert w\rVert^2$ subject to the correct signed side of every training example. Only support vectors with active margin constraints determine the boundary. A large norm produces a narrower margin; a smaller norm gives more room.

Real financial classes overlap, so the soft-margin model adds slack variables and a parameter $C$:

$$
\min_{w,b,\xi}
\frac12\lVert w\rVert^2+C\sum_i\xi_i.
$$

Large $C$ penalises training mistakes and can shrink the margin to fit exceptions. Small $C$ tolerates more training errors for a wider margin. Neither is universally correct, and the setting belongs inside validation.

## The kernel computes transformed similarity

A kernel replaces a dot product in a transformed space. The radial basis function (RBF) kernel is

$$
k_\gamma(x,z)=\exp(-\gamma\lVert x-z\rVert_2^2).
$$

Identical vectors have similarity one. For $x=[0,0]$, $z=[1,1]$ and $\gamma=0.5$, squared distance is two and the similarity is $e^{-1}\approx0.368$. Larger distance lowers similarity; larger $\gamma$ makes the influence local. A flexible RBF boundary can isolate a few companies.

Scaling remains essential. A raw market-capitalisation difference can dominate the squared distance and make ratio changes irrelevant. Use one training-only scaler pipeline with the SVM.

## A small support-vector prediction

In a kernel model the decision score can be written

$$
f(x)=b+\sum_{i\in SV}\alpha_i y_i k(x_i,x).
$$

The sign is the class and the magnitude is a boundary score, not a calibrated probability. The visible alpha values and support vectors can be audited, but their count can grow with a wide kernel.

Class probabilities require an extra calibration method and held-out evidence. Probability calibration is especially important when the decision is phrased as a chance of downgrade rather than a ranking.

## Bias, variance and sparse data

RBF SVMs can represent complex boundaries, but sixty companies provide little evidence for many regions. A high $C$, high $\gamma$ fit may partition each training company and fail later. A linear or regularised logistic baseline can be preferable when the sample is small. Compare on time- or group-aware folds, not random rows.

Validation searches a constrained grid of $C$ and $\gamma$. The grid can be wide only if enough fold evidence exists. Since feature scaling interacts with $\gamma$, the scaler must be fitted anew in each training fold.

## Interpretation limits

A company far inside a class boundary is not "more certain" in a probabilistic sense unless calibration supports it. Support vectors are influential training rows, not authoritative market comparables. The kernel's transformed space is not an economic explanation.

Distance from the boundary can still prioritise analyst review and show a margin of the fitted classification. A near-boundary sector company warrants review because the model finds competing evidence, not because it has a particular economic cause.

## A bounded deployment

The SVM's performance should be compared with a scaled linear baseline under identical folds. Report $C$, $\gamma$, number of support vectors, class metric, calibration and fold dispersion. A stable boundary with few support vectors is more attractive than a tiny score gain from a highly local RBF fit.

The model is research support for a small universe. It cannot guarantee the next company downgrade or replace analyst and client review. A future sector changes the sampled geometry, so monitor the scaler, support-vector count and validation metric over time.

## Inspect the support boundary

List each support vector, its company identifier, dual weight, class and distance to the query. A single quarter with a large alpha can control a large part of the RBF boundary. If many support vectors sit at near-zero weights or belong to one regime, the model may be flexible without improving the later class metric. Compare the signed score with a calibrated probability on validation data, and state how a change in feature scaling would move the kernel similarities. This local audit is the practical reason an SVM result needs more than the value of $C$ and $\gamma$.

Also record the fraction of training rows that become support vectors. A result approaching one means the boundary relies on almost every observation, a useful warning in a sixty-company sector.
