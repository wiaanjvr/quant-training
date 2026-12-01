import copy


def aliased_clients(book):
    """Sorted names of the clients whose "holdings" list is the same object as another client's."""
    owners = {}
    for client, portfolio in book.items():
        key = id(portfolio["holdings"])
        if key not in owners:
            owners[key] = []
        owners[key].append(client)
    tangled = []
    for names in owners.values():
        if len(names) > 1:
            tangled.extend(names)
    return sorted(tangled)


def assign_model(model, client):
    """A new, fully independent portfolio for `client`: the model's contents plus a "client" key."""
    portfolio = copy.deepcopy(model)
    portfolio["client"] = client
    return portfolio


def untangle(book):
    """A new book with the same contents in which no two clients share any object."""
    # One deepcopy per client. copy.deepcopy(book) would keep the clients tangled with each other.
    return {client: copy.deepcopy(portfolio) for client, portfolio in book.items()}


# Scratch area: the book as Dev built it. Okafor, Hartwell and Lindqvist are tangled; Adeyemi is not.
balanced = {
    "model": "Balanced",
    "holdings": [
        {"ticker": "HLX", "weight": 0.40},
        {"ticker": "ORB", "weight": 0.35},
        {"ticker": "VHG", "weight": 0.25},
    ],
}
book = {
    "Okafor": balanced,
    "Hartwell": balanced,
    "Lindqvist": dict(balanced),
    "Adeyemi": {"model": "Balanced", "holdings": [{"ticker": "HLX", "weight": 0.40}]},
}
print("tangled before:", aliased_clients(book))
print("tangled after: ", aliased_clients(untangle(book)))
