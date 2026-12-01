from qcheck import check, expect


def _model(s):
    model = s.var("Position")
    expect.true(
        isinstance(model, type) and hasattr(model, "model_validate"),
        "`Position` should still be the Pydantic model from the starter code",
    )
    return model


@check("the faults in a bad row were collected from the ValidationError")
def e1(s):
    problems = s.var("problems")
    expect.true(
        isinstance(problems, list) and len(problems) >= 2,
        "problems should be error.errors(): a list with one entry per fault in the bad row",
    )
    expect.true(
        all(isinstance(item, dict) and "loc" in item and "msg" in item for item in problems),
        "each item of problems should be a dict with `loc` and `msg`, as error.errors() returns them",
    )


@check("the all-text row was refused in strict mode")
def e2(s):
    strict_errors = s.var("strict_errors")
    expect.true(
        isinstance(strict_errors, int) and not isinstance(strict_errors, bool) and strict_errors >= 1,
        "strict_errors should be error.error_count() from validating row with strict=True",
    )
    expect.true("strict" in s.source, "validate the row with `strict=True`")


@check("a before-validator tidies the currency")
def e3(s):
    model = _model(s)
    tidy = s.var("tidy")
    expect.true(isinstance(tidy, model), "tidy should be a Position built with Position.model_validate")
    expect.true(tidy.currency == "ZAR", 'tidy.currency should be "ZAR" once the validator has tidied " zar "')
    try:
        other = model.model_validate({"ticker": "KST", "quantity": 5, "price": 3.12, "currency": "gbp "})
    except Exception as exc:  # noqa: BLE001
        expect.true(False, f'validating a row with the currency "gbp " raised {type(exc).__name__}')
    expect.true(other.currency == "GBP", "the validator should tidy any currency, not only this row's")
