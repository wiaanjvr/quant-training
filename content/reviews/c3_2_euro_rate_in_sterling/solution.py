def rate_for_currency(rate, quoted_rf_from, coupons_from, quoted_rf_to, coupons_to):
    """The discount rate in another currency for the same risk, from quoted government yields."""
    rf_from = (1 + quoted_rf_from / coupons_from) ** coupons_from - 1
    rf_to = (1 + quoted_rf_to / coupons_to) ** coupons_to - 1
    return (1 + rate) * (1 + rf_to) / (1 + rf_from) - 1
