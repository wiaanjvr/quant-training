import re
import sqlite3
from pathlib import Path

import pytest

# The three markers a model file can contain. findall() returns the captured names; sub() replaces each marker.
REF = re.compile(r"\{\{\s*ref\(\s*'(\w+)'\s*\)\s*\}\}")                                # {{ ref('stg_holdings') }}
SOURCE = re.compile(r"\{\{\s*source\(\s*'(\w+)'\s*,\s*'(\w+)'\s*\)\s*\}\}")             # {{ source('firm', 'holdings') }}
CONFIG = re.compile(r"\{\{\s*config\(\s*materialized\s*=\s*'(\w+)'\s*\)\s*\}\}")        # {{ config(materialized='table') }}


def read_project(folder):
    """Every model in `folder`: name -> {"sql", "materialized", "refs", "sources"}."""
    ...


def run_order(project):
    """Model names, each after the models it refs; ties broken alphabetically. ValueError for a bad graph."""
    ...


def compile_model(project, name):
    """The model's SQL with refs and sources replaced by table names and the config marker removed."""
    ...


def run_project(project, conn):
    """Build every model in run order as a view or a table; return [(name, materialized), ...]."""
    ...


def test_run_order_respects_dependencies():
    ...


def test_run_order_refuses_a_cycle():
    ...


if __name__ == "__main__":
    project = read_project("models")
    print(project)
