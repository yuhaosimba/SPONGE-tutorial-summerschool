"""Analysis helpers built on Xponge's SPONGE output readers."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from Xponge.analysis import MdoutReader


VACUUM_BOX = (999.0, 999.0, 999.0, 90.0, 90.0, 90.0)


def read_mdout(path: str | Path) -> pd.DataFrame:
    """Read a SPONGE mdout with :class:`Xponge.analysis.MdoutReader`."""
    reader = MdoutReader(str(path))
    return pd.DataFrame(reader.data, columns=reader.content)


def load_sponge_universe(
    mass_file: str | Path,
    trajectory: str | Path,
    box: str | Path | tuple[float, float, float, float, float, float] = VACUUM_BOX,
):
    """Load raw SPONGE topology and trajectory through Xponge's MDAnalysis readers."""
    import MDAnalysis as mda
    import Xponge.analysis.md_analysis  # noqa: F401 - registers SPONGE formats

    box_argument = str(box) if isinstance(box, (str, Path)) else box
    return mda.Universe(str(mass_file), str(trajectory), box=box_argument)


def dihedral_series(universe, atoms: tuple[int, int, int, int]) -> np.ndarray:
    """Calculate a dihedral series with MDAnalysis on an Xponge-loaded trajectory."""
    if len(atoms) != 4 or min(atoms) < 0 or max(atoms) >= len(universe.atoms):
        raise IndexError("four valid zero-based atom indices are required")
    group = universe.atoms[list(atoms)]
    return np.radians([group.dihedral.value() for _ in universe.trajectory])


def read_metad_bias_grid(path: str | Path) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Read a MetaD table into a coordinate-checked [psi, phi] bias grid."""
    table = np.loadtxt(path, comments="#", ndmin=2)
    if table.shape[1] < 3:
        raise ValueError(f"MetaD grid needs phi, psi and bias columns: {path}")
    phi = np.unique(table[:, 0])
    psi = np.unique(table[:, 1])
    if table.shape[0] != phi.size * psi.size:
        raise ValueError(f"MetaD grid is incomplete or contains duplicate points: {path}")
    phi_index = np.searchsorted(phi, table[:, 0])
    psi_index = np.searchsorted(psi, table[:, 1])
    bias = np.full((psi.size, phi.size), np.nan)
    bias[psi_index, phi_index] = table[:, 2]
    if not np.isfinite(bias).all():
        raise ValueError(f"MetaD grid is incomplete: {path}")
    return phi, psi, bias


def periodic_difference(values: np.ndarray, references: np.ndarray, period: float) -> np.ndarray:
    delta = np.asarray(values) - np.asarray(references)
    return delta - np.floor(delta / period + 0.5) * period


def histogram_overlap(a: np.ndarray, b: np.ndarray, edges: np.ndarray) -> float:
    hist_a, _ = np.histogram(a[np.isfinite(a)], bins=edges, density=False)
    hist_b, _ = np.histogram(b[np.isfinite(b)], bins=edges, density=False)
    if hist_a.sum() == 0 or hist_b.sum() == 0:
        return 0.0
    pa = hist_a / hist_a.sum()
    pb = hist_b / hist_b.sum()
    return float(np.minimum(pa, pb).sum())


def free_energy_from_probability(probability: np.ndarray, temperature: float = 300.0) -> np.ndarray:
    """Return kcal/mol relative free energy; zero-probability bins become NaN."""
    probability = np.asarray(probability, dtype=float)
    valid = probability > 0
    result = np.full_like(probability, np.nan)
    k_b = 0.00198720425864083  # kcal mol-1 K-1
    result[valid] = -k_b * temperature * np.log(probability[valid])
    if np.any(valid):
        result[valid] -= np.nanmin(result[valid])
    return result
