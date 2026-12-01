def aliased_clients(book):
    """Sorted names of the clients whose "holdings" list is the same object as another client's."""
    ...


def assign_model(model, client):
    """A new, fully independent portfolio for `client`: the model's contents plus a "client" key."""
    ...


def untangle(book):
    """A new book with the same contents in which no two clients share any object."""
    ...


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
print(aliased_clients(book))
