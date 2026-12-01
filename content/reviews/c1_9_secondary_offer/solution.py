def stake_multiples(calls, distributions, nav, offer=1.0):
    """dpi, tvpi and tvpi_if_sold at offer times the NAV."""
    paid_in, paid_out = sum(calls), sum(distributions)
    return {
        "dpi": paid_out / paid_in,
        "tvpi": (paid_out + nav) / paid_in,
        "tvpi_if_sold": (paid_out + offer * nav) / paid_in,
    }


print(stake_multiples([1_200_000, 1_500_000, 800_000], [300_000, 600_000], 3_100_000, offer=0.85))
