from qcheck import CheckFailed, check, expect


def _position_class(s):
    found = s.var("Position")
    expect.true(isinstance(found, type), "`Position` should still be a class.")
    return found


def _make(position_class, ticker, quantity, price):
    try:
        return position_class(ticker, quantity, price)
    except Exception as exc:  # noqa: BLE001 - the playground class may be mid-edit
        raise CheckFailed(
            f"`Position({ticker!r}, {quantity!r}, {price!r})` raised {type(exc).__name__}: {exc}"
        ) from None


@check("== compares ticker, quantity and price")
def e1(s):
    position_class = _position_class(s)
    expect.true("__eq__" in vars(position_class), "Give `Position` an `__eq__` method.")
    ours = _make(position_class, "HLX", 1_500, 84.20)
    theirs = _make(position_class, "HLX", 1_500, 84.20)
    other = _make(position_class, "ORB", 4_000, 31.50)
    expect.true(ours == theirs, "Two positions with the same ticker, quantity and price should be equal.")
    expect.true(not (ours == other), "Positions in different securities should not be equal.")


@check("every position has its own notes")
def e2(s):
    position_class = _position_class(s)
    first = _make(position_class, "HLX", 1_500, 84.20)
    second = _make(position_class, "ORB", 4_000, 31.50)
    first_notes = getattr(first, "notes", None)
    second_notes = getattr(second, "notes", None)
    expect.true(
        isinstance(first_notes, list) and isinstance(second_notes, list),
        "Every position should still have a `notes` list.",
    )
    first_notes.append("only on the first")
    expect.true(
        first_notes is not second_notes and second_notes == [],
        "A note added to one position still appears on another: `notes` is shared.",
    )


@check("a negative price is refused on assignment")
def e3(s):
    position_class = _position_class(s)
    position = _make(position_class, "ORB", 4_000, 31.50)
    try:
        position.price = -31.50
    except ValueError:
        pass
    except Exception as exc:  # noqa: BLE001
        raise CheckFailed(f"Assigning a negative price raised {type(exc).__name__}, not ValueError.") from None
    else:
        raise CheckFailed("Assigning a negative price was accepted.")
    expect.close(position.price, 31.50, what="the price after a refused assignment")
