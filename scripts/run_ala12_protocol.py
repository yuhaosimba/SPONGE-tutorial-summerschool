#!/usr/bin/env python3
"""Run a staged Ala12 equilibration/production protocol."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
TOPOLOGY = ROOT / "data/generated/ala12"
STAGES_BY_PROFILE = {
    "smoke": ("00_minimize", "01_nvt_heat", "02_npt_equilibrate", "03_production"),
    "observational": ("00_minimize", "01_nvt_heat", "02_npt_equilibrate", "03_production"),
    "teaching": ("00_minimize", "01_nvt_heat", "02_npt_equilibrate", "03_production"),
    "extended": (
        "00_minimize", "01_nvt_100K", "02_nvt_200K", "03_nvt_300K",
        "04_npt_equilibrate", "05_production",
    ),
}


def resolve_sponge(value: str | None) -> Path:
    candidate = value or os.environ.get("SPONGE_BIN") or shutil.which("SPONGE")
    if not candidate:
        raise SystemExit("SPONGE not found; pass --sponge or set SPONGE_BIN")
    return Path(candidate).resolve()


def copy_topology(destination: Path) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    for source in TOPOLOGY.glob("ALA12*"):
        shutil.copy2(source, destination / source.name)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--profile", choices=tuple(STAGES_BY_PROFILE), default="smoke"
    )
    parser.add_argument("--sponge")
    parser.add_argument("--timeout", type=int, default=300)
    args = parser.parse_args()
    if not TOPOLOGY.exists():
        raise SystemExit("Run scripts/build_systems.py first")

    sponge = resolve_sponge(args.sponge)
    run_root = ROOT / "runs" / f"ala12-{args.profile}"
    if run_root.exists():
        shutil.rmtree(run_root)
    run_root.mkdir(parents=True)

    results = []
    previous = None
    stages = STAGES_BY_PROFILE[args.profile]
    for stage in stages:
        case_dir = run_root / stage
        copy_topology(case_dir)
        config = ROOT / "configs" / "ala12" / args.profile / f"{stage}.spg.toml"
        shutil.copy2(config, case_dir / "mdin.spg.toml")
        if previous is not None:
            shutil.copy2(previous / "restart_coordinate.txt", case_dir / "start_coordinate.txt")
            velocity = previous / "restart_velocity.txt"
            if velocity.exists():
                shutil.copy2(velocity, case_dir / "start_velocity.txt")
        started = time.monotonic()
        completed = subprocess.run(
            [str(sponge), "-mdin", "mdin.spg.toml"],
            cwd=case_dir,
            check=False,
            capture_output=True,
            text=True,
            timeout=args.timeout,
        )
        result = {
            "stage": stage,
            "returncode": completed.returncode,
            "passed": completed.returncode == 0 and (case_dir / "mdout.txt").exists(),
            "wall_seconds": round(time.monotonic() - started, 4),
            "stdout_tail": completed.stdout.splitlines()[-6:],
            "stderr_tail": completed.stderr.splitlines()[-6:],
        }
        results.append(result)
        if not result["passed"]:
            break
        previous = case_dir

    report = {
        "profile": args.profile,
        "sponge": str(sponge),
        "stages": results,
        "all_passed": len(results) == len(stages) and all(item["passed"] for item in results),
    }
    (run_root / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    return 0 if report["all_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
