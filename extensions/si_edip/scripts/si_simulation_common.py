"""Shared Xponge construction and SPONGE execution for the EDIP Si tasks."""

from __future__ import annotations

import json
import os
import shutil
import sys
import time
from pathlib import Path

import numpy as np
import Xponge
import Xponge.forcefield.edip.si  # noqa: F401 - register Si and EDIP parameters


ROOT = Path(__file__).resolve().parents[3]
INPUTS = ROOT / "extensions/si_edip/inputs"
LATTICE_CONSTANT = 5.43
NCELL = 3
sys.path.insert(0, str(ROOT / "scripts"))

from run_utils import run_command


def find_sponge(explicit: str | None = None) -> Path:
    sponge = explicit or os.environ.get("SPONGE_BIN") or shutil.which("SPONGE")
    if not sponge:
        raise SystemExit("SPONGE not found; install it or set SPONGE_BIN")
    return Path(sponge).resolve()


def prepare_output(output: Path, keep: bool) -> Path:
    output = output.resolve()
    if output.exists() and not keep:
        shutil.rmtree(output)
    output.mkdir(parents=True, exist_ok=True)
    return output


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
    remove_index = int(
        np.argmin(np.linalg.norm(vacancy.get_atom_coordinates() - center, axis=1))
    )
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
    (topology_root / "metadata.json").write_text(
        json.dumps(metadata, indent=2) + "\n", encoding="utf-8"
    )
    return metadata


def copy_topology(topology_root: Path, system: str, destination: Path) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    for source in (topology_root / system).glob(f"{system}*"):
        shutil.copy2(source, destination / source.name)


def minimization_mdin(system: str, steps: int) -> str:
    template = (INPUTS / "minimization.mdin").read_text(encoding="utf-8")
    return template.format(system=system, steps=steps)


def nvt_mdin(
    system: str,
    stage: str,
    temperature: int,
    steps: int,
    dt: float,
    interval: int,
    seed: int,
) -> str:
    template = (INPUTS / "nvt.mdin").read_text(encoding="utf-8")
    return template.format(
        system=system,
        stage=stage,
        temperature=float(temperature),
        steps=steps,
        dt=dt,
        interval=interval,
        seed=seed,
    )


def execute(
    sponge: Path,
    case: Path,
    mdin: str,
    output_root: Path,
    stream_output: bool,
) -> dict:
    (case / "mdin.spg.toml").write_text(mdin, encoding="utf-8")
    started = time.monotonic()
    completed = run_command(
        [str(sponge), "-mdin", "mdin.spg.toml"],
        cwd=case,
        stream_output=stream_output,
    )
    (case / "sponge.stdout.txt").write_text(
        "\n".join(completed.stdout_tail) + "\n", encoding="utf-8"
    )
    (case / "sponge.stderr.txt").write_text(
        "\n".join(completed.stderr_tail) + "\n", encoding="utf-8"
    )
    restart = case / "restart_coordinate.txt"
    nonfinite_restart = False
    if restart.exists():
        tokens = restart.read_text(encoding="utf-8").lower().split()
        nonfinite_restart = any(
            token in {"nan", "+nan", "-nan", "inf", "+inf", "-inf"}
            for token in tokens
        )
    passed = completed.returncode == 0 and restart.exists() and not nonfinite_restart
    return {
        "case": str(case.relative_to(output_root)),
        "passed": passed,
        "returncode": completed.returncode,
        "nonfinite_restart": nonfinite_restart,
        "wall_seconds": round(time.monotonic() - started, 3),
        "stdout_tail": completed.stdout_tail,
        "stderr_tail": completed.stderr_tail,
    }


def prepare_restart(source: Path, destination: Path) -> None:
    shutil.copy2(source / "restart_coordinate.txt", destination / "start_coordinate.txt")
    if (source / "restart_velocity.txt").exists():
        shutil.copy2(source / "restart_velocity.txt", destination / "start_velocity.txt")
        return
    atom_count = int(next(destination.glob("*_mass.txt")).read_text().splitlines()[0])
    with (destination / "start_velocity.txt").open("w", encoding="utf-8") as handle:
        handle.write(f"{atom_count} 0.0000000000 999\n")
        np.savetxt(handle, np.zeros((atom_count, 3)), fmt="%.8f")


def run_minimizations(
    sponge: Path,
    output: Path,
    systems: list[str],
    steps: int,
    stream_output: bool,
) -> tuple[dict[str, Path], list[dict]]:
    minimized: dict[str, Path] = {}
    records = []
    for system in systems:
        case = output / "minimized" / system
        copy_topology(output / "topology", system, case)
        result = execute(
            sponge, case, minimization_mdin(system, steps), output, stream_output
        )
        records.append(result)
        if not result["passed"]:
            break
        minimized[system] = case
    return minimized, records


def run_nvt(
    sponge: Path,
    output: Path,
    minimized: dict[str, Path],
    temperatures: list[int],
    equilibration_ps: float,
    production_ps: float,
    dt_ps: float,
    frame_ps: float,
    stream_output: bool,
) -> list[dict]:
    equil_steps = round(equilibration_ps / dt_ps)
    production_steps = round(production_ps / dt_ps)
    interval = max(1, round(frame_ps / dt_ps))
    records = []
    systems = list(minimized)
    for temperature in temperatures:
        for system_index, system in enumerate(systems):
            equil = output / f"{temperature}K" / system / "equilibration"
            copy_topology(output / "topology", system, equil)
            prepare_restart(minimized[system], equil)
            seed = 20260824 + 10 * temperature + system_index
            result = execute(
                sponge,
                equil,
                nvt_mdin(
                    system, "equilibration", temperature, equil_steps,
                    dt_ps, interval, seed,
                ),
                output,
                stream_output,
            )
            records.append(result)
            if not result["passed"]:
                continue

            production = output / f"{temperature}K" / system / "production"
            copy_topology(output / "topology", system, production)
            prepare_restart(equil, production)
            records.append(
                execute(
                    sponge,
                    production,
                    nvt_mdin(
                        system, "production", temperature, production_steps,
                        dt_ps, interval, seed + 100_000,
                    ),
                    output,
                    stream_output,
                )
            )
    return records


def write_report(
    output: Path,
    sponge: Path,
    metadata: dict,
    protocol: dict,
    records: list[dict],
    expected_runs: int,
) -> bool:
    all_passed = len(records) == expected_runs and all(item["passed"] for item in records)
    report = {
        "sponge": str(sponge),
        "system": metadata,
        "protocol": protocol,
        "runs": records,
        "all_passed": all_passed,
    }
    (output / "run-report.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(report, indent=2))
    return all_passed
