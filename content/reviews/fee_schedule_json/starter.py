import csv
import json


def convert_fee_schedule(csv_path, json_path):
    """Convert the fee schedule CSV to a JSON list of tiers. Returns the number of tiers written."""
    ...


def rate_for(json_path, tier):
    """Annual fee rate, as a decimal, of the named tier in the JSON file. Raises ValueError if it is absent."""
    ...
