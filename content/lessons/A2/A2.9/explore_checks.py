from qcheck import check, expect


@check("lindqvist is an independent deep copy of the model")
def e1(s):
    balanced = s.var("balanced")
    lindqvist = s.var("lindqvist")
    expect.true(
        isinstance(lindqvist, dict) and isinstance(lindqvist.get("holdings"), list),
        "`lindqvist` should be a copy of `balanced`: a dict with a \"holdings\" list",
    )
    expect.true("TMS" in lindqvist["holdings"], "append \"TMS\" to `lindqvist[\"holdings\"]`")
    expect.true(
        isinstance(balanced, dict) and isinstance(balanced.get("holdings"), list),
        "`balanced` should still be the model portfolio",
    )
    expect.true(
        lindqvist["holdings"] is not balanced["holdings"] and "TMS" not in balanced["holdings"],
        "`lindqvist` still shares its holdings list with `balanced`; use `copy.deepcopy`",
    )


@check("the snapshot was freed when its last reference was removed")
def e2(s):
    expect.true(
        "freed: month-end book" in s.stdout,
        "nothing has been freed yet: remove the last reference with `del backup`",
    )
    expect.true("end of section 2" in s.stdout, "print \"end of section 2\" on the line after `del backup`")


@check("Bar declares its attributes with __slots__")
def e3(s):
    bar_class = s.var("Bar")
    expect.true(isinstance(bar_class, type), "`Bar` should still be the bar class")
    expect.true("__slots__" in vars(bar_class), "give `Bar` a `__slots__` line listing its three attributes")
    bar = bar_class("HLX", 1, 104.25)
    expect.true(not hasattr(bar, "__dict__"), "instances of `Bar` still carry a `__dict__`")
