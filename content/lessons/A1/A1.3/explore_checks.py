from qcheck import check, expect


@check("TRN was added to the book")
def e1(s):
    holdings = s.var("holdings")
    expect.true(isinstance(holdings, dict) and "TRN" in holdings, "holdings should contain TRN")


@check("backup is another name for the same dictionary")
def e2(s):
    holdings = s.var("holdings")
    backup = s.var("backup")
    expect.true(backup is holdings, "backup should be assigned directly from holdings, without copying")
    expect.true(holdings.get("HLX") == 0, "set backup['HLX'] to 0 and look at holdings['HLX']")


@check("overlap was answered with set operators")
def e3(s):
    vale = s.var("vale")
    okafor = s.var("okafor")
    common = s.var("common")
    only_vale = s.var("only_vale")
    expect.true(isinstance(vale, set) and isinstance(okafor, set), "vale and okafor should be sets")
    expect.true(isinstance(common, set) and common and common == vale & okafor, "common should be vale & okafor")
    expect.true(isinstance(only_vale, set) and only_vale == vale - okafor, "only_vale should be vale - okafor")
