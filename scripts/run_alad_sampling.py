#!/usr/bin/env python3
"""Run matched ALAD normal-MD and standard metadynamics trajectories."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import time
from pathlib import Path

import numpy as np

try:
    from .analysis import VACUUM_BOX, dihedral_series, load_sponge_universe
    from .run_utils import add_stream_output_argument, run_command
except ImportError:
    from analysis import VACUUM_BOX, dihedral_series, load_sponge_universe
    from run_utils import add_stream_output_argument, run_command


ROOT = Path(__file__).resolve().parents[1]
TOPOLOGY = ROOT / "data/generated/alad"
PROFILES = {
    "teaching": {"equil_steps": 100_000, "production_steps": 200_000, "interval": 100},
    "reference": {"equil_steps": 100_000, "production_steps": 2_000_000, "interval": 500},
}


def copy_topology(case_dir: Path) -> None:
    case_dir.mkdir(parents=True, exist_ok=True)
    for source in TOPOLOGY.glob("ALAD*"):
        shutil.copy2(source, case_dir / source.name)
    coordinate = case_dir / "ALAD_coordinate.txt"
    lines = coordinate.read_text().splitlines()
    lines[-1] = "60.000000 60.000000 60.000000 90.000000 90.000000 90.000000"
    coordinate.write_text("\n".join(lines) + "\n")


def run_case(
    sponge: Path,
    run_root: Path,
    name: str,
    mdin_text: str,
    cv_text: str,
    timeout: int,
    stream_output: bool,
    start_from: Path | None = None,
) -> dict:
    case_dir = run_root / name
    copy_topology(case_dir)
    (case_dir / "mdin.spg.toml").write_text(mdin_text)
    (case_dir / "cv.toml").write_text(cv_text)
    if start_from is not None:
        shutil.copy2(start_from / "restart_coordinate.txt", case_dir / "start_coordinate.txt")
        shutil.copy2(start_from / "restart_velocity.txt", case_dir / "start_velocity.txt")
    started = time.monotonic()
    if stream_output:
        print(f"\n=== Alanine dipeptide: {name} ===", flush=True)
    completed = run_command(
        [str(sponge), "-mdin", "mdin.spg.toml"],
        cwd=case_dir,
        timeout=timeout,
        stream_output=stream_output,
    )
    passed = completed.returncode == 0 and (case_dir / "mdcrd.dat").exists()
    result = {
        "case": name, "passed": passed, "returncode": completed.returncode,
        "wall_seconds": round(time.monotonic() - started, 3),
        "stdout_tail": completed.stdout_tail,
        "stderr_tail": completed.stderr_tail,
    }
    if passed:
        universe = load_sponge_universe(
            case_dir / "ALAD_mass.txt", case_dir / "mdcrd.dat", VACUUM_BOX
        )
        phi = dihedral_series(universe, (4, 6, 8, 14))
        psi = dihedral_series(universe, (6, 8, 14, 16))
        np.savetxt(
            case_dir / "phi-psi-from-trajectory.txt",
            np.column_stack([phi, psi]), header="phi_rad psi_rad",
        )
        result["frames"] = int(phi.size)
        result["phi_range"] = [float(phi.min()), float(phi.max())]
        result["psi_range"] = [float(psi.min()), float(psi.max())]
    return result


def mdin(name: str, steps: int, interval: int, start_from_restart: bool) -> str:
    restart_inputs = ""
    if start_from_restart:
        restart_inputs = 'coordinate_in_file = "start_coordinate.txt"\nvelocity_in_file = "start_velocity.txt"\n'
    return f'''md_name = "ALAD {name}"
mode = "nvt"
pbc = true
step_limit = {steps}
dt = 0.001
cutoff = 8.0
default_in_file_prefix = "ALAD"
{restart_inputs}target_temperature = 300.0
cv_in_file = "cv.toml"
print_zeroth_frame = true
dont_check_input = true

[constrain]
mode = "SHAKE"

[thermostat]
mode = "middle_langevin"
tau = 0.1
seed = 2026

[neighbor_list]
refresh_interval = 20

[write.interval]
information = {interval}
mdout = {interval}
trajectory = {interval}
restart = {min(100_000, steps)}
'''


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile", choices=tuple(PROFILES), default="teaching")
    parser.add_argument("--sponge")
    parser.add_argument("--timeout", type=int, default=3600)
    add_stream_output_argument(parser)
    args = parser.parse_args()
    sponge_raw = args.sponge or os.environ.get("SPONGE_BIN") or shutil.which("SPONGE")
    if not sponge_raw:
        raise SystemExit("SPONGE not found")
    sponge = Path(sponge_raw).resolve()
    settings = PROFILES[args.profile]
    run_root = ROOT / "runs" / f"alad-{args.profile}"
    if run_root.exists():
        shutil.rmtree(run_root)
    run_root.mkdir(parents=True)

    normal_cv = (ROOT / "configs/alad/cv-normal.toml").read_text()
    meta_cv = (ROOT / "configs/alad/cv-meta.toml").read_text()
    equil_result = run_case(
        sponge, run_root, "equilibration",
        mdin("shared equilibration", settings["equil_steps"], settings["interval"], False),
        normal_cv, args.timeout, args.stream_output,
    )
    results = [equil_result]
    if equil_result["passed"]:
        equil_dir = run_root / "equilibration"
        results.extend([
            run_case(
                sponge, run_root, "normal-md",
                mdin("normal MD", settings["production_steps"], settings["interval"], True),
                normal_cv, args.timeout, args.stream_output, equil_dir,
            ),
            run_case(
                sponge, run_root, "meta",
                mdin("standard metadynamics", settings["production_steps"], settings["interval"], True),
                meta_cv, args.timeout, args.stream_output, equil_dir,
            ),
        ])
    report = {
        "profile": args.profile,
        "sponge": str(sponge),
        "settings": settings,
        "results": results,
        "all_passed": len(results) == 3 and all(item["passed"] for item in results),
    }
    (run_root / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    return 0 if report["all_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
