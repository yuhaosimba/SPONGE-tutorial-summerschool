#!/usr/bin/env python3
"""Compare analyzed Normal MD, MetaD, and Umbrella results."""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

try:
    from .analyze_alad import format_duration, load_alad_data
    from .analyze_umbrella import load_umbrella_data
except ImportError:
    from analyze_alad import format_duration, load_alad_data
    from analyze_umbrella import load_umbrella_data


ROOT = Path(__file__).resolve().parents[1]
PROFILES = ("teaching", "production")


def compare(profile: str) -> Path:
    alad = load_alad_data(profile)
    umbrella = load_umbrella_data(profile)
    phi_grid, psi_grid, bias = alad["bias_grid"]
    diagnostic = -bias
    diagnostic -= np.nanmin(diagnostic)
    report = umbrella["report"]
    summary = umbrella["summary"]
    duration = format_duration(alad["duration_ps"])
    umbrella_duration = format_duration(report["step_limit"] * 0.001)

    fig, axes = plt.subplots(2, 3, figsize=(15, 8), constrained_layout=True)
    axes[0, 0].scatter(np.degrees(alad["normal"][:, 0]), np.degrees(alad["normal"][:, 1]), s=3, alpha=0.25)
    axes[0, 0].set(title=f"Normal MD ({duration})", xlabel="phi (deg)", ylabel="psi (deg)", xlim=(-180, 180), ylim=(-180, 180))
    axes[0, 1].scatter(np.degrees(alad["meta"][:, 0]), np.degrees(alad["meta"][:, 1]), s=3, alpha=0.28, color="#e07a1f")
    axes[0, 1].set(title=f"Standard MetaD ({duration})", xlabel="phi (deg)", ylabel="psi (deg)", xlim=(-180, 180), ylim=(-180, 180))
    color = plt.cm.ScalarMappable(norm=plt.Normalize(-180.0, 180.0), cmap="twilight")
    for index, angles in enumerate(umbrella["angles"]):
        center = np.degrees(report["windows"][index]["center"])
        axes[0, 2].scatter(np.degrees(angles[:, 0]), np.degrees(angles[:, 1]), s=2, alpha=0.18, color=color.to_rgba(center))
    axes[0, 2].set(title=f"Umbrella ({report['window_count']} x {umbrella_duration})", xlabel="phi (deg)", ylabel="psi (deg)", xlim=(-180, 180), ylim=(-180, 180))
    image = axes[1, 0].imshow(
        diagnostic, origin="lower",
        extent=(np.degrees(phi_grid[0]), np.degrees(phi_grid[-1]), np.degrees(psi_grid[0]), np.degrees(psi_grid[-1])),
        aspect="auto", cmap="magma", vmin=0, vmax=float(np.nanmax(diagnostic)),
    )
    axes[1, 0].set(title="MetaD -Vbias diagnostic", xlabel="phi (deg)", ylabel="psi (deg)")
    fig.colorbar(image, ax=axes[1, 0], label="relative diagnostic (kcal/mol)")
    bins = np.linspace(-np.pi, np.pi, 73)
    for index, angles in enumerate(umbrella["angles"]):
        center = np.degrees(report["windows"][index]["center"])
        axes[1, 1].hist(angles[:, 1], bins=bins, density=True, histtype="step", lw=0.8, color=color.to_rgba(center))
    overlap = summary["umbrella_overlap_min_mean_max"]
    axes[1, 1].set(title=f"Window overlap: min {overlap[0]:.3f}, mean {overlap[1]:.3f}", xlabel="psi (rad)", ylabel="density")
    axes[1, 2].plot(umbrella["wham"][:, 0], umbrella["wham"][:, 1], lw=1.5, color="#2f6f9f")
    axes[1, 2].set(title="Xponge WHAM PMF", xlabel="psi (rad)", ylabel="relative F (kcal/mol)")
    fig.suptitle(f"Vacuum alanine dipeptide — {profile} comparison")
    output = ROOT / f"results/figures/alad_{profile}_sampling_comparison.png"
    fig.savefig(output, dpi=220)
    plt.close(fig)
    print(output)
    return output


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile", choices=PROFILES, default="teaching")
    args = parser.parse_args()
    compare(args.profile)


if __name__ == "__main__":
    main()
