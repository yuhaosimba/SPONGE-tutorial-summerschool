#!/usr/bin/env python3
"""Run matched ALAD normal-MD and standard metadynamics trajectories."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import time
import tomllib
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
INPUTS = ROOT / "inputs/alad"
PROFILES = ("teaching", "production")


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
    mdin_path: Path,
    cv_text: str,
    stream_output: bool,
    start_from: Path | None = None,
) -> dict:
    case_dir = run_root / name
    copy_topology(case_dir)
    shutil.copy2(mdin_path, case_dir / "mdin.spg.toml")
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


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile", choices=tuple(PROFILES), default="teaching")
    parser.add_argument("--sponge")
    add_stream_output_argument(parser)
    args = parser.parse_args()
    sponge_raw = args.sponge or os.environ.get("SPONGE_BIN") or shutil.which("SPONGE")
    if not sponge_raw:
        raise SystemExit("SPONGE not found")
    sponge = Path(sponge_raw).resolve()
    profile_inputs = INPUTS / args.profile
    equil_mdin = profile_inputs / "00_equilibration.spg.toml"
    normal_mdin = profile_inputs / "01_normal.spg.toml"
    meta_mdin = profile_inputs / "02_metad.spg.toml"
    equil_config = tomllib.loads(equil_mdin.read_text(encoding="utf-8"))
    normal_config = tomllib.loads(normal_mdin.read_text(encoding="utf-8"))
    settings = {
        "equil_steps": equil_config["step_limit"],
        "production_steps": normal_config["step_limit"],
        "interval": normal_config["write"]["interval"]["trajectory"],
    }
    run_root = ROOT / "runs" / f"alad-{args.profile}"
    if run_root.exists():
        shutil.rmtree(run_root)
    run_root.mkdir(parents=True)

    normal_cv = (INPUTS / "cv-normal.toml").read_text()
    meta_cv = (INPUTS / "cv-meta.toml").read_text()
    equil_result = run_case(
        sponge, run_root, "equilibration",
        equil_mdin,
        normal_cv, args.stream_output,
    )
    results = [equil_result]
    if equil_result["passed"]:
        equil_dir = run_root / "equilibration"
        results.extend([
            run_case(
                sponge, run_root, "normal-md",
                normal_mdin,
                normal_cv, args.stream_output, equil_dir,
            ),
            run_case(
                sponge, run_root, "meta",
                meta_mdin,
                meta_cv, args.stream_output, equil_dir,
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
