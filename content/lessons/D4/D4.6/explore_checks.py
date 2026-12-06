import numpy as np
from qcheck import check, expect

@check("Use a plausible normalising length", id="e1", concept="ml.isolation_forest")
def parameter(s): expect.equal(s.var("parameter"), 8.0, what="parameter")
@check("Score short isolation paths higher", id="e2", concept="ml.anomaly_framing")
def result(s): expect.true(s.var("result")[2] > s.var("result")[0], "A shorter path should receive a larger anomaly score.")
@check("Inspect normalisation sensitivity", id="e3", concept="ml.local_outlier_factor")
def sensitivity(s): expect.true(s.var("sensitivity") != s.var("result"), "Change the normalising length.")
@check("Keep alert review visible", id="e4", concept="ml.anomaly_framing")
def limitation(s): expect.true(len(str(s.var("limitation")).split()) >= 4, "A score is a triage priority, not proof of error.")
