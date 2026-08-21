# ALAD input notes

- Xponge exports `ACE-ALA-NME` with a 999 A sentinel box for non-periodic runs.
- SPONGE 2.0 dihedral CVs require a valid periodic cell in the tested CPU/GPU builds. `run_alad_observational.py` therefore changes only the run copy to a 60 A box, enables PBC, and uses an 8 A cutoff.
- `cv-meta.toml` is standard two-dimensional MetaD: `sink = 0`, sigma 0.25 rad, hill height 0.25 kcal/mol, and one hill every 500 steps.
- The extended Umbrella runner does not use the CV-restraint path. It adds a periodic cosine torsion to each copied topology, leaves the Xponge-generated source untouched, and recomputes psi from `mdcrd.dat`.
- Near a window center, `2k[1-cos(delta)]` equals `k delta^2` to second order; Xponge WHAM uses that local harmonic coefficient. Always inspect center following and overlap before interpreting the PMF.
