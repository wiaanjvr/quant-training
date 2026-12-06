from qcheck import check, expect

P={"purpose":"research","region":"uk","provider_regions":["uk","eu"],"record":{"client_name":"M Vela","account":"A-1","revenue_m":10.5},
   "required_fields":["revenue_m","client_name"],"labels":["M Vela"],"retention_days":3,"approval_owner":None}

@check("Only required fields cross the provider boundary", concept="prod.pii_handling")
def minimise(s):
    got=s.call("assess_e5_7",P)
    expect.true("account" not in got["minimised_record"],"Extra account data must be removed.")
    expect.equal(got["minimised_record"]["client_name"],"[REDACTED]",what="client_name")

@check("Removal and redaction are counted", category="quality", concept="prod.pii_handling")
def counts(s):
    got=s.call("assess_e5_7",P)
    expect.equal(got["removed_fields"],["account"],what="removed_fields")
    expect.equal(got["redactions"],1,what="redactions")

@check("Disallowed residency blocks the request", category="edge", concept="prod.data_residency_ai")
def region(s):
    got=s.call("assess_e5_7",dict(P,region="us"))
    expect.true(not got["allowed"],"Data cannot route outside permitted regions.")
    expect.equal(got["minimised_record"],{},what="minimised_record")

@check("Client reporting requires named approval", category="edge", concept="prod.policy_guardrails")
def report(s):
    got=s.call("assess_e5_7",dict(P,purpose="client_report"))
    expect.true(got["requires_human"],"Regulated communication needs an owner.")

@check("Extended retention requires audit approval", category="edge", concept="prod.policy_guardrails")
def retention(s):
    got=s.call("assess_e5_7",dict(P,retention_days=8))
    expect.true(not got["allowed"],"Eight-day retention is not automatically permitted.")

@check("A named owner permits an approved extended audit path", concept="prod.policy_guardrails")
def approved(s):
    got=s.call("assess_e5_7",dict(P,retention_days=8,approval_owner="ingrid"))
    expect.true(got["allowed"],"The approved exception follows the policy.")

@check("The original record is unchanged", category="quality", concept="prod.pii_handling")
def immutable(s):
    p=dict(P,record=dict(P["record"])); s.expect_no_mutation("assess_e5_7",p)

@check("Hidden", hidden=True, category="edge", concept="prod.data_residency_ai",
       feedback="Minimisation still occurs only for an allowed region; a denied request must not return the minimised private record.")
def hidden_region(s):
    got=s.call("assess_e5_7",dict(P,region="apac"))
    expect.equal(got["minimised_record"],{},what="minimised_record")

@check("Hidden", hidden=True, category="quality", concept="prod.pii_handling",
       feedback="A retention duration is a non-negative integer, not a boolean or negative coercion.")
def hidden_retention(s):
    expect.raises(ValueError,s.fn("assess_e5_7"),dict(P,retention_days=True))
