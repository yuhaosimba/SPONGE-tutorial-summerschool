#!/usr/bin/env python3
"""Analyze Umbrella windows and reconstruct the one-dimensional PMF."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

try:
    from .analysis import VACUUM_BOX, dihedral_series, histogram_overlap, load_sponge_universe
except ImportError:
    from analysis import VACUUM_BOX, dihedral_series, histogram_overlap, load_sponge_universe


ROOT = Path(__file__).resolve().parents[1]
PROFILES = ("teaching", "production")
PHI_ATOMS = (4, 6, 8, 14)
PSI_ATOMS = (6, 8, 14, 16)


def extract_window_angles(run: Path, window_count: int) -> tuple[list[np.ndarray], list[np.ndarray]]:
    all_angles = []
    samples = []
    for index in range(window_count):
        window = run / f"window-{index:02d}"
        universe = load_sponge_universe(window / "ALAD_mass.txt", window / "mdcrd.dat", VACUUM_BOX)
        phi = dihedral_series(universe, PHI_ATOMS)
        psi = dihedral_series(universe, PSI_ATOMS)
        angles = np.column_stack([phi, psi])
        np.savetxt(window / "phi-psi-from-trajectory.txt", angles, header="phi_rad psi_rad")
        np.savetxt(window / "psi-from-trajectory.txt", psi, header="psi_rad")
        burn_in = int(0.2 * len(psi))
        all_angles.append(angles[burn_in:])
        samples.append(psi[burn_in:])
    return all_angles, samples


def load_umbrella_data(profile: str) -> dict:
    run = ROOT / f"runs/umbrella-{profile}"
    report = json.loads((run / "report.json").read_text(encoding="utf-8"))
    angles = []
    for index in range(report["window_count"]):
        values = np.loadtxt(run / f"window-{index:02d}/phi-psi-from-trajectory.txt")
        angles.append(values[int(0.2 * len(values)):])
    return {
        "run": run,
        "report": report,
        "angles": angles,
        "wham": np.loadtxt(run / "wham.dat"),
        "summary": json.loads((ROOT / f"results/umbrella-{profile}-summary.json").read_text(encoding="utf-8")),
    }


def analyze(profile: str) -> dict:
    run = ROOT / f"runs/umbrella-{profile}"
    report = json.loads((run / "report.json").read_text(encoding="utf-8"))
    if not report["execution_passed"]:
        raise SystemExit("Umbrella simulation did not complete")
    window_count = report["window_count"]
    centers = np.asarray([window["center"] for window in report["windows"]])
    weight = float(report["weight"])
    angles, samples = extract_window_angles(run, window_count)
    cvs = np.asarray(samples)
    edges = np.linspace(-np.pi, np.pi, 73)
    overlaps = np.asarray([
        histogram_overlap(cvs[index], cvs[(index + 1) % window_count], edges)
        for index in range(window_count)
    ])

    from Xponge.analysis.wham import WHAM

    wham = WHAM(edges, 300.0, weight, centers, period=2 * np.pi)
    wham.cvs = cvs
    wham.sampling_steps = cvs.shape[1]
    with np.errstate(divide="ignore", invalid="ignore", over="ignore"):
        x, free_energy, _ = wham.main()
    np.savetxt(run / "wham.dat", np.column_stack([x, free_energy]), header="psi_rad free_energy_kcal_mol")

    color = plt.cm.ScalarMappable(norm=plt.Normalize(-180.0, 180.0), cmap="twilight")
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.5), constrained_layout=True)
    bins = np.linspace(-np.pi, np.pi, 73)
    center_mad = []
    for index, window_angles in enumerate(angles):
        center_degree = np.degrees(centers[index])
        axes[0].scatter(np.degrees(window_angles[:, 0]), np.degrees(window_angles[:, 1]), s=2, alpha=0.18, color=color.to_rgba(center_degree))
        axes[1].hist(window_angles[:, 1], bins=bins, density=True, histtype="step", lw=0.8, color=color.to_rgba(center_degree))
        delta = window_angles[:, 1] - centers[index]
        delta -= np.floor(delta / (2 * np.pi) + 0.5) * (2 * np.pi)
        center_mad.append(float(np.mean(np.abs(delta))))
    axes[0].set(title="Umbrella phi/psi sampling", xlabel="phi (deg)", ylabel="psi (deg)", xlim=(-180, 180), ylim=(-180, 180))
    axes[1].set(title="Window psi distributions", xlabel="psi (rad)", ylabel="density")
    axes[2].plot(x, free_energy, lw=1.5, color="#2f6f9f")
    axes[2].set(title="Xponge WHAM PMF", xlabel="psi (rad)", ylabel="relative F (kcal/mol)")
    figure = ROOT / f"results/figures/umbrella_{profile}_analysis.png"
    figure.parent.mkdir(parents=True, exist_ok=True)
    fig.suptitle(f"Vacuum alanine dipeptide — {profile} Umbrella analysis")
    fig.savefig(figure, dpi=220)
    plt.close(fig)

    summary = {
        "profile": profile,
        "figure": str(figure.relative_to(ROOT)),
        "umbrella_windows": window_count,
        "umbrella_overlap_min_mean_max": [float(overlaps.min()), float(overlaps.mean()), float(overlaps.max())],
        "umbrella_center_mad_mean_rad": float(np.mean(center_mad)),
        "wham_finite_fraction": float(np.isfinite(free_energy).mean()),
        "wham_range_kcal_mol": [float(np.nanmin(free_energy)), float(np.nanmax(free_energy))],
        "scientifically_converged": False,
    }
    output = ROOT / f"results/umbrella-{profile}-summary.json"
    output.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return summary


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile", choices=PROFILES, default="teaching")
    args = parser.parse_args()
    analyze(args.profile)


if __name__ == "__main__":
    main()
