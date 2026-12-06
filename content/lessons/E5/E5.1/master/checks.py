from qcheck import check, expect

REQ={"request_id":"r-1","interactive":True,"estimated_ms":1750,"deadline_ms":2000,
     "requires_revision":False,"max_queue_age_s":0}

@check("Interactive work fits the deadline plus policy overhead", concept="prod.sync_async_workloads")
def sync(s):
    got=s.call("assess_e5_1",REQ)
    expect.equal(got["path"],"sync",what="path")
    expect.equal(got["timeout_ms"],2000,what="timeout_ms")

@check("A slow interactive request degrades visibly", category="edge", concept="prod.ai_reference_architecture")
def interactive_slow(s):
    got=s.call("assess_e5_1",dict(REQ,estimated_ms=1900))
    expect.equal(got["path"],"blocked",what="path")
    expect.equal(got["degraded_mode"],"research_only_notice",what="degraded_mode")

@check("A durable asynchronous job gets an idempotent job id", concept="prod.ai_reference_architecture")
def async_job(s):
    req=dict(REQ,interactive=False,estimated_ms=120000,max_queue_age_s=300)
    got=s.call("assess_e5_1",req)
    expect.equal(got["path"],"async",what="path")
    expect.equal(got["job_id"],"job:r-1",what="job_id")

@check("A queue with no retention cannot hold durable work", category="edge", concept="prod.sync_async_workloads")
def queue(s):
    got=s.call("assess_e5_1",dict(REQ,interactive=False,estimated_ms=1000,max_queue_age_s=10))
    expect.equal(got["path"],"blocked",what="path")

@check("An hour-scale batch remains bounded", category="edge", concept="prod.slo")
def too_large(s):
    got=s.call("assess_e5_1",dict(REQ,interactive=False,estimated_ms=3600001,max_queue_age_s=300))
    expect.true(not got["estimated_slo_met"],"The upper workload bound is enforced.")

@check("Revision flags do not change typed ownership", category="quality", concept="prod.ai_reference_architecture")
def revision(s):
    got=s.call("assess_e5_1",dict(REQ,requires_revision=True))
    expect.equal(got["owner"],"request_handler",what="owner")

@check("The request is not mutated", category="quality", concept="prod.sync_async_workloads")
def immutable(s):
    req=dict(REQ); s.expect_no_mutation("assess_e5_1",req)

@check("Hidden", hidden=True, category="edge", concept="prod.slo",
       feedback="The policy overhead belongs inside the interactive deadline calculation at the exact boundary.")
def hidden_boundary(s):
    got=s.call("assess_e5_1",dict(REQ,estimated_ms=1750,deadline_ms=2000))
    expect.true(got["estimated_slo_met"],"Exactly 2,000 ms fits.")

@check("Hidden", hidden=True, category="quality", concept="prod.ai_reference_architecture",
       feedback="The route input distinguishes real booleans and finite non-negative durations.")
def hidden_types(s):
    expect.raises(ValueError,s.fn("assess_e5_1"),dict(REQ,interactive=1))
