#!/usr/bin/env python3
"""Run the Ala12 equilibration and production protocol."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import time
import tomllib
from pathlib import Path

try:
    from .run_utils import add_stream_output_argument, run_command
except ImportError:
    from run_utils import add_stream_output_argument, run_command


ROOT = Path(__file__).resolve().parents[1]
TOPOLOGY = ROOT / "data/generated/ala12"
STAGES_BY_PROFILE = {
    "teaching": ("00_minimize", "01_nvt_heat", "02_npt"),
    "reference": ("00_minimize", "01_nvt_heat", "02_npt"),
}
REFERENCE_OVERRIDES = ROOT / "configs/ala12/reference-overrides.toml"


def resolve_sponge(value: str | None) -> Path:
    candidate = value or os.environ.get("SPONGE_BIN") or shutil.which("SPONGE")
    if not candidate:
        raise SystemExit("SPONGE not found; pass --sponge or set SPONGE_BIN")
    return Path(candidate).resolve()


def copy_topology(destination: Path) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    for source in TOPOLOGY.glob("ALA12*"):
        shutil.copy2(source, destination / source.name)


def write_stage_config(profile: str, stage: str, destination: Path) -> None:
    source = ROOT / "configs" / "ala12" / "teaching" / f"{stage}.spg.toml"
    text = source.read_text(encoding="utf-8")
    if profile == "reference":
        overrides = tomllib.loads(REFERENCE_OVERRIDES.read_text(encoding="utf-8"))
        for key, value in overrides.get(stage, {}).items():
            pattern = rf"(?m)^{re.escape(key)}\s*=.*$"
            text, count = re.subn(pattern, f"{key} = {value}", text)
            if count != 1:
                raise ValueError(f"cannot apply {stage}.{key} reference override")
    destination.write_text(text, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--profile", choices=tuple(STAGES_BY_PROFILE), default="teaching"
    )
    parser.add_argument("--sponge")
    parser.add_argument("--timeout", type=int, default=300)
    add_stream_output_argument(parser)
    args = parser.parse_args()
    if not TOPOLOGY.exists():
        raise SystemExit("Run 'pixi run build-systems' first")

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
        write_stage_config(args.profile, stage, case_dir / "mdin.spg.toml")
        if previous is not None:
            shutil.copy2(previous / "restart_coordinate.txt", case_dir / "start_coordinate.txt")
            velocity = previous / "restart_velocity.txt"
            if velocity.exists():
                shutil.copy2(velocity, case_dir / "start_velocity.txt")
        started = time.monotonic()
        if args.stream_output:
            print(f"\n=== Ala12 stage: {stage} ===", flush=True)
        completed = run_command(
            [str(sponge), "-mdin", "mdin.spg.toml"],
            cwd=case_dir,
            timeout=args.timeout,
            stream_output=args.stream_output,
            tail_lines=6,
        )
        result = {
            "stage": stage,
            "returncode": completed.returncode,
            "passed": completed.returncode == 0 and (case_dir / "mdout.txt").exists(),
            "wall_seconds": round(time.monotonic() - started, 4),
            "stdout_tail": completed.stdout_tail,
            "stderr_tail": completed.stderr_tail,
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
