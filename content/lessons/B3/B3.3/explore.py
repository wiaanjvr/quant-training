# Explore: what does Brightwater's flag mean? Nothing here is graded.
import numpy as np

base_rate = 0.02              # research's assumption: share of companies with misstated accounts in a year
sensitivity = 0.75            # P(flag | misstated)
false_positive_rate = 0.08    # P(flag | accounts sound)

p_flag = sensitivity * base_rate + false_positive_rate * (1 - base_rate)   # total probability
posterior = sensitivity * base_rate / p_flag                               # Bayes' theorem

companies = 10_000
true_flags = sensitivity * base_rate * companies
false_alarms = false_positive_rate * (1 - base_rate) * companies
print(f"P(flag) = {p_flag:.4f}; P(misstated | flag) = {posterior:.3f}")
print(f"Out of {companies:,} companies: {true_flags:.0f} true flags and {false_alarms:.0f} false alarms")
