"""Dev's fund-mix script. It runs. Naledi has stopped trusting it."""
import numpy as np
import pandas as pd


def composition_matrix(factsheets, funds):
    """Asset classes by funds: column j is fund j's shares of equities, bonds and cash."""
    rows = []
    for fund in funds:
        sheet = factsheets[factsheets["fund_id"] == fund].iloc[0]
        rows.append([sheet["equity"], sheet["bonds"], sheet["cash"]])
    return np.array(rows)


def fund_mix(A, target):
    """The fund weights w with A w = target. Raises ValueError if these funds cannot give a unique mix."""
    if np.linalg.det(A) == 0:
        raise ValueError("these funds cannot be combined into a unique mix")
    return np.linalg.inv(A) @ target


def test_known_mix():
    """Kingsmere, Otterburn and Fallowfield reach 60/30/10 with weights Dev worked out by hand."""
    A = np.array([[0.25, 0.55, 0.97], [0.55, 0.40, 0.00], [0.20, 0.05, 0.03]])
    expected = np.array([22 / 57, 25 / 114, 45 / 114])
    assert (fund_mix(A, np.array([0.60, 0.30, 0.10])) == expected).all()


factsheets = pd.read_csv("factsheets.csv")
target = np.array([0.60, 0.30, 0.10])

A = composition_matrix(factsheets, ["KCF", "OBA", "FGE"])
weights = fund_mix(A, target)
print("Kingsmere, Otterburn, Fallowfield:", weights.round(4))
print("multiplied out against the factsheets:", (np.array([[0.25, 0.55, 0.97], [0.55, 0.40, 0.00], [0.20, 0.05, 0.03]]) @ weights).round(4))

naledi = np.array([[0.25, 0.55, 0.55], [0.55, 0.40, 0.40], [0.20, 0.05, 0.05]])   # KCF, OBA, OBI as columns
try:
    print("Naledi's matrix:", fund_mix(naledi, target))
except ValueError as error:
    print("Naledi's matrix refused:", error)
