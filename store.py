"""Reads orders from disk."""
import csv
import sample


def load_rows(path):
    with open(path, newline="") as f:
        return [dict(r, tax=sample.TAX) for r in csv.DictReader(f)]
