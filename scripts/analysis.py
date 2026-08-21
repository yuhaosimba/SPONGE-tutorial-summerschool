"""Small, testable analysis helpers for legacy SPONGE CPU outputs."""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pandas as pd


def read_mdout(path: str | Path) -> pd.DataFrame:
    """Read a SPONGE mdout table and preserve unavailable values as NaN."""
    lines = [line.split() for line in Path(path).read_text().splitlines() if line.strip()]
    if len(lines) < 2:
        raise ValueError(f"mdout has no data rows: {path}")
    header = lines[0]
    rows = [row for row in lines[1:] if len(row) == len(header)]
    if not rows:
        raise ValueError(f"mdout rows do not match the header: {path}")
    frame = pd.DataFrame(rows, columns=header)
    return frame.apply(pd.to_numeric, errors="coerce")


def read_crd(path: str | Path, atom_count: int) -> np.ndarray:
    """Read SPONGE float32 binary coordinates as (frame, atom, xyz)."""
    values = np.fromfile(path, dtype=np.float32)
    width = atom_count * 3
    if atom_count <= 0 or values.size == 0 or values.size % width:
        raise ValueError(
            f"{path} contains {values.size} float32 values; expected a multiple of {width}"
        )
    return values.reshape(-1, atom_count, 3)


def _dihedral(points: np.ndarray) -> float:
    p0, p1, p2, p3 = points
    b0 = p0 - p1
    b1 = p2 - p1
    b2 = p3 - p2
    n0 = np.cross(b0, b1)
    n1 = np.cross(-b1, b2)
    b1 /= np.linalg.norm(b1)
    m1 = np.cross(n0, b1)
    return float(-math.atan2(float(np.dot(m1, n1)), float(np.dot(n0, n1))))


def dihedral_series(coordinates: np.ndarray, atoms: tuple[int, int, int, int]) -> np.ndarray:
    """Calculate a periodic dihedral in radians for every trajectory frame."""
    if coordinates.ndim != 3 or coordinates.shape[2] != 3:
        raise ValueError("coordinates must have shape (frames, atoms, 3)")
    if max(atoms) >= coordinates.shape[1]:
        raise IndexError("dihedral atom index exceeds the trajectory atom count")
    return np.asarray([_dihedral(frame[list(atoms)]) for frame in coordinates])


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

