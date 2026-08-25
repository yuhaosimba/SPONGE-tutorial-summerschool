#!/usr/bin/env python3
"""Run fixed-volume NVT trajectories for the EDIP Si structure task."""

from __future__ import annotations

import argparse
from pathlib import Path

from si_simulation_common import (
    ROOT,
    build_systems,
    find_sponge,
    prepare_output,
    run_minimizations,
    run_nvt,
    write_report,
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--temperatures", type=int, nargs="+", default=[300, 900, 1200])
    parser.add_argument("--equil-ps", type=float, default=50.0)
    parser.add_argument("--production-ps", type=float, default=100.0)
    parser.add_argument("--dt-ps", type=float, default=0.0005)
    parser.add_argument("--frame-ps", type=float, default=0.1)
    parser.add_argument("--minimize-steps", type=int, default=1000)
    parser.add_argument("--sponge")
    parser.add_argument("--output", type=Path, default=ROOT / "runs/si-nvt-structure")
    parser.add_argument("--keep", action="store_true")
    parser.add_argument(
        "--stream-output", action=argparse.BooleanOptionalAction, default=True
    )
    args = parser.parse_args()

    sponge = find_sponge(args.sponge)
    output = prepare_output(args.output, args.keep)
    metadata = build_systems(output)
    systems = ["bulk", "vacancy"]
    minimized, records = run_minimizations(
        sponge, output, systems, args.minimize_steps, args.stream_output
    )
    if len(minimized) == len(systems):
        records.extend(
            run_nvt(
                sponge, output, minimized, args.temperatures,
                args.equil_ps, args.production_ps, args.dt_ps, args.frame_ps,
                args.stream_output,
            )
        )
    protocol = {
        "task": "NVT local structure",
        "temperatures_K": args.temperatures,
        "systems": systems,
        "equilibration_ps": args.equil_ps,
        "production_ps": args.production_ps,
        "dt_ps": args.dt_ps,
        "frame_interval_ps": args.frame_ps,
        "temperature_schedule": "none; independent trajectories start at target temperature",
        "ensemble": "NVT",
    }
    expected = len(systems) * (1 + 2 * len(args.temperatures))
    passed = write_report(output, sponge, metadata, protocol, records, expected)
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
