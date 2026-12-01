import numpy as np

from qcheck import check, expect

BUYS = [("Farrington Family", "2026-05-06"), ("Ashworth Family", "2026-05-07"), ("Whitcombe Family", "2026-05-08")]


def settles_by(trade_date, record_date, cycle):
    return str(np.busday_offset(trade_date, cycle, roll="raise")) <= record_date


@check("A purchase on the day before the record date is on the register at T+1", concept="fin.primary_secondary",
       feedback="Thursday's purchase settles on Friday, the record date itself, which is in time.")
def thursday(s):
    s.expect_call("on_register", "2026-05-07", "2026-05-08", 1, returns=True)


@check("A purchase on the record date itself is too late", category="edge", concept="fin.primary_secondary",
       feedback="Friday's purchase settles on Monday, after the register has been struck.")
def friday(s):
    s.expect_call("on_register", "2026-05-08", "2026-05-08", 1, returns=False)


@check("Longer cycles and weekends", concept="fin.primary_secondary",
       feedback="Count business days only, and use the cycle you are given. Three business days after a Thursday is the Tuesday, not the Sunday.")
def cycles(s):
    for trade_date, record_date, cycle in [("2026-05-06", "2026-05-08", 2), ("2026-05-07", "2026-05-08", 2), ("2026-05-07", "2026-05-11", 3), ("2026-04-30", "2026-05-05", 3)]:
        s.expect_call("on_register", trade_date, record_date, cycle, returns=settles_by(trade_date, record_date, cycle))


@check("The entitled clients, in order", concept="fin.primary_secondary")
def clients(s):
    s.expect_call("entitled", list(BUYS), "2026-05-08", 1, returns=["Farrington Family", "Ashworth Family"])
    s.expect_call("entitled", list(BUYS), "2026-05-08", 2, returns=["Farrington Family"])
