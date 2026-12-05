"""Use the reviewed earlier parts to run the entire CAP03 study from raw frozen inputs."""
import json
from pathlib import Path

import pandas as pd

from cap03_platform import (
    PROTOCOL, audit_dataset, build_dataset, costed_active_returns, evaluate_signals,
    founder_signals, holm_adjust, pre_register, validation,
)


# Implement run_study, its self-checking tests, FINDINGS and REPRODUCIBILITY.
