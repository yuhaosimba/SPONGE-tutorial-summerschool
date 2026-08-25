#!/usr/bin/env python3
"""Plot the Ala12 and ALAD production runs with explicit diagnostics."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from analysis import (
    VACUUM_BOX,
    dihedral_series,
    load_sponge_universe,
    read_mdout,
    read_metad_bias_grid,
)


ROOT = Path(__file__).resolve().parents[1]
FIGURES = ROOT / "results/figures"


def first_column(frame, name: str) -> np.ndarray:
    index = [i for i, column in enumerate(frame.columns) if column == name][0]
    return frame.iloc[:, index].to_numpy(float)


def moving_average(values: np.ndarray, window: int) -> np.ndarray:
    return np.convolve(values, np.ones(window) / window, mode="same")


def five_blocks(values: np.ndarray) -> list[float]:
    return [float(np.nanmean(block)) for block in np.array_split(values, 5)]


def slope_per_ns(time_ps: np.ndarray, values: np.ndarray) -> float:
    finite = np.isfinite(time_ps) & np.isfinite(values)
    return float(np.polyfit(time_ps[finite] / 1000.0, values[finite], 1)[0])


def plot_ala12() -> dict:
    run = ROOT / "runs/ala12-production"
    heat = read_mdout(run / "01_nvt_heat/mdout.txt")
    npt = read_mdout(run / "02_npt/mdout.txt")
    npt_t = first_column(npt, "time")

    fig, axes = plt.subplots(2, 2, figsize=(12, 8), constrained_layout=True)
    heat_t = first_column(heat, "time")
    axes[0, 0].plot(heat_t, first_column(heat, "temperature"), color="#4c78a8", lw=1, label="target 300 K")
    axes[0, 0].axhline(300.0, color="k", ls="--", lw=0.7)
    axes[0, 0].set(title="NVT heating to 300 K", xlabel="time (ps)", ylabel="temperature (K)")
    axes[0, 0].legend(fontsize=8)

    axes[0, 1].plot(npt_t, first_column(npt, "potential"), lw=0.8)
    axes[0, 1].set(title="NPT potential energy", xlabel="time (ps)", ylabel="potential (kcal/mol)")

    npt_density = first_column(npt, "density")
    axes[1, 0].plot(npt_t, npt_density, lw=0.9)
    axes[1, 0].set(title="NPT density", xlabel="time (ps)", ylabel="density (g/cm3)")

    pressure = first_column(npt, "pressure")
    finite = np.isfinite(pressure)
    axes[1, 1].plot(npt_t[finite], pressure[finite], lw=0.5, alpha=0.25, label="instantaneous")
    axes[1, 1].plot(npt_t[finite], moving_average(pressure[finite], 25), lw=1.2, label="25-point mean")
    axes[1, 1].axhline(1.0, color="k", ls="--", lw=0.8)
    axes[1, 1].set(title="NPT pressure", xlabel="time (ps)", ylabel="pressure (bar)")
    axes[1, 1].legend(fontsize=8)

    fig.suptitle("Ala12 SPONGE production run: 50 ps NVT + 500 ps NPT")
    path = FIGURES / "ala12_production_thermodynamics.png"
    fig.savefig(path, dpi=220)
    plt.close(fig)
    npt_temp = first_column(npt, "temperature")
    npt_potential = first_column(npt, "potential")
    return {
        "figure": str(path.relative_to(ROOT)),
        "npt_time_ps": float(npt_t[-1] - npt_t[0]),
        "temperature_mean_K": float(np.nanmean(npt_temp)),
        "temperature_blocks_K": five_blocks(npt_temp[1:]),
        "density_mean_g_cm3": float(np.nanmean(npt_density)),
        "density_blocks_g_cm3": five_blocks(npt_density[1:]),
        "density_slope_g_cm3_per_ns": slope_per_ns(npt_t[1:], npt_density[1:]),
        "potential_blocks_kcal_mol": five_blocks(npt_potential[1:]),
        "potential_slope_kcal_mol_per_ns": slope_per_ns(npt_t[1:], npt_potential[1:]),
        "pressure_mean_bar": float(np.nanmean(pressure)),
    }


def cumulative_coverage(angles: np.ndarray, bins: int = 36) -> tuple[np.ndarray, np.ndarray]:
    fractions = np.linspace(0.1, 1.0, 10)
    coverage = []
    for fraction in fractions:
        stop = max(1, int(len(angles) * fraction))
        hist = np.histogram2d(
            angles[:stop, 0], angles[:stop, 1], bins=bins,
            range=[[-np.pi, np.pi], [-np.pi, np.pi]],
        )[0]
        coverage.append(float((hist > 0).mean()))
    return fractions, np.asarray(coverage)


def format_duration(time_ps: float) -> str:
    if time_ps >= 1000:
        return f"{time_ps / 1000:g} ns"
    return f"{time_ps:g} ps"


def plot_alad(profile: str = "production") -> dict:
    run = ROOT / f"runs/alad-{profile}"
    normal = np.loadtxt(run / "normal-md/phi-psi-from-trajectory.txt")
    meta_angles = np.loadtxt(run / "meta/phi-psi-from-trajectory.txt")
    phi_grid, psi_grid, bias = read_metad_bias_grid(run / "meta/Meta_Potential.txt")
    alad_report = json.loads((run / "report.json").read_text())
    production_ps = alad_report["settings"]["production_steps"] * 0.001
    production_label = format_duration(production_ps)
    umbrella = ROOT / f"runs/umbrella-{profile}"
    umbrella_report = json.loads((umbrella / "report.json").read_text())
    umbrella_ps = umbrella_report["step_limit"] * 0.001
    umbrella_label = format_duration(umbrella_ps)
    wham = np.loadtxt(umbrella / "wham.dat")
    umbrella_angles = []
    for index in range(umbrella_report["window_count"]):
        window = umbrella / f"window-{index:02d}"
        universe = load_sponge_universe(
            window / "ALAD_mass.txt", window / "mdcrd.dat", VACUUM_BOX
        )
        phi = dihedral_series(universe, (4, 6, 8, 14))
        psi = dihedral_series(universe, (6, 8, 14, 16))
        burn_in = int(0.2 * len(phi))
        umbrella_angles.append(np.column_stack([phi[burn_in:], psi[burn_in:]]))

    fig, axes = plt.subplots(2, 3, figsize=(15, 8), constrained_layout=True)
    axes[0, 0].scatter(np.degrees(normal[:, 0]), np.degrees(normal[:, 1]), s=3, alpha=0.25)
    axes[0, 0].set(title=f"Normal MD ({production_label})", xlabel="phi (deg)", ylabel="psi (deg)", xlim=(-180, 180), ylim=(-180, 180))
    axes[0, 1].scatter(
        np.degrees(meta_angles[:, 0]), np.degrees(meta_angles[:, 1]), s=3,
        alpha=0.28, color="#e07a1f",
    )
    axes[0, 1].set(title=f"Standard MetaD ({production_label})", xlabel="phi (deg)", ylabel="psi (deg)", xlim=(-180, 180), ylim=(-180, 180))

    umbrella_color = plt.cm.ScalarMappable(
        norm=plt.Normalize(-180.0, 180.0), cmap="twilight"
    )
    for index, angles in enumerate(umbrella_angles):
        center_degree = np.degrees(umbrella_report["windows"][index]["center"])
        axes[0, 2].scatter(
            np.degrees(angles[:, 0]), np.degrees(angles[:, 1]), s=2,
            alpha=0.18, color=umbrella_color.to_rgba(center_degree),
        )
    axes[0, 2].set(
        title=f"Umbrella sampling ({umbrella_report['window_count']} x {umbrella_label})", xlabel="phi (deg)", ylabel="psi (deg)",
        xlim=(-180, 180), ylim=(-180, 180),
    )
    fig.colorbar(
        umbrella_color, ax=axes[0, 2], label="umbrella center psi0 (deg)",
        ticks=(-180, -90, 0, 90, 180),
    )

    diagnostic_surface = -bias
    diagnostic_surface -= np.nanmin(diagnostic_surface)
    image = axes[1, 0].imshow(
        diagnostic_surface, origin="lower",
        extent=(np.degrees(phi_grid[0]), np.degrees(phi_grid[-1]),
                np.degrees(psi_grid[0]), np.degrees(psi_grid[-1])),
        aspect="auto", cmap="magma", vmin=0,
        vmax=float(np.nanmax(diagnostic_surface)),
    )
    axes[1, 0].set(title="MetaD -Vbias diagnostic (not converged)", xlabel="phi (deg)", ylabel="psi (deg)")
    fig.colorbar(image, ax=axes[1, 0], label="relative diagnostic (kcal/mol)")

    _, normal_cov = cumulative_coverage(normal)
    _, meta_cov = cumulative_coverage(meta_angles)

    bins = np.linspace(-np.pi, np.pi, 73)
    for index, angles in enumerate(umbrella_angles):
        values = angles[:, 1]
        center_degree = np.degrees(umbrella_report["windows"][index]["center"])
        axes[1, 1].hist(
            values, bins=bins, density=True, histtype="step", lw=0.8,
            alpha=0.85, color=umbrella_color.to_rgba(center_degree),
        )
    overlaps = np.asarray(umbrella_report["analysis"]["adjacent_histogram_overlap"])
    axes[1, 1].set(title=f"{umbrella_report['window_count']} windows ({umbrella_label} each)", xlabel="psi (rad)", ylabel="density")
    axes[1, 1].text(
        0.03, 0.96, f"adjacent overlap: min {overlaps.min():.3f}, mean {overlaps.mean():.3f}",
        transform=axes[1, 1].transAxes, va="top", fontsize=8,
        bbox={"facecolor": "white", "edgecolor": "#9ca3af", "alpha": 0.85},
    )
    axes[1, 2].plot(wham[:, 0], wham[:, 1], lw=1.5, color="#2f6f9f")
    axes[1, 2].set(title="Xponge WHAM PMF", xlabel="psi (rad)", ylabel="relative F (kcal/mol)")
    fig.suptitle(
        f"Vacuum alanine dipeptide — {profile} mode\n"
        f"{production_label} Normal MD and MetaD; "
        f"{umbrella_report['window_count']} × {umbrella_label} Umbrella"
    )
    path = FIGURES / f"alad_{profile}_sampling_comparison.png"
    fig.savefig(path, dpi=220)
    plt.close(fig)

    center_mad = []
    for index, window in enumerate(umbrella_report["windows"]):
        values = np.loadtxt(umbrella / f"window-{index:02d}/psi-from-trajectory.txt", ndmin=1)
        values = values[int(0.2 * len(values)):]
        delta = values - window["center"]
        delta -= np.floor(delta / (2 * np.pi) + 0.5) * (2 * np.pi)
        center_mad.append(float(np.mean(np.abs(delta))))
    hill_path = run / "meta/myhill.log"
    return {
        "figure": str(path.relative_to(ROOT)),
        "normal_frames": int(len(normal)),
        "meta_frames": int(len(meta_angles)),
        "normal_coverage_fraction": float(normal_cov[-1]),
        "meta_coverage_fraction": float(meta_cov[-1]),
        "meta_bias_max_kcal_mol": float(np.nanmax(bias)),
        "meta_hill_records": int(sum(1 for line in hill_path.read_text().splitlines() if line.strip())),
        "umbrella_windows": int(umbrella_report["window_count"]),
        "umbrella_overlap_min_mean_max": [float(overlaps.min()), float(overlaps.mean()), float(overlaps.max())],
        "umbrella_center_mad_mean_rad": float(np.mean(center_mad)),
        "wham_finite_fraction": float(np.isfinite(wham[:, 1]).mean()),
        "wham_range_kcal_mol": [float(np.nanmin(wham[:, 1])), float(np.nanmax(wham[:, 1]))],
        "scientifically_converged": False,
    }


def main() -> None:
    FIGURES.mkdir(parents=True, exist_ok=True)
    summary = {"ala12": plot_ala12(), "alad": plot_alad("production")}
    path = ROOT / "results/production-summary.json"
    path.write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
