def first_call(price, size, initial, maintenance, long=True):
    """(trigger, leverage) for one fresh futures contract."""
    cushion = (initial - maintenance) / size
    trigger = price - cushion if long else price + cushion
    return trigger, price * size / initial


print(first_call(2081.55, 100, 12_000.0, 10_800.0))
