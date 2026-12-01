def p_fraud_given_alert(base_rate, hit_rate, false_alarm_rate):
    """Probability that a payment stopped by the alert is fraudulent: Bayes' theorem."""
    true_alerts = hit_rate * base_rate
    false_alerts = false_alarm_rate * (1 - base_rate)
    return true_alerts / (true_alerts + false_alerts)


def false_per_true(base_rate, hit_rate, false_alarm_rate):
    """Genuine payments stopped for every fraudulent one that is stopped."""
    return false_alarm_rate * (1 - base_rate) / (hit_rate * base_rate)


print(f"{p_fraud_given_alert(0.0001, 0.95, 0.01):.4f}, {false_per_true(0.0001, 0.95, 0.01):.0f} false per true")
