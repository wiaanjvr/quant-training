# Activation and loss functions

## The decision behind the method

A first network trained on returns learns nothing at all; the loss is dominated by three crash days and the activations have saturated. The firm must establish exactly how sigmoid, tanh, ReLU and the target-specific loss must be checked as one output path; that is the test which turns activation gradients and loss scale into a reproducible calculation. A missing or misscaled quantity in activation gradients and loss scale can invalidate gradient saturation, derivative at a ReLU zero and one-tail loss concentration, changing the sign, boundary or usable meaning of the result.

## Mechanism

Activations shape gradients and the functions a network can compose. Sigmoid and tanh saturate for large inputs, ReLU passes a constant positive gradient but can die, and smooth parameterisations trade exactly those faults for others. The loss must match the target: squared error assumes a useful mean, cross-entropy scores a probability, Huber limits one observation, and quantile loss targets a specified tail or percentile.

The governing relationship can be written as

$$
L_{Huber}^{\delta}(r)=\begin{cases}\tfrac12r^2&|r|\le\delta\\\delta(|r|-\tfrac12\delta)&|r|>\delta\end{cases}
$$

In the worked interface, sigmoid, tanh, ReLU and the target-specific loss must be checked as one output path. The first checks therefore target gradient saturation, derivative at a ReLU zero and one-tail loss concentration; failure is reported before a later average, optimiser step or allocation can disguise it.

## A small worked case

A crash-day residual of 0.30 contributes 0.045 to MSE but only 0.0275 to Huber loss with delta 0.10. The robust loss does not erase the day; it stops that day alone setting the step direction. A hand check gives a precise invariant: a residual of 0.30 has MSE loss 0.045 but Huber loss 0.0275 when delta is 0.10. The expected intermediate comes from the invariant “a residual of 0.30 has MSE loss 0.045 but Huber loss 0.0275 when delta is 0.10”. Preserve its sign, shape and scale so a refactor cannot disguise a change in the activation gradients and loss scale mechanism.

## From mechanism to a firm workflow

In Implement, you expose the smallest calculation for activation gradients and loss scale: sigmoid, tanh, ReLU and the target-specific loss must be checked as one output path. Apply changes the concrete values for activation gradients and loss scale; the learner must recompute each returned field from the governing quantities, rather than retrieve the worked numbers by position. Master changes the data entering activation gradients and loss scale and withholds a second ordinary case plus a failure such as gradient saturation, derivative at a ReLU zero and one-tail loss concentration.

The private-wealth handoff uses the same concrete invariant: a residual of 0.30 has MSE loss 0.045 but Huber loss 0.0275 when delta is 0.10. A reviewer can reconstruct the activation gradients and loss scale intermediate from the case where a residual of 0.30 has MSE loss 0.045 but Huber loss 0.0275 when delta is 0.10, then ask which control isolates the mechanism from its input scale. The function returns named fields rather than a flourish, because gradient saturation, derivative at a ReLU zero and one-tail loss concentration must remain visible when the case changes.

## Diagnostics

Plot activation histograms by layer, gradient norms and loss by observation. Compare mean, median and tail loss rather than celebrating a lower aggregate that hides three badly treated clients. The decisive diagnostic is gradient saturation, derivative at a ReLU zero and one-tail loss concentration. For activation gradients and loss scale, place gradient saturation, derivative at a ReLU zero and one-tail loss concentration beside the worked intermediate; that pairing reveals whether the defect is in the data, the local mechanism or the comparison boundary.

## Failure modes and honest limits

Combining a sigmoid output with the wrong target scale or using MSE for a calibrated binary probability can produce smooth-looking but misleading training. Gradient clipping may stabilise an implementation yet cannot turn a misspecified target into useful evidence.

For activation gradients and loss scale, the main honest limit is this: a loss may control a crash day without making its probability or tail direction economically calibrated. For activation gradients and loss scale, a correct value cannot resolve the substantive limit that a loss may control a crash day without making its probability or tail direction economically calibrated; it can only narrow the next calculation or research decision. The relevant stop condition is a failure of gradient saturation, derivative at a ReLU zero and one-tail loss concentration, or a future procedure that no longer matches the information boundary taught here. If that diagnostic fails, record which activation gradients and loss scale values were affected, then stop, simplify or retire the procedure instead of averaging the failure away. The small implementation remains useful because every named field traces the governing activation gradients and loss scale mechanism; it is not a substitute for production or economic validation. Before accepting activation gradients and loss scale, trace a normal case, the boundary implied by gradient saturation, derivative at a ReLU zero and one-tail loss concentration, and one invalid input through the local calculation; a final portfolio statistic would miss those defects.
