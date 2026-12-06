# Financial sentiment and alternative data

## The decision behind the method

A vendor offers satellite car-park counts and news sentiment for a six-figure annual fee and a glossy backtest; Eleanor wants an independent evaluation before the firm pays for either. The firm must establish exactly how token sentiment is computed separately from the publication and processing timestamp that makes an event tradable; that is the test which turns text and event availability into a reproducible calculation. A missing or misscaled quantity in text and event availability can invalidate negation, vendor backfills, coverage drift and whether a timestamp crosses the trade boundary, changing the sign, boundary or usable meaning of the result.

## Mechanism

Financial text can be represented with token counts, domain dictionaries or supervised embeddings. Alternative-data evaluation asks whether the series has lawful provenance, stable coverage, enough history and an available-at timestamp. News must be aligned to a tradable price only after publication and any processing delay, not merely by calendar day.

The governing relationship can be written as

$$
score(d)=\frac{N_{positive}(d)-N_{negative}(d)}{1+N_{tokens}(d)},\qquad\text{tradable when }t_{publication}\le t_{trade}
$$

In the worked interface, token sentiment is computed separately from the publication and processing timestamp that makes an event tradable. The first checks therefore target negation, vendor backfills, coverage drift and whether a timestamp crosses the trade boundary; failure is reported before a later average, optimiser step or allocation can disguise it.

## A small worked case

An earnings story time-stamped at 17:40 after the close cannot justify a 15:30 price decision. It can enter the next tradeable bar after the release and the firm’s data-available delay. A hand check gives a precise invariant: a positive token and two tokens produce score one third, but publication after 15:30 makes that row unusable for the earlier price. The expected intermediate comes from the invariant “a positive token and two tokens produce score one third, but publication after 15:30 makes that row unusable for the earlier price”. Preserve its sign, shape and scale so a refactor cannot disguise a change in the text and event availability mechanism.

## From mechanism to a firm workflow

In Implement, you expose the smallest calculation for text and event availability: token sentiment is computed separately from the publication and processing timestamp that makes an event tradable. Apply changes the concrete values for text and event availability; the learner must recompute each returned field from the governing quantities, rather than retrieve the worked numbers by position. Master changes the data entering text and event availability and withholds a second ordinary case plus a failure such as negation, vendor backfills, coverage drift and whether a timestamp crosses the trade boundary.

The private-wealth handoff uses the same concrete invariant: a positive token and two tokens produce score one third, but publication after 15:30 makes that row unusable for the earlier price. A reviewer can reconstruct the text and event availability intermediate from the case where a positive token and two tokens produce score one third, but publication after 15:30 makes that row unusable for the earlier price, then ask which control isolates the mechanism from its input scale. The function returns named fields rather than a flourish, because negation, vendor backfills, coverage drift and whether a timestamp crosses the trade boundary must remain visible when the case changes.

## Diagnostics

Audit vendor restatements, coverage drift, duplication, language, jurisdictions and sample expansion. Use timestamp perturbation tests and compare sentiment to a zero-signal or price-only baseline. The decisive diagnostic is negation, vendor backfills, coverage drift and whether a timestamp crosses the trade boundary. For text and event availability, place negation, vendor backfills, coverage drift and whether a timestamp crosses the trade boundary beside the worked intermediate; that pairing reveals whether the defect is in the data, the local mechanism or the comparison boundary.

## Failure modes and honest limits

A polished backtest can be created from current coverage projected backwards. Text features also inherit publication bias and dictionaries can invert negation; neither a correlation nor a fluent explanation establishes incrementality.

For text and event availability, the main honest limit is this: a valid sentiment score can still contain no tradable incremental information. For text and event availability, a correct value cannot resolve the substantive limit that a valid sentiment score can still contain no tradable incremental information; it can only narrow the next calculation or research decision. The relevant stop condition is a failure of negation, vendor backfills, coverage drift and whether a timestamp crosses the trade boundary, or a future procedure that no longer matches the information boundary taught here. If that diagnostic fails, record which text and event availability values were affected, then stop, simplify or retire the procedure instead of averaging the failure away. The small implementation remains useful because every named field traces the governing text and event availability mechanism; it is not a substitute for production or economic validation. Before accepting text and event availability, trace a normal case, the boundary implied by negation, vendor backfills, coverage drift and whether a timestamp crosses the trade boundary, and one invalid input through the local calculation; a final portfolio statistic would miss those defects.
