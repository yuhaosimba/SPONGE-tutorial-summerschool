#!/usr/bin/env python3
"""Build EDIP silicon cells and run direct-target-temperature NVT simulations."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import time
from pathlib import Path

import numpy as np
import Xponge
import Xponge.forcefield.edip.si  # noqa: F401 - register Si and EDIP parameters


ROOT = Path(__file__).resolve().parents[3]
LATTICE_CONSTANT = 5.43
NCELL = 3


def build_systems(output: Path) -> dict:
    length = LATTICE_CONSTANT * NCELL
    box = Xponge.BlockRegion(0, 0, 0, length, length, length, boundary=True)
    region = Xponge.BlockRegion(
        0, 0, 0, length - 1e-6, length - 1e-6, length - 1e-6,
        boundary=True,
    )
    lattice = Xponge.Lattice(
        "diamond",
        basis_molecule=Xponge.ResidueType.get_type("Si"),
        scale=LATTICE_CONSTANT,
    )
    bulk = lattice.create(box, region)
    bulk.get_atoms()
    ideal_sites = bulk.get_atom_coordinates().copy()

    vacancy = bulk.deepcopy()
    vacancy.get_atoms()
    center = np.asarray(vacancy.box_length, dtype=float) / 2
    remove_index = int(np.argmin(np.linalg.norm(vacancy.get_atom_coordinates() - center, axis=1)))
    removed_atom = vacancy.atoms[remove_index]
    removed_position = np.array([removed_atom.x, removed_atom.y, removed_atom.z])
    vacancy.residues.remove(removed_atom.residue)
    vacancy.built = False
    vacancy.get_atoms()

    topology_root = output / "topology"
    for name, molecule in (("bulk", bulk), ("vacancy", vacancy)):
        case = topology_root / name
        case.mkdir(parents=True, exist_ok=True)
        Xponge.save_sponge_input(molecule, name, dirname=str(case), format="raw")
    np.savetxt(topology_root / "ideal_sites.txt", ideal_sites, header="x_A y_A z_A")
    metadata = {
        "xponge_version": Xponge.__version__,
        "force_field": "EDIP silicon parameters distributed with Xponge 1.7.1",
        "lattice_constant_A": LATTICE_CONSTANT,
        "cells_per_axis": NCELL,
        "box_length_A": length,
        "bulk_atoms": len(bulk.atoms),
        "vacancy_atoms": len(vacancy.atoms),
        "removed_bulk_atom_index": remove_index,
        "removed_position_A": removed_position.tolist(),
    }
    (topology_root / "metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")
    return metadata


def copy_topology(topology_root: Path, system: str, destination: Path) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    for source in (topology_root / system).glob(f"{system}*"):
        shutil.copy2(source, destination / source.name)


def minimization_mdin(system: str, steps: int) -> str:
    return f'''md_name = "EDIP Si {system} minimization"
mode = "minimization"
step_limit = {steps}
default_in_file_prefix = "{system}"
cutoff = 3.122
skin = 0.4
print_zeroth_frame = true

[minimization]
dynamic_dt = 1
max_move = 0.02
beta1 = 0.9
epsilon = 1e-4

[write.interval]
information = {steps}
mdout = 50
trajectory = {steps}
restart = {steps}
'''


def nvt_mdin(
    system: str,
    stage: str,
    temperature: int,
    steps: int,
    dt: float,
    interval: int,
    seed: int,
) -> str:
    return f'''md_name = "EDIP Si {system} {temperature} K {stage}"
mode = "nvt"
pbc = true
step_limit = {steps}
dt = {dt:.7f}
cutoff = 3.122
skin = 0.4
default_in_file_prefix = "{system}"
coordinate_in_file = "start_coordinate.txt"
velocity_in_file = "start_velocity.txt"
target_temperature = {float(temperature):.1f}
print_pressure = true
print_zeroth_frame = true

[thermostat]
mode = "middle_langevin"
tau = 0.1
seed = {seed}

[neighbor_list]
refresh_interval = 20

[write.interval]
information = {interval}
mdout = {interval}
trajectory = {interval}
restart = {steps}
'''


def execute(sponge: Path, case: Path, mdin: str, timeout: int) -> dict:
    (case / "mdin.spg.toml").write_text(mdin)
    started = time.monotonic()
    completed = subprocess.run(
        [str(sponge), "-mdin", "mdin.spg.toml"],
        cwd=case,
        capture_output=True,
        text=True,
        check=False,
        timeout=timeout,
    )
    (case / "sponge.stdout.txt").write_text(completed.stdout)
    (case / "sponge.stderr.txt").write_text(completed.stderr)
    restart = case / "restart_coordinate.txt"
    nonfinite_restart = False
    if restart.exists():
        tokens = restart.read_text().lower().split()
        nonfinite_restart = any(token in {"nan", "+nan", "-nan", "inf", "+inf", "-inf"} for token in tokens)
    passed = completed.returncode == 0 and restart.exists() and not nonfinite_restart
    return {
        "case": str(case.relative_to(case.parents[3])),
        "passed": passed,
        "returncode": completed.returncode,
        "nonfinite_restart": nonfinite_restart,
        "wall_seconds": round(time.monotonic() - started, 3),
        "stdout_tail": completed.stdout.splitlines()[-8:],
        "stderr_tail": completed.stderr.splitlines()[-8:],
    }


def prepare_restart(source: Path, destination: Path, use_velocity: bool) -> None:
    shutil.copy2(source / "restart_coordinate.txt", destination / "start_coordinate.txt")
    if (source / "restart_velocity.txt").exists():
        shutil.copy2(source / "restart_velocity.txt", destination / "start_velocity.txt")
    else:
        atom_count = int(next(destination.glob("*_mass.txt")).read_text().splitlines()[0])
        with (destination / "start_velocity.txt").open("w") as handle:
            handle.write(f"{atom_count} 0.0000000000 999\n")
            np.savetxt(handle, np.zeros((atom_count, 3)), fmt="%.8f")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--temperatures", type=int, nargs="+", default=[300, 900, 1200])
    parser.add_argument("--systems", choices=("bulk", "vacancy"), nargs="+", default=["bulk", "vacancy"])
    parser.add_argument("--equil-ps", type=float, default=50.0)
    parser.add_argument("--production-ps", type=float, default=100.0)
    parser.add_argument("--dt-ps", type=float, default=0.0005)
    parser.add_argument("--frame-ps", type=float, default=0.1)
    parser.add_argument("--minimize-steps", type=int, default=1000)
    parser.add_argument("--sponge")
    parser.add_argument("--timeout", type=int, default=1800)
    parser.add_argument("--output", type=Path, default=ROOT / "runs/si-nvt")
    parser.add_argument("--keep", action="store_true")
    args = parser.parse_args()

    sponge_raw = args.sponge or os.environ.get("SPONGE_BIN") or shutil.which("SPONGE")
    if not sponge_raw:
        raise SystemExit("SPONGE not found; install it or set SPONGE_BIN")
    sponge = Path(sponge_raw).resolve()
    output = args.output.resolve()
    if output.exists() and not args.keep:
        shutil.rmtree(output)
    output.mkdir(parents=True, exist_ok=True)

    metadata = build_systems(output)
    topology_root = output / "topology"
    equil_steps = round(args.equil_ps / args.dt_ps)
    production_steps = round(args.production_ps / args.dt_ps)
    interval = max(1, round(args.frame_ps / args.dt_ps))
    records = []

    minimized = {}
    for system in args.systems:
        case = output / "minimized" / system
        copy_topology(topology_root, system, case)
        result = execute(sponge, case, minimization_mdin(system, args.minimize_steps), args.timeout)
        records.append(result)
        if not result["passed"]:
            break
        minimized[system] = case

    if len(minimized) == len(args.systems):
        for temperature in args.temperatures:
            for system_index, system in enumerate(args.systems):
                equil = output / f"{temperature}K" / system / "equilibration"
                copy_topology(topology_root, system, equil)
                prepare_restart(minimized[system], equil, use_velocity=False)
                seed = 20260824 + 10 * temperature + system_index
                result = execute(
                    sponge,
                    equil,
                    nvt_mdin(system, "equilibration", temperature, equil_steps, args.dt_ps, interval, seed),
                    args.timeout,
                )
                records.append(result)
                if not result["passed"]:
                    continue

                production = output / f"{temperature}K" / system / "production"
                copy_topology(topology_root, system, production)
                prepare_restart(equil, production, use_velocity=True)
                result = execute(
                    sponge,
                    production,
                    nvt_mdin(system, "production", temperature, production_steps, args.dt_ps, interval, seed + 100_000),
                    args.timeout,
                )
                records.append(result)

    report = {
        "sponge": str(sponge),
        "system": metadata,
        "protocol": {
            "temperatures_K": args.temperatures,
            "systems": args.systems,
            "equilibration_ps": args.equil_ps,
            "production_ps": args.production_ps,
            "dt_ps": args.dt_ps,
            "frame_interval_ps": args.frame_ps,
            "temperature_schedule": "none; each trajectory starts directly at its target temperature",
            "ensemble": "NVT",
        },
        "runs": records,
        "all_passed": len(records) == len(args.systems) * (1 + 2 * len(args.temperatures)) and all(record["passed"] for record in records),
    }
    (output / "run-report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    return 0 if report["all_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
