import sqlite3

from qcheck import CheckFailed, check, expect

INSERT = "INSERT INTO mandates (client_id, risk_profile, max_equity_weight, signed_on) VALUES (?, ?, ?, ?)"


class Trial:
    def __init__(self, s):
        self.db = s.db

    def __enter__(self):
        self.db.execute("SAVEPOINT check_trial")
        return self

    def __exit__(self, *exc):
        self.db.execute("ROLLBACK TO check_trial")
        self.db.execute("RELEASE check_trial")
        return False

    def run(self, params):
        try:
            self.db.execute(INSERT, params)
            return None
        except sqlite3.Error as error:
            return str(error)


@check("Camille's two mandates, recorded", concept="sql.constraints",
       feedback="Create `mandates` with exactly the four columns, insert the two rows, and finish with the SELECT.")
def recorded(s):
    s.expect_result(
        rows=[("C001", "conservative", 0.35, "2026-11-24"), ("C004", "balanced", 0.6, "2026-11-26")],
        columns=["client_id", "risk_profile", "max_equity_weight", "signed_on"],
        ordered=True,
    )


@check("A valid new mandate is accepted, and every impossible one refused", concept="sql.constraints",
       feedback="`REFERENCES clients (client_id)`, `CHECK (risk_profile IN (...))`, `CHECK (max_equity_weight "
       "BETWEEN 0 AND 1)`, `NOT NULL` on every column, `PRIMARY KEY (client_id, signed_on)`. A `STRICT` table "
       "also refuses text in the REAL column outright.")
def rules(s):
    with Trial(s) as trial:
        error = trial.run(("C001", "balanced", 0.5, "2026-12-15"))
        if error:
            raise CheckFailed(f"A new mandate for C001 signed on 2026-12-15 was refused ({error}); a client may sign again later.")
        for params, what in [
            (("C999", "growth", 0.8, "2026-11-30"), "A mandate for client C999, who does not exist"),
            (("C002", "aggressive", 0.8, "2026-11-30"), "A risk profile of 'aggressive'"),
            (("C002", "growth", 1.2, "2026-11-30"), "A maximum equity weight of 1.2"),
            (("C002", "growth", -0.1, "2026-11-30"), "A maximum equity weight of -0.1"),
            (("C002", "growth", "60%", "2026-11-30"), "A maximum equity weight of '60%'"),
            (("C002", None, 0.5, "2026-11-30"), "A mandate with no risk profile"),
            (("C002", "growth", 0.5, None), "A mandate with no signing date"),
            (("C004", "growth", 0.7, "2026-11-26"), "A second mandate for C004 on 2026-11-26"),
        ]:
            error = trial.run(params)
            if error is None:
                raise CheckFailed(f"{what} was accepted.")
            expect.true("no such table" not in error, "There is no table called `mandates`.")


@check("mandates has exactly the four specified columns", category="quality", concept="sql.constraints",
       feedback="`client_id`, `risk_profile`, `max_equity_weight` and `signed_on`, and nothing else: the client's "
       "name and segment already live in `clients`.")
def columns(s):
    found = [row[1].lower() for row in s.query("PRAGMA table_info(mandates)").rows]
    expect.true(found, "There is no table called `mandates`.")
    expect.equal(sorted(found), sorted(["client_id", "risk_profile", "max_equity_weight", "signed_on"]), what="the columns of mandates")
