# Optimisers

## The decision behind the method

Two runs of the same network with different seeds end at very different losses; Mira wants to know whether the optimiser or the model is at fault. The firm must establish exactly how learning rate scales bias-corrected moments in Adam and velocity in momentum; that is the test which turns optimiser state into a reproducible calculation. A missing or misscaled quantity in optimiser state can invalidate step size, non-finite gradients and seed-dependent basins, changing the sign, boundary or usable meaning of the result.

## Mechanism

SGD descends along the local gradient and momentum keeps an exponentially weighted velocity, damping oscillation. RMSProp rescales each coordinate by a running squared gradient. Adam combines first and second moments with bias correction. A learning-rate schedule controls how far a noisy step moves as training progresses.

The governing relationship can be written as

$$
m_t=\beta_1m_{t-1}+(1-\beta_1)g_t,\quad v_t=\beta_2v_{t-1}+(1-\beta_2)g_t^2,\quad \theta_t=\theta_{t-1}-\eta\frac{\hat m_t}{\sqrt{\hat v_t}+\epsilon}
$$

In the worked interface, learning rate scales bias-corrected moments in Adam and velocity in momentum. The first checks therefore target step size, non-finite gradients and seed-dependent basins; failure is reported before a later average, optimiser step or allocation can disguise it.

## A small worked case

With gradient 0.2 and Adam first moments initially zero, the first bias-corrected moment is 0.2 and the second is 0.04. For epsilon negligible, the first coordinate step is approximately the learning rate, not 0.2 times it. A hand check gives a precise invariant: with first moments zero and gradient 0.2, Adam’s first bias-corrected step uses a roughly unit normalised update times the learning rate. The expected intermediate comes from the invariant “with first moments zero and gradient 0.2, Adam’s first bias-corrected step uses a roughly unit normalised update times the learning rate”. Preserve its sign, shape and scale so a refactor cannot disguise a change in the optimiser state mechanism.

## From mechanism to a firm workflow

In Implement, you expose the smallest calculation for optimiser state: learning rate scales bias-corrected moments in Adam and velocity in momentum. Apply changes the concrete values for optimiser state; the learner must recompute each returned field from the governing quantities, rather than retrieve the worked numbers by position. Master changes the data entering optimiser state and withholds a second ordinary case plus a failure such as step size, non-finite gradients and seed-dependent basins.

The private-wealth handoff uses the same concrete invariant: with first moments zero and gradient 0.2, Adam’s first bias-corrected step uses a roughly unit normalised update times the learning rate. A reviewer can reconstruct the optimiser state intermediate from the case where with first moments zero and gradient 0.2, Adam’s first bias-corrected step uses a roughly unit normalised update times the learning rate, then ask which control isolates the mechanism from its input scale. The function returns named fields rather than a flourish, because step size, non-finite gradients and seed-dependent basins must remain visible when the case changes.

## Diagnostics

Run a small seeded sweep over learning rates; inspect loss by mini-batch, gradient norms, parameter norms and several restarts. Warm-up is useful when large uncalibrated initial steps otherwise trigger instability, not because it guarantees convergence. The decisive diagnostic is step size, non-finite gradients and seed-dependent basins. For optimiser state, place step size, non-finite gradients and seed-dependent basins beside the worked intermediate; that pairing reveals whether the defect is in the data, the local mechanism or the comparison boundary.

## Failure modes and honest limits

Adam can mask a poor scale, and a fast decreasing loss may be a training-loss artefact. Different initialisations can land in different basins on tiny financial samples, so one winning run is model-selection leakage unless nested in validation.

For optimiser state, the main honest limit is this: a rapidly falling training loss can reflect a bad optimisation scale or an accidentally easy batch. For optimiser state, a correct value cannot resolve the substantive limit that a rapidly falling training loss can reflect a bad optimisation scale or an accidentally easy batch; it can only narrow the next calculation or research decision. The relevant stop condition is a failure of step size, non-finite gradients and seed-dependent basins, or a future procedure that no longer matches the information boundary taught here. If that diagnostic fails, record which optimiser state values were affected, then stop, simplify or retire the procedure instead of averaging the failure away. The small implementation remains useful because every named field traces the governing optimiser state mechanism; it is not a substitute for production or economic validation. Before accepting optimiser state, trace a normal case, the boundary implied by step size, non-finite gradients and seed-dependent basins, and one invalid input through the local calculation; a final portfolio statistic would miss those defects.
