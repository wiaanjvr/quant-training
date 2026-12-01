import numpy as np
from scipy import stats

LOG_MEAN, LOG_SD, COUPON, BARRIER = 0.06, 0.30, 11.0, 0.70


def note_payoff(r, coupon, barrier):
    """Payoff per 100 of notional for one relative or an array of them."""
    r = np.asarray(r, dtype=float)
    return coupon + np.where(r >= barrier, 100.0, 100 * r)


def simulate_relatives(m, s, n, rng):
    """n lognormal price relatives: ln R is normal with mean m and standard deviation s. Draws only from rng."""
    return np.exp(rng.normal(m, s, n))


def mc_expected_payoff(m, s, n, rng, coupon, barrier):
    """E[payoff] by LOTUS and simulation: the mean of the payoff over simulated relatives."""
    return float(note_payoff(simulate_relatives(m, s, n, rng), coupon, barrier).mean())


def prob_below_barrier(m, s, barrier):
    """P(R < barrier) = P(ln R < ln barrier), and ln R is normal."""
    return float(stats.norm.cdf((np.log(barrier) - m) / s))


def payoff_quantile(m, s, q, coupon, barrier):
    """The q quantile of the payoff: the payoff never falls as R rises, so it is the payoff at R's q quantile."""
    r_q = np.exp(m + s * stats.norm.ppf(q))
    return float(note_payoff(r_q, coupon, barrier))


rng = np.random.default_rng(20261201)
print(f"Expected payoff, simulated: {mc_expected_payoff(LOG_MEAN, LOG_SD, 200_000, rng, COUPON, BARRIER):.2f} (scenarios: 106.60)")
print(f"P(R < barrier): {prob_below_barrier(LOG_MEAN, LOG_SD, BARRIER):.4f}")
print(f"5% quantile of the payoff: {payoff_quantile(LOG_MEAN, LOG_SD, 0.05, COUPON, BARRIER):.2f}")
