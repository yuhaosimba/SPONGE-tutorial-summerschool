#!/usr/bin/env python3
"""Plot the extended Ala12 and ALAD runs with explicit diagnostics."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from analysis import read_mdout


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
    run = ROOT / "runs/ala12-extended"
    heat_stages = [
        ("01_nvt_100K", 100.0), ("02_nvt_200K", 200.0), ("03_nvt_300K", 300.0)
    ]
    npt = read_mdout(run / "04_npt_equilibrate/mdout.txt")
    production = read_mdout(run / "05_production/mdout.txt")
    npt_t = first_column(npt, "time")
    prod_t = first_column(production, "time")

    fig, axes = plt.subplots(2, 2, figsize=(12, 8), constrained_layout=True)
    colors = ("#4c78a8", "#f58518", "#54a24b")
    for (stage, target), color in zip(heat_stages, colors):
        data = read_mdout(run / stage / "mdout.txt")
        time = first_column(data, "time")
        axes[0, 0].plot(time, first_column(data, "temperature"), color=color, lw=1, label=f"target {target:.0f} K")
        axes[0, 0].axhline(target, color=color, ls="--", lw=0.7)
    axes[0, 0].set(title="Staged NVT heating", xlabel="time (ps)", ylabel="temperature (K)")
    axes[0, 0].legend(fontsize=8)

    axes[0, 1].plot(npt_t, first_column(npt, "potential"), lw=0.8, label="200 ps equilibration")
    axes[0, 1].plot(prod_t, first_column(production, "potential"), lw=0.8, label="500 ps production")
    axes[0, 1].axvline(prod_t[0], color="k", ls="--", lw=0.8)
    axes[0, 1].set(title="NPT potential energy", xlabel="time (ps)", ylabel="potential (kcal/mol)")
    axes[0, 1].legend(fontsize=8)

    npt_density = first_column(npt, "density")
    prod_density = first_column(production, "density")
    axes[1, 0].plot(npt_t, npt_density, lw=0.9, label="equilibration")
    axes[1, 0].plot(prod_t, prod_density, lw=0.9, label="production")
    axes[1, 0].axvline(prod_t[0], color="k", ls="--", lw=0.8)
    axes[1, 0].set(title="NPT density", xlabel="time (ps)", ylabel="density (g/cm3)")
    axes[1, 0].legend(fontsize=8)

    pressure = first_column(production, "pressure")
    finite = np.isfinite(pressure)
    axes[1, 1].plot(prod_t[finite], pressure[finite], lw=0.5, alpha=0.25, label="instantaneous")
    axes[1, 1].plot(prod_t[finite], moving_average(pressure[finite], 25), lw=1.2, label="25-point mean")
    axes[1, 1].axhline(1.0, color="k", ls="--", lw=0.8)
    axes[1, 1].set(title="Production pressure", xlabel="time (ps)", ylabel="pressure (bar)")
    axes[1, 1].legend(fontsize=8)

    fig.suptitle("Ala12 extended SPONGE run: 200 ps NPT equilibration + 500 ps production")
    path = FIGURES / "ala12_extended_thermodynamics.png"
    fig.savefig(path, dpi=220)
    plt.close(fig)
    prod_temp = first_column(production, "temperature")
    prod_potential = first_column(production, "potential")
    return {
        "figure": str(path.relative_to(ROOT)),
        "production_time_ps": float(prod_t[-1] - prod_t[0]),
        "temperature_mean_K": float(np.nanmean(prod_temp)),
        "temperature_blocks_K": five_blocks(prod_temp[1:]),
        "density_mean_g_cm3": float(np.nanmean(prod_density)),
        "density_blocks_g_cm3": five_blocks(prod_density[1:]),
        "density_slope_g_cm3_per_ns": slope_per_ns(prod_t[1:], prod_density[1:]),
        "potential_blocks_kcal_mol": five_blocks(prod_potential[1:]),
        "potential_slope_kcal_mol_per_ns": slope_per_ns(prod_t[1:], prod_potential[1:]),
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


def plot_alad() -> dict:
    run = ROOT / "runs/alad-extended"
    normal = np.loadtxt(run / "normal-md/phi-psi-from-trajectory.txt")
    meta_angles = np.loadtxt(run / "meta/phi-psi-from-trajectory.txt")
    meta_grid = np.loadtxt(run / "meta/Meta_Potential.txt", comments="#")
    umbrella = ROOT / "runs/umbrella-extended"
    umbrella_report = json.loads((umbrella / "report.json").read_text())
    wham = np.loadtxt(umbrella / "wham.dat")

    fig, axes = plt.subplots(2, 3, figsize=(15, 8), constrained_layout=True)
    axes[0, 0].scatter(np.degrees(normal[:, 0]), np.degrees(normal[:, 1]), s=3, alpha=0.25)
    axes[0, 0].set(title="Normal MD (2 ns)", xlabel="phi (deg)", ylabel="psi (deg)", xlim=(-180, 180), ylim=(-180, 180))
    axes[0, 1].scatter(
        np.degrees(meta_angles[:, 0]), np.degrees(meta_angles[:, 1]), s=3,
        alpha=0.3, c=np.arange(len(meta_angles)), cmap="viridis",
    )
    axes[0, 1].set(title="Standard MetaD (2 ns)", xlabel="phi (deg)", ylabel="psi (deg)", xlim=(-180, 180), ylim=(-180, 180))

    phi_unique = np.unique(meta_grid[:, 0])
    psi_unique = np.unique(meta_grid[:, 1])
    bias = meta_grid[:, 2].reshape(phi_unique.size, psi_unique.size)
    diagnostic_surface = -bias
    diagnostic_surface -= np.nanmin(diagnostic_surface)
    image = axes[0, 2].imshow(
        diagnostic_surface.T, origin="lower", extent=(-180, 180, -180, 180),
        aspect="auto", cmap="magma", vmin=0,
    )
    axes[0, 2].set(title="MetaD -Vbias diagnostic", xlabel="phi (deg)", ylabel="psi (deg)")
    fig.colorbar(image, ax=axes[0, 2], label="relative diagnostic (kcal/mol)")

    fractions, normal_cov = cumulative_coverage(normal)
    _, meta_cov = cumulative_coverage(meta_angles)
    axes[1, 0].plot(2.0 * fractions, normal_cov, marker="o", label="normal MD")
    axes[1, 0].plot(2.0 * fractions, meta_cov, marker="o", label="MetaD")
    axes[1, 0].set(title="36x36 phi/psi coverage growth", xlabel="time (ns)", ylabel="occupied-bin fraction")
    axes[1, 0].legend()

    bins = np.linspace(-np.pi, np.pi, 73)
    for index in range(umbrella_report["window_count"]):
        values = np.loadtxt(umbrella / f"window-{index:02d}/psi-from-trajectory.txt", ndmin=1)
        values = values[int(0.2 * len(values)):]
        axes[1, 1].hist(values, bins=bins, density=True, histtype="step", lw=0.7, alpha=0.75)
    axes[1, 1].set(title="24 umbrella windows (500 ps each)", xlabel="psi (rad)", ylabel="density")
    axes[1, 2].plot(wham[:, 0], wham[:, 1], lw=1.5)
    axes[1, 2].set(title="Xponge WHAM PMF", xlabel="psi (rad)", ylabel="relative F (kcal/mol)")
    fig.suptitle("Alanine dipeptide: matched normal MD, standard MetaD, and Umbrella")
    path = FIGURES / "alad_extended_sampling_comparison.png"
    fig.savefig(path, dpi=220)
    plt.close(fig)

    overlaps = np.asarray(umbrella_report["analysis"]["adjacent_histogram_overlap"])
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
    summary = {"ala12": plot_ala12(), "alad": plot_alad()}
    path = ROOT / "results/extended-summary.json"
    path.write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
