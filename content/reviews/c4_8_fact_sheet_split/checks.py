from qcheck import check, expect, short

LOADINGS = {"MKT_RF": 1.25, "SMB": 0.40, "HML": -0.30}
MEANS = {"MKT_RF": 0.085, "SMB": 0.012, "HML": -0.045}


def result(s, *args, label="0.114, loadings, factor_means"):
    got = s.call("factor_split", *args)
    keys = set(args[1]) | {"alpha"}
    expect.true(isinstance(got, dict) and set(got) == keys,
                f"`factor_split({label})` should return a dict with the keys {sorted(keys)}, but it returned {short(got)}.")
    return got


@check("Each factor's contribution", concept="port.fama_french",
       feedback="A factor's contribution to the mean excess return is the fund's loading on it times the factor's mean.")
def contributions(s):
    got = result(s, 0.114, LOADINGS, MEANS)
    for name in LOADINGS:
        expect.close(got[name], LOADINGS[name] * MEANS[name], kind="closed_form", what=f'factor_split(...)["{name}"]')


@check("Alpha is what the factors leave", concept="port.factor_models",
       feedback="Alpha is the mean excess return minus the sum of the contributions, so that the parts add up exactly.")
def alpha(s):
    got = result(s, 0.114, LOADINGS, MEANS)
    expect.close(got["alpha"], 0.114 - sum(LOADINGS[k] * MEANS[k] for k in LOADINGS), kind="closed_form", what='factor_split(...)["alpha"]')


@check("Any set of factors", category="edge", concept="port.factor_models",
       feedback="The factor names come from the dicts: a five-factor fact sheet works the same way.")
def five(s):
    loads = {"MKT_RF": 0.9, "SMB": 0.1, "HML": 0.2, "QUAL": 0.35, "MOM": -0.05}
    means = {"MKT_RF": 0.06, "SMB": 0.02, "HML": 0.03, "QUAL": 0.025, "MOM": -0.10}
    got = result(s, 0.08, loads, means, label="0.08, five loadings, five means")
    expect.close(got["alpha"], 0.08 - sum(loads[k] * means[k] for k in loads), kind="closed_form", what='factor_split(five factors)["alpha"]')
