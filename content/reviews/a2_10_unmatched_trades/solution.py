def unmatched_slow(custodian_ids, blotter_ids):
    """Dev's version: custodian trade ids that are not on the blotter, each once, in the custodian's order."""
    missing = []
    for trade_id in custodian_ids:
        if trade_id not in blotter_ids and trade_id not in missing:
            missing.append(trade_id)
    return missing


def unmatched(custodian_ids, blotter_ids):
    """The same list as unmatched_slow, without searching a list for every trade."""
    booked = set(blotter_ids)    # built once: each membership test is then a single lookup
    reported = set()
    missing = []
    for trade_id in custodian_ids:
        if trade_id not in booked and trade_id not in reported:
            reported.add(trade_id)
            missing.append(trade_id)    # the list keeps the custodian's order; the sets only answer questions
    return missing
