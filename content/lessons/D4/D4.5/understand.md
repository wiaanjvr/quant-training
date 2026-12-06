# t-SNE and UMAP

## The decision before the algorithm

Auditing t-SNE and UMAP pictures without mistaking attractive islands for original-space evidence. For this lesson the observation is a high-dimensional neighbour graph and its low-dimensional picture; the output will be interpreted by
Eleanor when she asks what an attractive plot really means. The picture can be used for exploration only after original-space neighbours and seeds have been audited.

## Mechanism

t-SNE converts high-dimensional distances to conditional neighbour probabilities and optimises a low-dimensional Student-t layout to limit attractive probability mismatch. UMAP constructs a fuzzy neighbourhood graph and balances local attraction with global repulsion. Both preserve neighbourhoods, but neither preserves all distances, densities or clusters.

For t-SNE, perplexity is $2^H$, where $H=-\sum_j p_{j\mid i}\log p_{j\mid i}$ is the entropy of the neighbour distribution. Trustworthiness can be written as $$T=1-\frac{2}{nk(2n-3k-1)}\sum_{i,r}(\operatorname{rank}(i,j)-k)_+,$$ where only original-space points drawn close to $i$ in the embedding are penalised.

If four original rows retain their single nearest neighbour in the picture, mean neighbour overlap is 1; if two swap to a third row, overlap is 0.5.

## A private-wealth working example

Eleanor should see t-SNE or UMAP as an exploration screen for the investable universe, then return to original return, fundamental and liquidity features. The plot can suggest a group worth inspecting; it should not become a client segmentation, risk limit or investment thesis.

An island whose embedded diameter doubles has no fixed market meaning unless the original feature neighbours, perplexity and seed are also reported.

## Diagnostics

Vary perplexity or n_neighbours, seed, scale and early stopping. Compare nearest-neighbour overlap or trust with the original geometry. A persuasive visual can have low continuity because points that were neighbours in high dimensions have separated in the picture.

Repeat the layout with two seeds and calculate neighbour overlap at k = 2 and k = 10; one isolated island with low overlap is an illustration, not a segment.

## Python pattern

Compute the nearest indices from pairwise distances in each representation. The set intersection divided by k is a transparent local-neighbour agreement. Average it over rows, repeat with more than one seed where the embedding algorithm itself is stochastic, and do not infer global metric accuracy.

```python
import numpy as np

x = np.asarray([[0.0, 0.0], [0.0, 1.0], [10.0, 10.0]], dtype=float)
finite = np.isfinite(x).all()
```

Fill a distance diagonal with infinity before sorting neighbours, otherwise every point lists itself and the overlap statistic is inflated.

## Failure modes

Default preprocessing and random initialisation can produce different islands. Over-interpreting blank space confuses canvas scale with density. Embeddings fitted on all rows are an unsupervised preprocessing leak when a held-out model evaluation follows.

Changing random initialisation can rotate, invert or split an island; reading the new visual gap as increased market segregation confuses display with data.

## Interpretation

Embedding axes have no direct economic unit. Distances, cluster diameters and density ratios are not calibrated to the input. State the seed and neighbourhood parameter, report trust or neighbour overlap, and verify the interpretation in the original feature space.

Use the plot to choose original rows for inspection. Do not quote its horizontal distance, cluster area or blank-space width as a portfolio metric.

## Quality checklist

Record seed, perplexity or neighbour count, original-space trust and the names behind each sampled island before the graphic is circulated.

For four rows, a nearest-neighbour audit compares sets such as [1] in the original representation and [2] in the embedding. One changed neighbour reduces overlap for that row to zero, and the four-row mean exposes the local disruption. A seed change may preserve k=1 overlap but alter the visible island gap, which is exactly why screenshot-based cluster diameters are not metrics. Increase k from 1 to 3, rerun trust and ask whether the same original groups remain. The output is useful when it surfaces rows for original-space inspection, and weak when the image's blank space becomes the conclusion.

A picture can place two securities on opposite islands while their one-nearest-neighbour relation survives in neither seed. That repeated mismatch is a direct distortion signal: keep the plot as an exploratory locator and quote the original-space neighbour evidence. Repeat with the same original neighbours and a different colour scale to prove that the apparent islands did not arise from presentation.

A final probe compares the same three original neighbours across two embedding seeds and records the overlap before any island receives a business name.

The final embedding note should publish neighbour overlap and seed beside the picture, not visual island diameter alone.
