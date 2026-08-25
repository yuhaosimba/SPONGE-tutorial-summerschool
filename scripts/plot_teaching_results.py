#!/usr/bin/env python3
"""Plot the checked-in alanine-dipeptide teaching runs."""

from __future__ import annotations

import json
from pathlib import Path

from plot_production_results import plot_alad


ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    summary = {"alad": plot_alad("teaching")}
    output = ROOT / "results/teaching-summary.json"
    output.write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
