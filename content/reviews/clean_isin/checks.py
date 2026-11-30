from qcheck import check, expect


@check("Padding, hyphens, inner spaces and case are all fixed", concept="py.string_methods")
def messy(s):
    s.expect_call("clean_isin", " vh-0000 123456 ", returns="VH0000123456")


@check("A clean identifier is returned unchanged", category="edge", concept="py.string_methods")
def already_clean(s):
    s.expect_call("clean_isin", "VH0000123456", returns="VH0000123456")


@check(
    "Hyphens and spaces are removed wherever they appear",
    concept="py.string_methods",
    feedback="`strip()` only removes characters at the two ends. Something else is needed for characters "
    "in the middle.",
)
def inner_characters(s):
    s.expect_call("clean_isin", "zz 0000-9876-54", returns="ZZ0000987654")


@check("masked_account hides all but the last four characters", concept="py.string_methods")
def masked(s):
    s.expect_call("masked_account", "40017732961", returns="*******2961")


@check(
    "The masked number has the same length as the original",
    category="edge",
    concept="py.string_methods",
    feedback="The number of asterisks depends on the length of the account number: it is whatever is "
    "left after the last four characters.",
)
def masked_length(s):
    s.expect_call("masked_account", "GB29-7781-0042", returns="**********0042")
    s.expect_call("masked_account", "5521", returns="5521")
