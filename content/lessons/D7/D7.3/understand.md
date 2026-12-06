# Backpropagation from scratch

## The decision behind the method

Mira will not let anyone use a deep learning framework until they have computed the gradients of a two-layer network by hand and verified them numerically. The firm must establish exactly how a forward pass stores the activations whose local Jacobians the reverse pass consumes; that is the test which turns reverse-mode derivatives into a reproducible calculation. A missing or misscaled quantity in reverse-mode derivatives can invalidate bias gradients, transpose directions and central finite-difference disagreement, changing the sign, boundary or usable meaning of the result.

## Mechanism

Backpropagation is reverse-mode evaluation of the chain rule on a computational graph. A forward pass stores local operations and intermediate values; the backward pass receives an upstream derivative and multiplies it by each local derivative, accumulating gradients for every parameter in the order from loss to input.

The governing relationship can be written as

$$
\frac{\partial L}{\partial W^{(l)}}=\delta^{(l)}(a^{(l-1)})^T,\qquad \delta^{(l)}=(W^{(l+1)T}\delta^{(l+1)})\odot\phi^\prime(z^{(l)})
$$

In the worked interface, a forward pass stores the activations whose local Jacobians the reverse pass consumes. The first checks therefore target bias gradients, transpose directions and central finite-difference disagreement; failure is reported before a later average, optimiser step or allocation can disguise it.

## A small worked case

For y-hat = sigmoid(w times x), binary cross-entropy has the useful simplification dL/dz = y-hat minus y. Thus one update can be checked by hand and the same derivative can be compared with (L(w plus epsilon) minus L(w minus epsilon)) divided by 2 epsilon. A hand check gives a precise invariant: the output derivative prediction minus target is multiplied by the saved input to form each weight gradient. The expected intermediate comes from the invariant “the output derivative prediction minus target is multiplied by the saved input to form each weight gradient”. Preserve its sign, shape and scale so a refactor cannot disguise a change in the reverse-mode derivatives mechanism.

## From mechanism to a firm workflow

In Implement, you expose the smallest calculation for reverse-mode derivatives: a forward pass stores the activations whose local Jacobians the reverse pass consumes. Apply changes the concrete values for reverse-mode derivatives; the learner must recompute each returned field from the governing quantities, rather than retrieve the worked numbers by position. Master changes the data entering reverse-mode derivatives and withholds a second ordinary case plus a failure such as bias gradients, transpose directions and central finite-difference disagreement.

The private-wealth handoff uses the same concrete invariant: the output derivative prediction minus target is multiplied by the saved input to form each weight gradient. A reviewer can reconstruct the reverse-mode derivatives intermediate from the case where the output derivative prediction minus target is multiplied by the saved input to form each weight gradient, then ask which control isolates the mechanism from its input scale. The function returns named fields rather than a flourish, because bias gradients, transpose directions and central finite-difference disagreement must remain visible when the case changes.

## Diagnostics

Use numerical gradient checking on a few random entries, then compare relative errors. Keep matrix orientations explicit, disable stochastic regularisation during the check and test a non-symmetric case so a transposed matrix is exposed. The decisive diagnostic is bias gradients, transpose directions and central finite-difference disagreement. For reverse-mode derivatives, place bias gradients, transpose directions and central finite-difference disagreement beside the worked intermediate; that pairing reveals whether the defect is in the data, the local mechanism or the comparison boundary.

## Failure modes and honest limits

A correct analytical gradient for a different forward graph is still a wrong model. Broadcasting, forgotten bias gradients and in-place writes are common defects; passing one random-seed training run is not a proof that any of them are absent.

For reverse-mode derivatives, the main honest limit is this: a graph can be differentiated correctly while answering the wrong investment question. For reverse-mode derivatives, a correct value cannot resolve the substantive limit that a graph can be differentiated correctly while answering the wrong investment question; it can only narrow the next calculation or research decision. The relevant stop condition is a failure of bias gradients, transpose directions and central finite-difference disagreement, or a future procedure that no longer matches the information boundary taught here. If that diagnostic fails, record which reverse-mode derivatives values were affected, then stop, simplify or retire the procedure instead of averaging the failure away. The small implementation remains useful because every named field traces the governing reverse-mode derivatives mechanism; it is not a substitute for production or economic validation. Before accepting reverse-mode derivatives, trace a normal case, the boundary implied by bias gradients, transpose directions and central finite-difference disagreement, and one invalid input through the local calculation; a final portfolio statistic would miss those defects.
