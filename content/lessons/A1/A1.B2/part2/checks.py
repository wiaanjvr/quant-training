import copy
import csv
import importlib
import json

from qcheck import CheckFailed, check, expect

SECURITIES = {"ALD": "USD", "NGB": "USD", "KSC": "USD", "RVD": "EUR", "STC": "GBP", "DNP": "ZAR"}
FX = {"USD": 1.0, "GBP": 1.25, "EUR": 1.1, "ZAR": 0.05}
TEXT_KEYS = ["account", "ticker", "currency"]
NUMBER_KEYS = ["quantity", "price", "market_value", "market_value_usd"]
CALL = "clean_position(row, securities, fx_rates)"

FIRST_RULE = (
    "Apply the rules in the order of the table and stop at the first one that fails. The message of the "
    "ValueError must be the reason exactly as the table writes it, because the reasons are counted "
    "later."
)
TOLERANCE = (
    "Quantity times price is float arithmetic, and the custodian's figure was rounded to the cent. Two "
    "amounts agree when they differ by less than half a cent; `==` reports breaks that do not exist."
)
EVERY_ROW = (
    "Every row must end in exactly one of the two lists. Put the `try` inside the loop, so that a bad "
    "row costs one row and the load carries on, and keep the row and the reason when it fails."
)


def raw(line, account="VH-1001", ticker="ALD", quantity="1200", price="66.50", currency="USD", market_value="79800.00"):
    """A raw row, as part 1 produces it."""
    return {
        "line": line,
        "account": account,
        "ticker": ticker,
        "quantity": quantity,
        "price": price,
        "currency": currency,
        "market_value": market_value,
    }


def expect_record(record, expected, label):
    if record is None:
        raise CheckFailed(f"`{label}` returned None. It must return the clean record.")
    expect.is_type(record, dict, what=label)
    wanted = TEXT_KEYS + NUMBER_KEYS
    missing = [key for key in wanted if key not in record]
    extra = [key for key in record if key not in wanted]
    expect.true(not missing, f"The record from `{label}` is missing these keys: {missing}.")
    expect.true(not extra, f"The record from `{label}` has keys the specification does not list: {extra}.")
    for key in TEXT_KEYS:
        expect.equal(record[key], expected[key], what=f'{label}["{key}"]')
    for key in NUMBER_KEYS:
        expect.is_type(record[key], float, what=f'{label}["{key}"]')
        expect.close(record[key], expected[key], tol=1e-6, what=f'{label}["{key}"]')


def expect_reason(s, row, reason, description, fx=None):
    label = f"{CALL} for a row with {description}"
    error = expect.raises(ValueError, s.fn("clean_position"), copy.deepcopy(row), dict(SECURITIES), dict(fx or FX), what=label)
    if str(error) != reason:
        raise CheckFailed(f"`{label}` should raise ValueError('{reason}'), but its message was {str(error)!r}.")


def split(s, rows, securities=None, fx=None, label="ingest(rows, securities, fx_rates)"):
    result = s.call("ingest", rows, securities or SECURITIES, fx or FX)
    if result is None:
        raise CheckFailed(f"`{label}` returned None. It must return the two lists: holdings and rejects.")
    expect.true(
        isinstance(result, (tuple, list)) and len(result) == 2,
        f"`{label}` should return two things, the holdings and the rejects, as `return holdings, rejects`.",
    )
    holdings, rejects = result
    expect.is_type(holdings, list, what="the holdings from ingest")
    expect.is_type(rejects, list, what="the rejects from ingest")
    for reject in rejects:
        expect.is_type(reject, dict, what="each reject from ingest")
        expect.true("reason" in reject and "line" in reject, "Every reject needs the row's `line` and a `reason`.")
    return holdings, rejects


@check("A sound row becomes a clean, typed record", concept="py.validation")
def clean_valid(s):
    record = s.call("clean_position", raw(2), SECURITIES, FX)
    expect_record(
        record,
        {"account": "VH-1001", "ticker": "ALD", "currency": "USD", "quantity": 1200.0, "price": 66.5,
         "market_value": 79800.0, "market_value_usd": 79800.0},
        CALL,
    )
    record = s.call("clean_position", raw(33, "VH-1005", "STC", "9000", "10.75", "GBP", "96750.00"), SECURITIES, FX)
    expect_record(
        record,
        {"account": "VH-1005", "ticker": "STC", "currency": "GBP", "quantity": 9000.0, "price": 10.75,
         "market_value": 96750.0, "market_value_usd": 120937.5},
        CALL,
    )


