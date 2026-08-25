#!/usr/bin/env python3
"""Analyze Normal MD and MetaD for one alanine-dipeptide profile."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

try:
    from .analysis import VACUUM_BOX, dihedral_series, load_sponge_universe, read_metad_bias_grid
except ImportError:
    from analysis import VACUUM_BOX, dihedral_series, load_sponge_universe, read_metad_bias_grid


ROOT = Path(__file__).resolve().parents[1]
PROFILES = ("teaching", "production")
PHI_ATOMS = (4, 6, 8, 14)
PSI_ATOMS = (6, 8, 14, 16)


def format_duration(time_ps: float) -> str:
    return f"{time_ps / 1000:g} ns" if time_ps >= 1000 else f"{time_ps:g} ps"


def cumulative_coverage(angles: np.ndarray, bins: int = 36) -> np.ndarray:
    coverage = []
    for fraction in np.linspace(0.1, 1.0, 10):
        stop = max(1, int(len(angles) * fraction))
        hist = np.histogram2d(
            angles[:stop, 0], angles[:stop, 1], bins=bins,
            range=[[-np.pi, np.pi], [-np.pi, np.pi]],
        )[0]
        coverage.append(float((hist > 0).mean()))
    return np.asarray(coverage)


def extract_phi_psi(case: Path) -> np.ndarray:
    universe = load_sponge_universe(case / "ALAD_mass.txt", case / "mdcrd.dat", VACUUM_BOX)
    phi = dihedral_series(universe, PHI_ATOMS)
    psi = dihedral_series(universe, PSI_ATOMS)
    angles = np.column_stack([phi, psi])
    np.savetxt(case / "phi-psi-from-trajectory.txt", angles, header="phi_rad psi_rad")
    return angles


def load_alad_data(profile: str, recompute: bool = False) -> dict:
    run = ROOT / f"runs/alad-{profile}"
    report = json.loads((run / "report.json").read_text(encoding="utf-8"))
    normal_case = run / "normal-md"
    meta_case = run / "meta"
    if recompute:
        normal = extract_phi_psi(normal_case)
        meta = extract_phi_psi(meta_case)
    else:
        normal = np.loadtxt(normal_case / "phi-psi-from-trajectory.txt")
        meta = np.loadtxt(meta_case / "phi-psi-from-trajectory.txt")
    return {
        "run": run,
        "report": report,
        "normal": normal,
        "meta": meta,
        "bias_grid": read_metad_bias_grid(run / "meta/Meta_Potential.txt"),
        "duration_ps": report["settings"]["production_steps"] * 0.001,
    }


def plot_sampling(data: dict, profile: str) -> Path:
    duration = format_duration(data["duration_ps"])
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.5), constrained_layout=True)
    axes[0].scatter(np.degrees(data["normal"][:, 0]), np.degrees(data["normal"][:, 1]), s=3, alpha=0.25)
    axes[0].set(title=f"Normal MD ({duration})", xlabel="phi (deg)", ylabel="psi (deg)", xlim=(-180, 180), ylim=(-180, 180))
    axes[1].scatter(np.degrees(data["meta"][:, 0]), np.degrees(data["meta"][:, 1]), s=3, alpha=0.28, color="#e07a1f")
    axes[1].set(title=f"Standard MetaD ({duration})", xlabel="phi (deg)", ylabel="psi (deg)", xlim=(-180, 180), ylim=(-180, 180))
    fig.suptitle(f"Vacuum alanine dipeptide — {profile} sampling")
    output = ROOT / f"results/figures/alad_{profile}_sampling.png"
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, dpi=220)
    plt.close(fig)
    return output


def plot_metad_surface(data: dict, profile: str) -> Path:
    phi, psi, bias = data["bias_grid"]
    phi = np.degrees(phi)
    psi = np.degrees(psi)
    trajectory = np.degrees(data["meta"])
    diagnostic = -bias
    diagnostic -= np.nanmin(diagnostic)
    fig, axes = plt.subplots(1, 2, figsize=(13.2, 5.6), constrained_layout=True)
    levels = np.linspace(0.0, float(np.nanmax(bias)), 16)
    panels = (
        (bias, "SPONGE final accumulated bias", r"$V_{bias}$ (kcal mol$^{-1}$)", "viridis"),
        (diagnostic, r"Diagnostic $-V_{bias}$ surface (not converged)", r"relative $-V_{bias}$ (kcal mol$^{-1}$)", "magma"),
    )
    for axis, (surface, title, label, cmap) in zip(axes, panels):
        filled = axis.contourf(phi, psi, surface, levels=levels, cmap=cmap, extend="max")
        axis.contour(phi, psi, surface, levels=levels[::2], colors="#263238", linewidths=0.45, alpha=0.55)
        axis.scatter(trajectory[::4, 0], trajectory[::4, 1], s=4, c="white", edgecolors="#111827", linewidths=0.15, alpha=0.30)
        axis.set(title=title, xlabel=r"$\phi$ (degree)", ylabel=r"$\psi$ (degree)", xlim=(-180, 180), ylim=(-180, 180))
        axis.set_aspect("equal")
        fig.colorbar(filled, ax=axis, shrink=0.88, label=label)
    fig.suptitle(f"Vacuum alanine dipeptide — {profile} standard MetaD")
    output = ROOT / f"results/figures/alad_{profile}_metad_surface.png"
    fig.savefig(output, dpi=240, bbox_inches="tight")
    plt.close(fig)
    return output


def analyze(profile: str) -> dict:
    data = load_alad_data(profile, recompute=True)
    sampling = plot_sampling(data, profile)
    metad = plot_metad_surface(data, profile)
    normal_coverage = cumulative_coverage(data["normal"])
    meta_coverage = cumulative_coverage(data["meta"])
    bias = data["bias_grid"][2]
    hills = data["run"] / "meta/myhill.log"
    summary = {
        "profile": profile,
        "sampling_figure": str(sampling.relative_to(ROOT)),
        "metad_figure": str(metad.relative_to(ROOT)),
        "normal_frames": int(len(data["normal"])),
        "meta_frames": int(len(data["meta"])),
        "normal_coverage_fraction": float(normal_coverage[-1]),
        "meta_coverage_fraction": float(meta_coverage[-1]),
        "meta_bias_max_kcal_mol": float(np.nanmax(bias)),
        "meta_hill_records": int(sum(1 for line in hills.read_text().splitlines() if line.strip())),
        "scientifically_converged": False,
    }
    output = ROOT / f"results/alad-{profile}-summary.json"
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
