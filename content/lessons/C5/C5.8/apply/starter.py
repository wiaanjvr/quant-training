# The evidence on the firm's history: policy_table(returns, targets, policies, cost_bps, delta=4.0), then FINDINGS.
import numpy as np
import pandas as pd

MODELS = {
    "cautious": pd.Series({"MWEI": 0.30, "SGBE": 0.60, "KGLD": 0.10}),
    "balanced": pd.Series({"MWEI": 0.55, "SGBE": 0.35, "KGLD": 0.10}),
    "growth": pd.Series({"MWEI": 0.85, "SGBE": 0.10, "KGLD": 0.05}),
    "flagship": pd.Series({"MWEI": 0.40, "HAEF": 0.15, "SGBE": 0.35, "KGLD": 0.10}),
}
POLICIES = {
    "monthly": {"kind": "calendar", "every": "M"},
    "quarterly": {"kind": "calendar", "every": "Q"},
    "annual": {"kind": "calendar", "every": "Y"},
    "band 2% to target": {"kind": "band", "band": 0.02, "to": "target"},
    "band 5% to target": {"kind": "band", "band": 0.05, "to": "target"},
    "band 2% to edge": {"kind": "band", "band": 0.02, "to": "edge"},
    "band 5% to edge": {"kind": "band", "band": 0.05, "to": "edge"},
}