@check(
    "Untidy but sound text is cleaned, not rejected",
    concept="py.dicts",
    feedback="Stray spaces, lower case and thousands separators are untidiness, not faults. Clean each "
    "field first, then judge it: strip and upper-case the three text fields, and remove the commas "
    "from a number before converting it.",
)
def clean_untidy(s):
    row = raw(14, " vh-1003", " rvd ", "6,000", " 22.50 ", " eur", "135,000.00")
    record = s.call("clean_position", row, SECURITIES, FX)
    expect_record(
        record,
        {"account": "VH-1003", "ticker": "RVD", "currency": "EUR", "quantity": 6000.0, "price": 22.5,
         "market_value": 135000.0, "market_value_usd": 148500.0},
        CALL,
    )


@check("Each rule rejects with its own reason", concept="py.exceptions", feedback=FIRST_RULE)
def reasons_table(s):
    expect_reason(s, raw(5, account="   "), "missing account", "a blank account")
    expect_reason(s, raw(5, ticker=""), "missing ticker", "an empty ticker")
    expect_reason(s, raw(5, ticker="HLX"), "unknown ticker", "a ticker that is not in the universe")
    expect_reason(s, raw(5, currency="GBP"), "currency mismatch", "a currency other than the listing currency")
    expect_reason(s, raw(5, quantity="n/a"), "bad quantity", "a quantity of 'n/a'")
    expect_reason(s, raw(5, quantity="", market_value="0.00"), "bad quantity", "an empty quantity")
    expect_reason(s, raw(5, quantity="0", market_value="0.00"), "non-positive quantity", "a quantity of 0")
    expect_reason(s, raw(5, quantity="-1200", market_value="-79800.00"), "non-positive quantity", "a negative quantity")
    expect_reason(s, raw(5, price=""), "bad price", "an empty price")
    expect_reason(s, raw(5, price="0.00", market_value="0.00"), "non-positive price", "a price of 0.00")
    expect_reason(s, raw(5, market_value="#N/A"), "bad market value", "a market value of '#N/A'")
    expect_reason(s, raw(5, market_value="78900.00"), "market value break", "a market value that is not quantity x price")
    no_zar = {"USD": 1.0, "GBP": 1.25, "EUR": 1.1}
    expect_reason(s, raw(6, ticker="DNP", currency="ZAR"), "no fx rate", "a currency the rate file does not cover", fx=no_zar)


@check("When several rules fail, the first in the table gives the reason", category="edge", concept="py.validation", feedback=FIRST_RULE)
def rule_order(s):
    expect_reason(s, raw(7, account="", ticker="HLX"), "missing account", "no account and an unknown ticker")
    expect_reason(s, raw(7, ticker="HLX", quantity="n/a"), "unknown ticker", "an unknown ticker and a bad quantity")
    expect_reason(s, raw(7, currency="EUR", price="0"), "currency mismatch", "the wrong currency and a zero price")
    expect_reason(s, raw(7, quantity="n/a", price=""), "bad quantity", "a bad quantity and a bad price")
    expect_reason(s, raw(7, quantity="-5", market_value="1.00"), "non-positive quantity", "a negative quantity and a market value break")
    expect_reason(s, raw(7, price="", market_value="#N/A"), "bad price", "a bad price and a bad market value")


@check("Market value is compared with quantity x price to the cent", category="numerical", concept="py.float_precision", feedback=TOLERANCE)
def value_tolerance(s):
    noisy = raw(2, quantity="12,000", price="66.43", market_value="797,160.00")
    record = s.call("clean_position", noisy, SECURITIES, FX)
    expect.true(
        isinstance(record, dict) and "market_value" in record,
        f"`{CALL}` should accept 12,000 x 66.43 against a stated 797,160.00.",
    )
    expect.close(record["market_value"], 797160.0, tol=1e-6, what=f'{CALL}["market_value"]')
    small = raw(3, ticker="NGB", quantity="3", price="0.10", market_value="0.30")
    record = s.call("clean_position", small, SECURITIES, FX)
    expect.true(isinstance(record, dict), f"`{CALL}` should accept 3 x 0.10 against a stated 0.30.")
    expect_reason(s, raw(4, market_value="79800.01"), "market value break", "a market value one cent too high")
    expect_reason(s, raw(4, market_value="79799.99"), "market value break", "a market value one cent too low")


