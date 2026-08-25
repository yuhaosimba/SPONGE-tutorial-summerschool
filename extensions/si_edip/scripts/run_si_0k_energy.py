#!/usr/bin/env python3
"""Minimize bulk and single-vacancy EDIP Si cells for the 0 K task."""

from __future__ import annotations

import argparse
from pathlib import Path

from si_simulation_common import (
    ROOT,
    build_systems,
    find_sponge,
    prepare_output,
    run_minimizations,
    write_report,
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--minimize-steps", type=int, default=1000)
    parser.add_argument("--sponge")
    parser.add_argument("--output", type=Path, default=ROOT / "runs/si-0k-energy")
    parser.add_argument("--keep", action="store_true")
    parser.add_argument(
        "--stream-output", action=argparse.BooleanOptionalAction, default=True
    )
    args = parser.parse_args()

    sponge = find_sponge(args.sponge)
    output = prepare_output(args.output, args.keep)
    metadata = build_systems(output)
    systems = ["bulk", "vacancy"]
    _, records = run_minimizations(
        sponge, output, systems, args.minimize_steps, args.stream_output
    )
    passed = write_report(
        output,
        sponge,
        metadata,
        {"task": "0 K potential energy", "minimization_steps": args.minimize_steps},
        records,
        expected_runs=len(systems),
    )
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
