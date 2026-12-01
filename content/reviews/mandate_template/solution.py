import copy


def client_mandate(standard, client, extra_exclusions):
    """A new mandate for `client`: the standard one, renamed, with any extra excluded sectors added."""
    mandate = copy.deepcopy(standard)
    mandate["name"] = client
    for sector in extra_exclusions:
        if sector not in mandate["excluded_sectors"]:
            mandate["excluded_sectors"].append(sector)
    return mandate


def shares_state(first, second):
    """True if two mandates share their "excluded_sectors" list or their "limits" dict."""
    return first["excluded_sectors"] is second["excluded_sectors"] or first["limits"] is second["limits"]
