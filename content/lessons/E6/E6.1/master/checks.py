from qcheck import check, expect

def field(name,value,page=10,confidence=0.95):
    return {"name":name,"value":value,"confidence":confidence,"page":page,"source_kind":"reported"}
X={"company_id":"NB","period":"FY2026","currency":"GBP","unit":"m","source_pages":[10,11], "tolerance":0.01,
   "fields":[field("assets",100),field("liabilities",60),field("equity",40),field("operating_profit",12,11),
             field("revenue",80,11),field("cash_from_operations",15,11),field("capex",5,11)]}

@check("Accounting identity and operating metrics reconcile", concept="ai.accounting_validation")
def reconcile(s):
    got=s.call("assess_e6_1",X)
    expect.close(got["balance_residual"],0.0,kind="numerical",what="balance_residual")
    expect.close(got["operating_margin"],0.15,kind="numerical",what="operating_margin")
    expect.close(got["free_cash_flow"],10.0,kind="numerical",what="free_cash_flow")

@check("A balance mismatch enters the exception queue", category="edge", concept="ai.accounting_validation")
def balance(s):
    x=dict(X,fields=[dict(f) for f in X["fields"]]); x["fields"][0]["value"]=101
    got=s.call("assess_e6_1",x)
    expect.true("balance_residual" in got["exceptions"],"The residual must be explicit.")
    expect.true(got["review_required"],"Accounting mismatch needs a reviewer.")

@check("A zero revenue denominator is not divided", category="edge", concept="ai.statement_extraction")
def zero(s):
    fs=[dict(f) for f in X["fields"]]
    fs[4]["value"]=0
    got=s.call("assess_e6_1",dict(X,fields=fs))
    expect.true(got["operating_margin"] is None,"No ratio should be invented.")
    expect.true("revenue" in got["exceptions"],"Revenue exception must be visible.")

@check("A page outside the source list is an exception", category="edge", concept="ai.extraction_review")
def page(s):
    fs=[dict(f) for f in X["fields"]]; fs[0]["page"]=99
    expect.true("assets" in s.call("assess_e6_1",dict(X,fields=fs))["exceptions"],"Source location matters.")

@check("Confidence below or above the range is an exception", category="edge", concept="ai.extraction_review")
def confidence(s):
    fs=[dict(f) for f in X["fields"]]; fs[0]["confidence"]=1.1
    expect.true("assets" in s.call("assess_e6_1",dict(X,fields=fs))["exceptions"],"Confidence must be bounded.")

@check("Missing financial fields cannot form an extraction", category="edge", concept="ai.statement_extraction")
def missing(s):
    expect.raises(ValueError,s.fn("assess_e6_1"),dict(X,fields=X["fields"][:-1]))

@check("The filing payload remains unchanged", category="quality", concept="ai.statement_extraction")
def immutable(s):
    x={"company_id":"NB","period":"FY","currency":"GBP","unit":"m","source_pages":[1],"tolerance":0.1,
       "fields":[field("assets",1,1),field("liabilities",0,1),field("equity",1,1),field("operating_profit",1,1),
                field("revenue",1,1),field("cash_from_operations",1,1),field("capex",0,1)]}
    s.expect_no_mutation("assess_e6_1",x)

@check("Hidden", hidden=True, category="edge", concept="ai.accounting_validation",
       feedback="Tolerance applies to the absolute balance residual; a negative residual is just as invalid.")
def hidden_negative(s):
    fs=[dict(f) for f in X["fields"]]; fs[0]["value"]=99
    expect.true(not s.call("assess_e6_1",dict(X,fields=fs))["balanced"],"A negative residual is a failed identity.")

@check("Hidden", hidden=True, category="quality", concept="ai.extraction_review",
       feedback="Duplicate statement-field names and non-finite amounts would make the extraction ambiguous.")
def hidden_duplicate(s):
    expect.raises(ValueError,s.fn("assess_e6_1"),dict(X,fields=X["fields"]+[X["fields"][0]]))
