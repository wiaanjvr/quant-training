from qcheck import check, expect

B, H, F = 0.0001, 0.95, 0.01
TRUE_ALERTS, FALSE_ALERTS = 1_000_000 * B * H, 1_000_000 * (1 - B) * F   # per million payments


@check("P(fraud | alert) is about 0.0094", concept="prob.bayes",
       feedback="Of a million payments, about 95 fraudulent ones are stopped and about 9,999 genuine ones. The "
       "posterior is the fraudulent share of all the stopped payments, not the 95% hit rate.")
def posterior(s):
    expect.close(s.call("p_fraud_given_alert", B, H, F), TRUE_ALERTS / (TRUE_ALERTS + FALSE_ALERTS),
                 kind="closed_form", what="p_fraud_given_alert(0.0001, 0.95, 0.01)")
    expect.close(s.call("p_fraud_given_alert", 0.05, 0.8, 0.1), 0.04 / (0.04 + 0.095), kind="closed_form",
                 what="p_fraud_given_alert(0.05, 0.8, 0.1)")


@check("About 105 false alerts for every true one", concept="prob.base_rates",
       feedback="Compare the two routes to an alert: genuine payments times the false-alarm rate, against fraudulent "
       "payments times the hit rate.")
def ratio(s):
    expect.close(s.call("false_per_true", B, H, F), FALSE_ALERTS / TRUE_ALERTS, kind="closed_form",
                 what="false_per_true(0.0001, 0.95, 0.01)")


@check("A population that is all fraud gives a posterior of 1", category="edge", concept="prob.bayes",
       feedback="With a base rate of 1 there are no genuine payments to raise false alerts, so every alert is fraud.")
def certain(s):
    expect.close(s.call("p_fraud_given_alert", 1.0, H, F), 1.0, kind="closed_form", what="p_fraud_given_alert(1.0, 0.95, 0.01)")
