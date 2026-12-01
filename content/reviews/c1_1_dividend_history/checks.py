from qcheck import check, expect

DIVIDENDS = {"2022-05-12": 0.48, "2023-05-11": 0.52, "2024-05-16": 0.57, "2025-05-15": 0.21, "2026-05-14": 0.23}


@check("Dividends before the split are restated", concept="fin.corporate_actions",
       feedback="A dividend paid on one old share is spread across `ratio` new shares.")
def restated(s):
    result = s.call("dividends_in_todays_shares", dict(DIVIDENDS), "2024-07-01", 3)
    expect.close(result["2022-05-12"], 0.16, kind="closed_form", what="result['2022-05-12']")
    expect.close(result["2024-05-16"], 0.19, kind="closed_form", what="result['2024-05-16']")


@check("Dividends after the split are unchanged", category="edge", concept="fin.corporate_actions")
def after(s):
    result = s.call("dividends_in_todays_shares", dict(DIVIDENDS), "2024-07-01", 3)
    expect.close(result["2025-05-15"], 0.21, kind="closed_form", what="result['2025-05-15']")


@check("A reverse split restates upwards", category="edge", concept="fin.corporate_actions")
def reverse(s):
    result = s.call("dividends_in_todays_shares", {"2025-03-01": 0.02, "2026-03-01": 0.25}, "2025-09-01", 0.1)
    expect.close(result["2025-03-01"], 0.2, kind="closed_form", what="result['2025-03-01'] after a 1-for-10 reverse split")


@check("The input is not changed", category="quality", concept="fin.corporate_actions")
def no_mutation(s):
    s.expect_no_mutation("dividends_in_todays_shares", dict(DIVIDENDS), "2024-07-01", 3)