@check("ingest sorts every row into holdings or rejects, and keeps the evidence", concept="py.exceptions", feedback=EVERY_ROW)
def ingest_split(s):
    rows = [
        raw(2),
        raw(3, ticker="HLX"),
        raw(4, "VH-1003", " rvd ", "6,000", "22.50", "EUR", "135,000.00"),
        raw(5, ticker="NGB", quantity="n/a", price="202.50", market_value="0.00"),
        raw(6, "VH-1005", "STC", "9000", "10.75", "GBP", "96750.00"),
    ]
    holdings, rejects = split(s, rows)
    expect.equal(
        [(record["account"], record["ticker"]) for record in holdings],
        [("VH-1001", "ALD"), ("VH-1003", "RVD"), ("VH-1005", "STC")],
        what="(account, ticker) of the holdings from ingest",
    )
    expect.equal(
        [(reject["line"], reject["reason"]) for reject in rejects],
        [(3, "unknown ticker"), (5, "bad quantity")],
        what="(line, reason) of the rejects from ingest",
    )
    expect.equal(len(holdings) + len(rejects), len(rows), what="accepted plus rejected")
    expected_reject = dict(rows[3])
    expected_reject["reason"] = "bad quantity"
    expect.equal(rejects[1], expected_reject, what="the reject for line 5 (the row as it arrived, plus its reason)")


@check(
    "A second position in the same account and ticker is rejected as a duplicate",
    concept="py.dicts",
    feedback="Remember which (account, ticker) pairs have already been accepted, and compare after "
    "cleaning: ' ald ' in account 'vh-1001' is the same position as 'ALD' in 'VH-1001'. The same "
    "ticker in a different account is a different position.",
)
def ingest_duplicates(s):
    rows = [
        raw(2),
        raw(3, account="VH-1003"),
        raw(4, account="vh-1001 ", ticker=" ald"),
        raw(5, ticker="NGB", quantity="850", price="202.50", market_value="172125.00"),
        raw(6),
    ]
    holdings, rejects = split(s, rows)
    expect.equal(
        [(record["account"], record["ticker"]) for record in holdings],
        [("VH-1001", "ALD"), ("VH-1003", "ALD"), ("VH-1001", "NGB")],
        what="(account, ticker) of the holdings from ingest",
    )
    expect.equal(
        [(reject["line"], reject["reason"]) for reject in rejects],
        [(4, "duplicate position"), (6, "duplicate position")],
        what="(line, reason) of the rejects from ingest",
    )


