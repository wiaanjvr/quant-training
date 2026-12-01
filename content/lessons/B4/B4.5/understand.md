# Statistical power and multiple testing

Last quarter research backtested forty screening rules over the firm's three years of data, testing each rule's mean
monthly active return against zero with a two-sided one-sample t-test at 5%. Two of them came out "significant": a
sector-neutral momentum screen and a dividend-yield screen. Eleanor asked two questions
that the research note did not answer. How many of forty would have come out significant by chance alone? And if
a rule really did have an edge, how long a record would research need before a test could see it? This lesson
answers both, and they turn out to be two sides of one problem.

## Many tests, some false positives

A test at $\alpha = 0.05$ rejects a true null hypothesis 5% of the time. Run $m$ tests of rules that all have no
edge, and on average $m\alpha$ of them come out significant. If the tests are independent, the chance that at
least one does is

$$
P(\text{at least one false positive}) = 1 - (1 - \alpha)^m
$$

For forty rules that is two expected false positives and an 87% chance of at least one. Research's two
"discoveries" are exactly what forty useless rules produce. The same arithmetic punishes any search that keeps the
best of many: trying 200 variations of a screen and reporting the winner's p-value reports the smallest of 200
p-values, which is small by construction. Testing many hypotheses is legitimate; reporting the survivors as if
they had been the only ones tested is not.

## Controlling the family-wise error rate

The **family-wise error rate** (FWER) is the probability of at least one false positive in the whole family of
tests. Two procedures hold it at $\alpha$ whatever the number of true effects:

- **Bonferroni**: reject hypothesis $i$ only if $p_i \le \alpha / m$. For forty rules the threshold is 0.00125.
- **Holm**: sort the p-values, $p_{(1)} \le p_{(2)} \le \dots \le p_{(m)}$. Reject $p_{(1)}$ if it is at most
  $\alpha / m$, then $p_{(2)}$ if it is at most $\alpha / (m - 1)$, and so on, stopping at the first p-value that
  fails; it and everything after it are kept. Holm rejects everything Bonferroni does, and sometimes more.

A gentler target is the **false discovery rate** (FDR): the expected share of false positives among the
discoveries. The **Benjamini-Hochberg** procedure finds the largest $k$ with $p_{(k)} \le k\alpha / m$ and rejects
the $k$ smallest. It finds more real effects than Holm, at the price of letting some false ones through when real
ones are present, so it controls the FDR but not the FWER. `scipy.stats.false_discovery_control(p)` returns
Benjamini-Hochberg adjusted p-values for checking your own. Research's best two p-values, 0.021 and 0.021, survive
none of the three.

## Power

The **power** of a test is the probability that it rejects $H_0$ when a real effect is present: one minus the
type II error rate. It grows with the size of the effect, the length of the record and $\alpha$, and falls with
the noise. For a two-sided one-sample test of a mean $\delta$ with standard deviation $\sigma$ and $n$
observations, the normal approximation is

$$
\text{power} \approx \Phi\!\left(\frac{\delta\sqrt{n}}{\sigma} - z_{1-\alpha/2}\right) + \Phi\!\left(-\frac{\delta\sqrt{n}}{\sigma} - z_{1-\alpha/2}\right)
$$

where $\Phi$ is the standard normal cdf. The exact power of the t-test uses the noncentral t distribution
(`scipy.stats.nct`), and simulation checks both: draw many records with a known effect as rows of a
`(trials, n)` array, test each row, and count the rejections.

In investment terms, $\delta / \sigma$ for monthly data is the **information ratio** (annual edge over annual
tracking error) divided by $\sqrt{12}$. A good rule has an information ratio of 0.5: an edge of 2% a year with a
tracking error of 4%. Over research's 36 months its power is about 0.14, so a real edge of that size would be
missed six times in seven. Reaching 80% power takes about 377 months: thirty-one years.

## Low power makes significant results less trustworthy

Low power does not only hide real effects; it also fills the list of discoveries with false ones. Suppose one rule
in twenty has a real edge, and the tests have power 0.14. Of every 1,000 rules, 50 are real and 7 of those are
detected; of the 950 useless ones, 47.5 come out significant. Only about 13% of the "discoveries" are real (Bayes'
theorem, B3.3), and the ones that are real look larger than they are, because a real but small edge only clears the
bar in the samples where luck added to it.

## Statistical and economic significance

A p-value measures how surprising an estimate is under the null, not whether it matters. With enough data a
trivial edge becomes highly significant; with little data a large one does not. The questions a portfolio manager
asks are about size: how large is the edge, measured with what uncertainty, and what is left **after costs**? The
dividend-yield screen's 5.5% a year before costs is 3.4% after its 2.1% of trading costs, and its interval, like
any three-year interval, is very wide. A rule is economically significant only if its edge after costs is large
enough to matter to a client, whatever its p-value.

## The caveat

Multiple-testing corrections count the tests you report. They cannot count the ones nobody wrote down: the
variations tried in a spreadsheet, the start dates that were moved, the screens dropped after a quick look. The
only complete correction is a test on data the search never touched.
