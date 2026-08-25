#!/usr/bin/env python3
"""Generate periodic psi windows, run SPONGE, and call Xponge WHAM."""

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
    from .analysis import (
        VACUUM_BOX,
        dihedral_series,
        histogram_overlap,
        load_sponge_universe,
    )
    from .run_utils import add_stream_output_argument, run_command
except ImportError:
    from analysis import (
        VACUUM_BOX,
        dihedral_series,
        histogram_overlap,
        load_sponge_universe,
    )
    from run_utils import add_stream_output_argument, run_command


ROOT = Path(__file__).resolve().parents[1]
TOPOLOGY = ROOT / "data/generated/alad"
INPUTS = ROOT / "inputs/alad"
PSI_ATOMS = (6, 8, 14, 16)
PROFILES = ("teaching", "production")


def add_periodic_torsion_bias(case_dir: Path, reference: float, weight: float) -> None:
    """Add U=2w[1-cos(psi-reference)], harmonic w*dpsi^2 near the center."""
    path = case_dir / "ALAD_dihedral.txt"
    lines = path.read_text().splitlines()
    phase = (reference - np.pi) % (2 * np.pi)
    lines[0] = str(int(lines[0]) + 1)
    lines.append(f"6 8 14 16 1 {2 * weight:.8f} {phase:.12f}")
    path.write_text("\n".join(lines) + "\n")


def write_window_mdin(source: Path, destination: Path, window_index: int) -> None:
    text = source.read_text(encoding="utf-8")
    marker = "seed = 2026"
    if text.count(marker) != 1:
        raise ValueError(f"expected one '{marker}' in {source}")
    destination.write_text(
        text.replace(marker, f"seed = {2026 + window_index}"),
        encoding="utf-8",
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--profile", choices=tuple(PROFILES), default="teaching"
    )
    parser.add_argument("--sponge")
    parser.add_argument("--omp-threads", type=int, default=1)
    add_stream_output_argument(parser)
    args = parser.parse_args()
    sponge = Path(args.sponge or os.environ.get("SPONGE_BIN") or shutil.which("SPONGE") or "")
    if not sponge.is_file():
        raise SystemExit("SPONGE not found")
    if not TOPOLOGY.exists():
        raise SystemExit("Run 'pixi run build-systems' first")

    mdin_source = INPUTS / args.profile / "03_umbrella.spg.toml"
    mdin_config = tomllib.loads(mdin_source.read_text(encoding="utf-8"))
    cv_source = INPUTS / "cv-normal.toml"
    window_count = 24
    step_limit = mdin_config["step_limit"]
    weight = 10.0
    centers = np.linspace(-np.pi, np.pi, window_count, endpoint=False)
    run_root = ROOT / "runs" / f"umbrella-{args.profile}"
    if run_root.exists():
        shutil.rmtree(run_root)
    run_root.mkdir(parents=True)
    samples = []
    results = []

    for index, center in enumerate(centers):
        case_dir = run_root / f"window-{index:02d}"
        case_dir.mkdir()
        for source in TOPOLOGY.glob("ALAD*"):
            shutil.copy2(source, case_dir / source.name)
        add_periodic_torsion_bias(case_dir, float(center), weight)
        shutil.copy2(cv_source, case_dir / "cv.toml")
        write_window_mdin(mdin_source, case_dir / "mdin.spg.toml", index)
        started = time.monotonic()
        run_environment = os.environ.copy()
        run_environment["OMP_NUM_THREADS"] = str(args.omp_threads)
        if args.stream_output:
            print(
                f"\n=== Umbrella window {index + 1}/{window_count}: "
                f"psi0={center:.6f} rad ===",
                flush=True,
            )
        completed = run_command(
            [str(sponge.resolve()), "-mdin", "mdin.spg.toml"],
            cwd=case_dir,
            stream_output=args.stream_output,
            env=run_environment,
        )
        passed = completed.returncode == 0 and (case_dir / "mdcrd.dat").exists()
        if passed:
            universe = load_sponge_universe(
                case_dir / "ALAD_mass.txt", case_dir / "mdcrd.dat", VACUUM_BOX
            )
            psi = dihedral_series(universe, PSI_ATOMS)
            burn_in = int(0.2 * psi.size)
            samples.append(psi[burn_in:])
            np.savetxt(case_dir / "psi-from-trajectory.txt", psi)
        results.append({
            "window": index, "center": float(center), "seed": 2026 + index,
            "passed": passed,
            "wall_seconds": round(time.monotonic() - started, 4),
            "frames": int(samples[-1].size) if passed else 0,
        })

    execution_passed = len(samples) == window_count and all(item["passed"] for item in results)
    analysis = {}
    if execution_passed:
        from Xponge.analysis.wham import WHAM

        cvs = np.asarray(samples)
        edges = np.linspace(-np.pi, np.pi, 73)
        overlaps = [
            histogram_overlap(cvs[i], cvs[(i + 1) % window_count], edges)
            for i in range(window_count)
        ]
        wham = WHAM(edges, 300.0, weight, centers, period=2 * np.pi)
        wham.cvs = cvs
        wham.sampling_steps = cvs.shape[1]
        with np.errstate(divide="ignore", invalid="ignore", over="ignore"):
            x, free_energy, f_record = wham.main()
        np.savetxt(
            run_root / "wham.dat", np.column_stack([x, free_energy]),
            header="psi_rad free_energy_kcal_mol",
        )
        analysis = {
            "trajectory_cv_source": "mdcrd.dat; PSI independently recomputed",
            "adjacent_histogram_overlap": overlaps,
            "wham_finite_fraction": float(np.isfinite(free_energy).mean()),
            "scientifically_converged": False,
            "note": "Check window overlap, time blocks, and independent repeats before interpreting the PMF.",
        }

    report = {
        "profile": args.profile,
        "window_count": window_count,
        "step_limit": step_limit,
        "weight": weight,
        "restraint_mode": "periodic cosine torsion; harmonic coefficient equals weight near center",
        "omp_threads": args.omp_threads,
        "execution_passed": execution_passed,
        "windows": results,
        "analysis": analysis,
    }
    (run_root / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    return 0 if execution_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
