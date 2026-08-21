#!/usr/bin/env python3
"""Create the real CPU observational figures used in the lecture."""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from analysis import read_mdout


ROOT = Path(__file__).resolve().parents[1]
FIGURES = ROOT / "results/figures"


def first_column(frame, name: str) -> np.ndarray:
    positions = [i for i, column in enumerate(frame.columns) if column == name]
    if not positions:
        raise KeyError(f"missing column {name}")
    return frame.iloc[:, positions[0]].to_numpy(dtype=float)


def rolling(values: np.ndarray, window: int = 5) -> np.ndarray:
    if values.size < window:
        return values
    kernel = np.ones(window) / window
    return np.convolve(values, kernel, mode="same")


def plot_ala12() -> dict:
    run = ROOT / "runs/ala12-observational"
    nvt = read_mdout(run / "01_nvt_heat/mdout.txt")
    npt = read_mdout(run / "02_npt_equilibrate/mdout.txt")
    nvt_t = first_column(nvt, "time")
    npt_t = first_column(npt, "time")
    npt_density = first_column(npt, "density")
    pressure = first_column(npt, "pressure")

    boxes = np.loadtxt(run / "02_npt_equilibrate/mdbox.txt", ndmin=2)
    volumes = np.prod(boxes[:, :3], axis=1)
    mass_tokens = (run / "02_npt_equilibrate/ALA12_mass.txt").read_text().split()
    atom_count = int(mass_tokens[0])
    total_mass_amu = sum(float(value) for value in mass_tokens[1 : atom_count + 1])
    density_from_box = total_mass_amu * 1.66053906660 / volumes

    fig, axes = plt.subplots(2, 2, figsize=(11, 7), constrained_layout=True)
    axes[0, 0].plot(nvt_t, first_column(nvt, "temperature"), lw=1)
    axes[0, 0].axhline(300, ls="--", c="k", lw=1)
    axes[0, 0].set(title="Ala12 NVT temperature", xlabel="time (ps)", ylabel="temperature (K)")
    axes[0, 1].plot(nvt_t, first_column(nvt, "potential"), lw=1)
    axes[0, 1].set(title="Ala12 NVT potential", xlabel="time (ps)", ylabel="potential (kcal/mol)")
    axes[1, 0].plot(npt_t, npt_density, label="SPONGE mdout", lw=1.2)
    axes[1, 0].plot(npt_t[: density_from_box.size], density_from_box, "--", label="mass/box check", lw=1)
    axes[1, 0].set(title="Ala12 NPT density", xlabel="time (ps)", ylabel="density (g/cm3)")
    axes[1, 0].legend()
    finite_pressure = np.isfinite(pressure)
    axes[1, 1].plot(npt_t[finite_pressure], pressure[finite_pressure], alpha=0.35, lw=0.7, label="instantaneous")
    axes[1, 1].plot(npt_t[finite_pressure], rolling(pressure[finite_pressure], 7), lw=1.2, label="7-point moving mean")
    axes[1, 1].axhline(1, ls="--", c="k", lw=1)
    axes[1, 1].set(title="Ala12 NPT pressure", xlabel="time (ps)", ylabel="pressure (bar)")
    axes[1, 1].legend()
    fig.suptitle("CPU observational run: thermodynamic curves (not an equilibrium claim)")
    path = FIGURES / "ala12_nvt_npt_thermodynamics.png"
    fig.savefig(path, dpi=220)
    plt.close(fig)
    return {
        "figure": str(path.relative_to(ROOT)),
        "nvt_time_ps": float(nvt_t[-1]),
        "npt_time_ps": float(npt_t[-1]),
        "nvt_temperature_last_half_mean_K": float(np.nanmean(first_column(nvt, "temperature")[len(nvt)//2:])),
        "npt_density_last_half_mean_g_cm3": float(np.nanmean(npt_density[len(npt)//2:])),
        "density_crosscheck_max_abs": float(np.nanmax(np.abs(npt_density[: density_from_box.size] - density_from_box))),
    }


def plot_alad() -> dict:
    normal = np.loadtxt(ROOT / "runs/alad-observational/normal-md/phi-psi-from-trajectory.txt")
    meta_angles = np.loadtxt(ROOT / "runs/alad-observational/meta/phi-psi-from-trajectory.txt")
    meta = np.loadtxt(ROOT / "runs/alad-observational/meta/Meta_Potential.txt", comments="#")
    umbrella_root = ROOT / "runs/umbrella-observational"
    umbrella_report = json.loads((umbrella_root / "report.json").read_text())
    window_samples = [
        np.loadtxt(umbrella_root / f"window-{i:02d}/psi-from-trajectory.txt", ndmin=1)
        for i in range(umbrella_report["window_count"])
    ]
    wham = np.loadtxt(umbrella_root / "wham.dat")

    fig, axes = plt.subplots(2, 3, figsize=(15, 8), constrained_layout=True)
    axes[0, 0].scatter(np.degrees(normal[:, 0]), np.degrees(normal[:, 1]), s=4, alpha=0.35)
    axes[0, 0].set(title="Normal MD coverage", xlabel="phi (deg)", ylabel="psi (deg)", xlim=(-180, 180), ylim=(-180, 180))
    axes[0, 1].scatter(np.degrees(meta_angles[:, 0]), np.degrees(meta_angles[:, 1]), s=5, alpha=0.4, c=np.arange(meta_angles.shape[0]), cmap="viridis")
    axes[0, 1].set(title="Standard MetaD trajectory coverage", xlabel="phi (deg)", ylabel="psi (deg)", xlim=(-180, 180), ylim=(-180, 180))
    phi_unique = np.unique(meta[:, 0])
    psi_unique = np.unique(meta[:, 1])
    potential = meta[:, 2].reshape(phi_unique.size, psi_unique.size)
    image = axes[0, 2].imshow(
        potential.T, origin="lower", extent=(-180, 180, -180, 180), aspect="auto", cmap="coolwarm"
    )
    axes[0, 2].set(title="Standard MetaD final bias", xlabel="phi (deg)", ylabel="psi (deg)")
    fig.colorbar(image, ax=axes[0, 2], label="bias (SPONGE energy units)")

    bins = np.linspace(-np.pi, np.pi, 49)
    axes[1, 0].hist(normal[:, 1], bins=bins, density=True, histtype="step", lw=1.5, label="normal MD")
    axes[1, 0].hist(meta_angles[:, 1], bins=bins, density=True, histtype="step", lw=1.5, label="MetaD biased")
    axes[1, 0].set(title="Raw psi occupancy (not directly comparable FES)", xlabel="psi (rad)", ylabel="density")
    axes[1, 0].legend()
    for i, values in enumerate(window_samples):
        axes[1, 1].hist(values, bins=bins, density=True, histtype="step", alpha=0.8, label=str(i))
    axes[1, 1].set(title="Umbrella window psi histograms", xlabel="psi (rad)", ylabel="density")
    axes[1, 2].plot(wham[:, 0], wham[:, 1], lw=1.5)
    finite_fraction = np.isfinite(wham[:, 1]).mean()
    axes[1, 2].set(
        title=f"Xponge WHAM partial PMF ({finite_fraction:.0%} finite bins)",
        xlabel="psi (rad)", ylabel="relative F (kcal/mol)",
    )
    fig.suptitle("ALAD CPU sampling comparison: observational, not converged")
    path = FIGURES / "alad_sampling_comparison.png"
    fig.savefig(path, dpi=220)
    plt.close(fig)
    return {
        "figure": str(path.relative_to(ROOT)),
        "normal_frames": int(normal.shape[0]),
        "meta_frames": int(meta_angles.shape[0]),
        "umbrella_windows": int(umbrella_report["window_count"]),
        "umbrella_wham_finite_fraction": float(np.isfinite(wham[:, 1]).mean()),
        "umbrella_overlap": umbrella_report["analysis"]["adjacent_histogram_overlap"],
        "scientifically_converged": False,
    }


def main() -> None:
    FIGURES.mkdir(parents=True, exist_ok=True)
    summary = {"ala12": plot_ala12(), "alad": plot_alad()}
    (ROOT / "results/observational-summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
