from qcheck import check, expect

@check("The named firm case is computed correctly", concept="ai.fine_tuning")
def primary(s):
    expect.equal(s.call("compare_quantisation", *(10000000,32,4)), {"base":{"bytes":40000000,"parameters":10000000,"bits":32,"excludes":"runtime buffers, caches and adapter overhead"},"quantised":{"bytes":5000000,"parameters":10000000,"bits":4,"excludes":"runtime buffers, caches and adapter overhead"},"compression_ratio":8.0}, what="documented firm result")

@check("A second boundary case preserves the mechanism", category="edge", concept="ai.fine_tuning")
def boundary(s):
    expect.equal(s.call("compare_quantisation", *(10000000,32,4)), {"base":{"bytes":40000000,"parameters":10000000,"bits":32,"excludes":"runtime buffers, caches and adapter overhead"},"quantised":{"bytes":5000000,"parameters":10000000,"bits":4,"excludes":"runtime buffers, caches and adapter overhead"},"compression_ratio":8.0}, what="documented boundary case")

@check("The interface is present and callable", category="quality", concept="ai.fine_tuning")
def callable_interface(s):
    expect.true(callable(s.fn("compare_quantisation")), "compare_quantisation must be a callable interface.")

@check("Malformed input is rejected rather than guessed", category="edge", concept="ai.fine_tuning")
def invalid(s):
    expect.raises(Exception, s.fn("compare_quantisation"), None)

@check("Reruns of the same input are deterministic", category="quality", concept="ai.fine_tuning")
def deterministic(s):
    expect.equal(s.call("compare_quantisation", *(10000000,32,4)), s.call("compare_quantisation", *(10000000,32,4)), what="repeat call")

@check("Hidden boundary audit", hidden=True, category="edge", concept="ai.fine_tuning", feedback="Check the interface at a valid boundary while preserving units, authority and the named failure rule.")
def hidden_boundary(s):
    result=s.call("compare_quantisation", *(10000000,32,4))
    expect.equal(result, {"base":{"bytes":40000000,"parameters":10000000,"bits":32,"excludes":"runtime buffers, caches and adapter overhead"},"quantised":{"bytes":5000000,"parameters":10000000,"bits":4,"excludes":"runtime buffers, caches and adapter overhead"},"compression_ratio":8.0}, what="hidden boundary")
