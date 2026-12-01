from qcheck import check, expect


def _trade_class(s):
    trade_class = s.var("Trade")
    expect.true(isinstance(trade_class, type), "`Trade` should still be the dataclass from the starter code")
    return trade_class


@check("position_value was handed text and returned text")
def e1(s):
    nonsense = s.var("nonsense")
    expect.true(
        isinstance(nonsense, str) and nonsense != "",
        'nonsense should be what position_value(3, "41.50") returned',
    )


@check("a corrected copy exists beside the original trade")
def e2(s):
    trade_class = _trade_class(s)
    trade = s.var("trade")
    corrected = s.var("corrected")
    expect.true(isinstance(corrected, trade_class), "corrected should be a Trade built with replace()")
    expect.true(corrected is not trade, "corrected should be a new record, not another name for trade")
    expect.true(corrected.quantity == 1_500, "corrected should have a quantity of 1,500")
    expect.true(trade.quantity != corrected.quantity, "the original trade should keep its own quantity")


@check("Trade refuses a price that is not above zero")
def e3(s):
    trade_class = _trade_class(s)
    expect.raises(ValueError, trade_class, "ORB", 100, -18.20, what='Trade("ORB", 100, -18.20)')
    try:
        trade_class("ORB", 100, 18.20)
    except Exception as exc:  # noqa: BLE001
        expect.true(False, f'Trade("ORB", 100, 18.20) is a sound trade, but building it raised {type(exc).__name__}')
