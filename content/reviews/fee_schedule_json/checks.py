import json
from pathlib import Path

from qcheck import CheckFailed, check, expect, short

SOURCE = "fee_schedule.csv"


def write_file(name, text):
    with open(name, "w", encoding="utf-8", newline="") as handle:
        handle.write(text)


def converted(s, csv_path, json_path, what=None):
    """Call convert_fee_schedule, then load the JSON file it should have written."""
    what = what or f'convert_fee_schedule("{csv_path}", "{json_path}")'
    count = s.call("convert_fee_schedule", csv_path, json_path)
    expect.true(Path(json_path).exists(), f"`{what}` did not create the file `{json_path}`.")
    text = Path(json_path).read_text(encoding="utf-8")
    try:
        tiers = json.loads(text)
    except json.JSONDecodeError as error:
        raise CheckFailed(
            f"After `{what}`, the file `{json_path}` is not valid JSON ({error.msg}). It begins: {short(text[:70])}"
        ) from None
    expect.is_type(tiers, list, what=f"the contents of {json_path}")
    for entry in tiers:
        expect.true(isinstance(entry, dict), f"`{json_path}` should hold a list of dicts, but it contains {short(entry)}.")
    return count, tiers


@check("convert_fee_schedule writes a JSON list with one entry per tier and returns the count", concept="py.csv_json")
def three_tiers(s):
    what = f'convert_fee_schedule("{SOURCE}", "check_fees.json")'
    count, tiers = converted(s, SOURCE, "check_fees.json")
    expect.equal(count, 3, what=what)
    expect.equal([entry.get("tier") for entry in tiers], ["Core", "Private", "Family Office"], what="the tiers in check_fees.json, in order")


@check(
    "Each tier has exactly the three keys, with the minimum as a float",
    category="edge",
    concept="py.csv_json",
    feedback="A CSV value is text, and `\"2,000,000\"` is text that `float()` refuses until the "
    "separators are removed. Written out unconverted, the JSON file would hold a string where the "
    "reporting tool expects a number.",
)
def typed_minimums(s):
    _, tiers = converted(s, SOURCE, "check_types.json")
    for entry, minimum in zip(tiers, [0.0, 2_000_000.0, 10_000_000.0]):
        expect.equal(sorted(entry), ["annual_rate", "min_assets", "tier"], what=f"the keys of the {entry.get('tier')} tier")
        expect.is_type(entry["min_assets"], float, what=f'the "min_assets" of the {entry["tier"]} tier')
        expect.close(entry["min_assets"], minimum, what=f'the "min_assets" of the {entry["tier"]} tier')


@check(
    "Basis points become a decimal rate: 75 bp is 0.0075",
    category="numerical",
    concept="py.csv_json",
    feedback="One basis point is one hundredth of one per cent: 0.0001. A rate of 75 written into the "
    "file would be read by the reporting tool as 7,500%. Convert units at the boundary, once.",
)
def rates_as_decimals(s):
    _, tiers = converted(s, SOURCE, "check_rates.json")
    for entry, rate in zip(tiers, [0.0095, 0.0075, 0.0050]):
        expect.is_type(entry.get("annual_rate"), float, what=f'the "annual_rate" of the {entry.get("tier")} tier')
        expect.close(entry["annual_rate"], rate, tol=1e-12, what=f'the "annual_rate" of the {entry["tier"]} tier')


@check(
    "A schedule with its columns rearranged converts to the same thing",
    category="edge",
    concept="py.csv_json",
    feedback="Take each value by its heading, as `csv.DictReader` allows, and the order of the columns "
    "stops mattering. Taking the second or third value of each row works only until Compliance add a column.",
)
def rearranged(s):
    write_file(
        "check_rearranged.csv",
        'effective_from,annual_fee_bp,approved_by,tier,min_assets\n'
        '2026-01-01,110,E.V.,Starter,0\n'
        '2026-01-01,62.5,E.V.,Dynasty,"25,000,000"\n',
    )
    count, tiers = converted(s, "check_rearranged.csv", "check_rearranged.json", "convert_fee_schedule on a rearranged schedule")
    expect.equal(count, 2, what="the number of tiers converted from a rearranged schedule")
    expect.equal([entry.get("tier") for entry in tiers], ["Starter", "Dynasty"], what="the tiers converted")
    expect.close(tiers[1].get("min_assets"), 25_000_000.0, what='the "min_assets" of the Dynasty tier')
    expect.close(tiers[1].get("annual_rate"), 0.00625, tol=1e-12, what='the "annual_rate" of the Dynasty tier')


@check("rate_for reads the JSON file and returns the tier's rate", concept="py.files")
def reads_back(s):
    schedule = [
        {"tier": "Core", "min_assets": 0.0, "annual_rate": 0.0095},
        {"tier": "Private", "min_assets": 2000000.0, "annual_rate": 0.0075},
    ]
    write_file("check_schedule.json", json.dumps(schedule, indent=2))
    s.expect_call("rate_for", "check_schedule.json", "Private", returns=0.0075, tol=1e-12)
    s.expect_call("rate_for", "check_schedule.json", "Core", returns=0.0095, tol=1e-12)


@check(
    "rate_for: a tier that is not in the file raises ValueError naming it",
    category="edge",
    concept="py.files",
    feedback="Returning None, or 0.0, for an unknown tier would bill a client nothing and say nothing. "
    "If the loop finishes without finding the tier, raise a `ValueError` with the tier in the message.",
)
def unknown_tier(s):
    write_file("check_schedule_2.json", json.dumps([{"tier": "Core", "min_assets": 0.0, "annual_rate": 0.0095}]))
    error = expect.raises(ValueError, s.fn("rate_for"), "check_schedule_2.json", "Platinum")
    expect.true(
        "Platinum" in str(error),
        f'`rate_for("check_schedule_2.json", "Platinum")` raised ValueError with the message {str(error)!r}. '
        "The message should name the tier that was asked for.",
    )


@check("What convert_fee_schedule writes, rate_for can read", concept="py.files")
def end_to_end(s):
    converted(s, SOURCE, "check_end_to_end.json")
    s.expect_call("rate_for", "check_end_to_end.json", "Family Office", returns=0.005, tol=1e-12)
