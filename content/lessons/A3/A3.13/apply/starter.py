import hashlib

import numpy as np
import pandas as pd
import pytest


def sha256_of(path):
    """The SHA-256 fingerprint of a file's bytes, as 64 hexadecimal characters."""
    ...


def read_pinned_prices(path, expected_sha256):
    """The price table at `path`, but only if its bytes are exactly the ones that were signed off.

    Raises ValueError, naming the file and both fingerprints, if the file has changed.
    """
    ...


def bootstrap_one_year(daily_returns, n_paths, seed, days=252):
    """Simulated one-year returns: each path compounds `days` daily returns drawn with replacement."""
    ...


# Your tests: plain functions whose names start with test_ and which take no arguments.


# Scratch area. Dev signed off this morning's prices.csv with this fingerprint.
SIGNED_OFF = "a228230aa9058a0d6af5a0ea5bf2c7c283855649d12f8534ad0f1ccc95320e2a"