@check(
    "The real export splits into 35 holdings and 12 rejects",
    concept="py.validation",
    feedback="Compare the line numbers and reasons in the message with the table of rules. If sound "
    "rows are being rejected with 'market value break', the comparison of amounts is too strict: two "
    "amounts agree when they differ by less than half a cent.",
)
def ingest_real(s):
    rows = []
    with open("positions.csv", newline="", encoding="utf-8") as handle:
        reader = csv.reader(handle)
        for fields in reader:
            if len(fields) == 6 and reader.line_num > 1:
                row = {"line": reader.line_num}
                row.update(zip(["account", "ticker", "quantity", "price", "currency", "market_value"], fields))
                rows.append(row)
    universe = importlib.import_module("vh.universe").load_universe("universe.csv")
    securities = {record["ticker"]: record["currency"] for record in universe}
    with open("fx_rates.json", encoding="utf-8") as handle:
        fx = {code: float(rate) for code, rate in json.load(handle)["rates"].items()}
    holdings, rejects = split(s, rows, securities, fx, label="ingest(rows, securities, fx_rates) on the real files")
    expected = [
        (7, "unknown ticker"), (12, "non-positive price"), (16, "missing ticker"), (19, "non-positive quantity"),
        (22, "bad market value"), (27, "currency mismatch"), (31, "market value break"),
        (34, "non-positive quantity"), (39, "bad quantity"), (42, "bad price"), (46, "duplicate position"),
        (49, "missing account"),
    ]
    found = [(reject["line"], reject["reason"]) for reject in rejects]
    wrong = [item for item in found if item not in expected]
    missed = [item for item in expected if item not in found]
    expect.true(not wrong, f"These rows of the real export were rejected and should not have been, or have the wrong reason: {wrong[:4]}.")
    expect.true(not missed, f"These rows of the real export should have been rejected like this: {missed[:4]}.")
    expect.equal(found, expected, what="(line, reason) of the rejects, in file order")
    expect.equal(len(holdings), 35, what="the number of holdings accepted from the real export")
    total = sum(record["market_value_usd"] for record in holdings)
    expect.close(total, 36116282.79, tol=0.01, what="the total market value in US dollars of the accepted holdings")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.validation",
    feedback="A hidden case sends text that `float()` accepts but that is not a quantity or a price: "
    "`nan`, `inf` and `-inf`. A comparison with `nan` is always False, so `value <= 0` lets it through "
    "unless you test for it first; `math.isfinite` does. Other hidden rows hold words, two decimal "
    "points and a lone minus sign, and some are sound rows written with thousands separators and "
    "surrounding spaces.",
)
def not_numbers(s):
    for text in ["nan", "NaN", "inf", "-inf", "abc", "1.2.3", "-", " "]:
        expect_reason(s, raw(8, quantity=text), "bad quantity", "an unusable quantity")
        expect_reason(s, raw(8, price=text), "bad price", "an unusable price")
        expect_reason(s, raw(8, market_value=text), "bad market value", "an unusable market value")
    row = raw(9, "VH-1004", "KSC", " 3,000 ", "164.50", "usd", " 493,500.00")
    record = s.call("clean_position", row, SECURITIES, FX)
    expect_record(
        record,
        {"account": "VH-1004", "ticker": "KSC", "currency": "USD", "quantity": 3000.0, "price": 164.5,
         "market_value": 493500.0, "market_value_usd": 493500.0},
        CALL,
    )
    row = raw(10, "VH-1001", "DNP", "25000", "134.50", "ZAR", "3362500.00")
    record = s.call("clean_position", row, SECURITIES, FX)
    expect.close(record["market_value_usd"], 168125.0, tol=1e-6, what="market_value_usd")


@check(
    "Hidden check",
    hidden=True,
    category="edge",
    concept="py.exceptions",
    feedback="A hidden case checks the edges of the split. A position is a duplicate only of one that "
    "was accepted: if the first copy was rejected, a later sound copy is the first good one. A batch in "
    "which every row fails gives no holdings and a reject for each row; an empty batch gives two empty "
    "lists. The rows you are given must be left exactly as they were, and each reject must carry the "
    "original text, not the cleaned text.",
)
def ingest_edges(s):
    rows = [
        raw(2, quantity="n/a"),
        raw(3, account=" vh-1001", ticker="ald "),
        raw(4),
        raw(5, "VH-1003", "RVD", "6000", "22.50", "USD", "135000.00"),
        raw(6, "VH-1003", "RVD", "6000", "22.50", "EUR", "135000.00"),
    ]
    before = copy.deepcopy(rows)
    result = s.fn("ingest")(rows, dict(SECURITIES), dict(FX))
    expect.true(rows == before, "rows changed")
    holdings, rejects = result
    expect.equal([(r["account"], r["ticker"]) for r in holdings], [("VH-1001", "ALD"), ("VH-1003", "RVD")], what="holdings")
    expect.equal(
        [(r["line"], r["reason"]) for r in rejects],
        [(2, "bad quantity"), (4, "duplicate position"), (5, "currency mismatch")],
        what="rejects",
    )
    holdings, rejects = split(s, [raw(2, ticker="HLX"), raw(3, price="0"), raw(4, account="")])
    expect.equal(holdings, [], what="holdings")
    expect.equal([r["reason"] for r in rejects], ["unknown ticker", "non-positive price", "missing account"], what="reasons")
    expect.equal(rejects[2]["account"], "", what="raw account")
    holdings, rejects = split(s, [])
    expect.equal((holdings, rejects), ([], []), what="ingest([])")
    untidy = raw(7, account=" vh-1003", ticker=" hlx ", quantity="6,000")
    holdings, rejects = split(s, [untidy])
    expect.equal(rejects[0]["ticker"], " hlx ", what="raw ticker")
    expect.equal(rejects[0]["account"], " vh-1003", what="raw account")
    expect.equal(rejects[0]["quantity"], "6,000", what="raw quantity")
