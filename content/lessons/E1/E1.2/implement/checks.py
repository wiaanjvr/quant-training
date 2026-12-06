from qcheck import check, expect

@check("The named firm case is computed correctly", concept="ai.neural_networks")
def primary(s):
    expect.equal(s.call("single_neuron", *([1.0,-2.0],[0.7,-0.4],0.2)), {"logit":1.7,"probability":0.8455347349164652}, what="documented firm result")

@check("A second boundary case preserves the mechanism", category="edge", concept="ai.neural_networks")
def boundary(s):
    expect.equal(s.call("single_neuron", *([0.0],[0.0],0.0)), {"logit":0.0,"probability":0.5}, what="documented boundary case")

@check("The interface is present and callable", category="quality", concept="ai.neural_networks")
def callable_interface(s):
    expect.true(callable(s.fn("single_neuron")), "single_neuron must be a callable interface.")

@check("Malformed input is rejected rather than guessed", category="edge", concept="ai.neural_networks")
def invalid(s):
    expect.raises(Exception, s.fn("single_neuron"), None)

@check("Reruns of the same input are deterministic", category="quality", concept="ai.neural_networks")
def deterministic(s):
    expect.equal(s.call("single_neuron", *([1.0,-2.0],[0.7,-0.4],0.2)), s.call("single_neuron", *([1.0,-2.0],[0.7,-0.4],0.2)), what="repeat call")

@check("Hidden boundary audit", hidden=True, category="edge", concept="ai.neural_networks", feedback="Check the interface at a valid boundary while preserving units, authority and the named failure rule.")
def hidden_boundary(s):
    result=s.call("single_neuron", *([0.0],[0.0],0.0))
    expect.equal(result, {"logit":0.0,"probability":0.5}, what="hidden boundary")
