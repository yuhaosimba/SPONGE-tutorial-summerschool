from __future__ import annotations

import numpy as np

from scripts.analysis import (
    dihedral_series,
    free_energy_from_probability,
    histogram_overlap,
    periodic_difference,
    read_mdout,
)


def test_periodic_difference_wraps_pi_boundary():
    values = np.array([-np.pi + 0.1, np.pi - 0.1])
    refs = np.array([np.pi - 0.1, -np.pi + 0.1])
    delta = periodic_difference(values, refs, 2 * np.pi)
    np.testing.assert_allclose(delta, [0.2, -0.2], atol=1e-12)


def test_dihedral_series_returns_finite_radians():
    frame = np.array(
        [[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [1.0, 1.0, 0.0], [2.0, 1.0, 1.0]]
    )
    values = dihedral_series(np.stack([frame, frame]), (0, 1, 2, 3))
    assert values.shape == (2,)
    assert np.isfinite(values).all()


def test_histogram_overlap_and_free_energy():
    edges = np.linspace(-1, 1, 11)
    assert histogram_overlap(np.array([-0.2, 0.0]), np.array([-0.2, 0.0]), edges) == 1.0
    free_energy = free_energy_from_probability(np.array([0.5, 0.5, 0.0]))
    np.testing.assert_allclose(free_energy[:2], 0.0)
    assert np.isnan(free_energy[2])


def test_real_mdout_parser_tolerates_unavailable_cv(tmp_path):
    mdout = tmp_path / "mdout.txt"
    mdout.write_text("step time PHI PSI\n0 0.0 **** ****\n1 0.1 -1.0 2.0\n")
    frame = read_mdout(mdout)
    assert np.isnan(frame.loc[0, "PHI"])
    assert frame.loc[1, "PSI"] == 2.0

