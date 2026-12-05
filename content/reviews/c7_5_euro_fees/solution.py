def fees_in_sterling(eur_amount, gbp_per_eur, r_gbp, r_eur, days):
    """Sterling cost of eur_amount delivered in days, at the covered-interest-parity forward."""
    forward = gbp_per_eur * (1 + r_gbp * days / 365) / (1 + r_eur * days / 360)
    return eur_amount * forward


print(fees_in_sterling(68_000, 0.8650, 0.0324, 0.0215, 273))
