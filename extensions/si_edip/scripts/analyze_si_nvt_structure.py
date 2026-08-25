#!/usr/bin/env python3
"""Analyze RDF and first-shell bond angles from the EDIP Si NVT task."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from si_analysis_common import ROOT, load_positions, rdf_and_angles, rdf_first_peak


EXTENSION_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from analysis import read_mdout


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-root", type=Path, default=ROOT / "runs/si-nvt-structure")
    parser.add_argument("--output", type=Path, default=EXTENSION_ROOT / "results")
    args = parser.parse_args()
    run_root = args.run_root.resolve()
    output = args.output.resolve()
    figure_dir = output / "figures"
    figure_dir.mkdir(parents=True, exist_ok=True)

    report = json.loads((run_root / "run-report.json").read_text(encoding="utf-8"))
    temperatures = report["protocol"]["temperatures_K"]
    systems = report["protocol"]["systems"]
    records = []
    structures = {}
    rdf_rows = []
    angle_rows = []
    for temperature in temperatures:
        for system in systems:
            case = run_root / f"{temperature}K" / system / "production"
            mdout = read_mdout(case / "mdout.txt")
            positions, box = load_positions(case, system)
            r, rdf, angle, angle_density, first_shell_mean = rdf_and_angles(
                positions, box
            )
            structures[(temperature, system)] = (r, rdf, angle, angle_density)
            records.append({
                "temperature_target_K": temperature,
                "system": system,
                "frames": len(positions),
                "temperature_mean_K": float(mdout.temperature.mean()),
                "temperature_sd_K": float(mdout.temperature.std()),
                "pressure_mean_bar": float(mdout.pressure.mean()),
                "pressure_sd_bar": float(mdout.pressure.std()),
                "potential_mean_kcal_mol_cell": float(mdout.potential.mean()),
                "potential_sd_kcal_mol_cell": float(mdout.potential.std()),
                "rdf_first_peak_A": rdf_first_peak(r, rdf),
                "first_shell_mean_A": first_shell_mean,
            })
            rdf_rows.extend(
                {"temperature_K": temperature, "system": system, "r_A": x, "g_r": y}
                for x, y in zip(r, rdf)
            )
            angle_rows.extend(
                {
                    "temperature_K": temperature,
                    "system": system,
                    "angle_deg": x,
                    "probability_density": y,
                }
                for x, y in zip(angle, angle_density)
            )

    plt.style.use("seaborn-v0_8-whitegrid")
    plt.rcParams["font.family"] = "DejaVu Sans"
    colors = {300: "#2878B5", 900: "#D95F02", 1200: "#7A9A01"}
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5), constrained_layout=True)
    for temperature in temperatures:
        color = colors.get(temperature, "0.4")
        for system, linestyle in (("bulk", "-"), ("vacancy", "--")):
            r, rdf, angle, angle_density = structures[(temperature, system)]
            axes[0].plot(
                r, rdf, color=color, linestyle=linestyle, linewidth=1.6,
                label=f"{temperature} K {system}",
            )
            axes[1].plot(
                angle, angle_density, color=color, linestyle=linestyle, linewidth=1.6
            )
    axes[0].set(
        xlim=(1.8, 5.1), title="Radial distribution function",
        xlabel="r (Å)", ylabel="g(r)",
    )
    axes[0].legend(frameon=False, fontsize=7, ncol=2)
    axes[1].axvline(
        109.47, color="0.25", linestyle=":", linewidth=1.2,
        label="Ideal tetrahedron: 109.47°",
    )
    axes[1].set(
        xlim=(85, 135), title="First-shell bond-angle distribution",
        xlabel="Si–Si–Si angle (deg)", ylabel="Probability density",
    )
    axes[1].legend(frameon=False, fontsize=8)
    fig.suptitle(
        "EDIP silicon local structure — 100 ps NVT production at fixed volume",
        fontsize=14,
    )
    fig.savefig(figure_dir / "si_nvt_local_structure.png", dpi=180)
    plt.close(fig)

    summary = {
        "method": {
            "ensemble": "NVT",
            "temperature_schedule": "none",
            "first_shell_cutoff_A": 2.8,
            "sampled_frames_per_trajectory": 120,
        },
        "records": records,
    }
    pd.DataFrame(records).to_csv(output / "si-nvt-structure-summary.csv", index=False)
    pd.DataFrame(rdf_rows).to_csv(output / "si-nvt-rdf.csv", index=False)
    pd.DataFrame(angle_rows).to_csv(output / "si-nvt-bond-angle.csv", index=False)
    (output / "si-nvt-structure-summary.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )
    print(pd.DataFrame(records).to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
