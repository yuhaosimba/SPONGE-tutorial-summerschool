#!/usr/bin/env python3
"""Build the Ala12/TIP3P and ACE-ALA-NME tutorial systems with Xponge."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def import_force_fields():
    import Xponge
    import Xponge.forcefield.amber.ff19sb  # noqa: F401
    import Xponge.forcefield.amber.tip3p  # noqa: F401

    residue_types = Xponge.ResidueType.get_all_types()
    return Xponge, residue_types


def system_summary(molecule, *, label: str, model: str) -> dict:
    residues = list(molecule.residues)
    atoms = [atom for residue in residues for atom in residue.atoms]
    return {
        "label": label,
        "model": model,
        "atom_count": len(atoms),
        "residue_count": len(residues),
        "residue_names": [residue.type.name for residue in residues[:20]],
    }


def build(profile: str, output_root: Path) -> dict:
    Xponge, residue_types = import_force_fields()
    globals().update(residue_types)

    output_root.mkdir(parents=True, exist_ok=True)
    alad_dir = output_root / "alad"
    ala12_dir = output_root / "ala12"
    alad_dir.mkdir(exist_ok=True)
    ala12_dir.mkdir(exist_ok=True)

    alad = ACE + ALA + NME  # noqa: F821 - names are registered by Xponge
    # SPONGE 2.x validates that a non-periodic system carries a sufficiently
    # large sentinel box.  The legacy ALAD examples use the same 999 A value.
    alad.box_length = [999.0, 999.0, 999.0]
    Xponge.save_pdb(alad, str(alad_dir / "ALAD.pdb"))
    Xponge.save_sponge_input(alad, "ALAD", dirname=str(alad_dir))

    ala12 = Xponge.get_peptide_from_sequence("AAAAAAAAAAAA")
    padding = 5.0 if profile == "smoke" else 10.0
    ala12 = Xponge.add_solvent_box(ala12, WAT, padding)  # noqa: F821
    Xponge.save_pdb(ala12, str(ala12_dir / "ALA12.pdb"))
    Xponge.save_sponge_input(ala12, "ALA12", dirname=str(ala12_dir))

    summary = {
        "profile": profile,
        "ala12_padding_angstrom": padding,
        "alad": system_summary(alad, label="ACE-ALA-NME", model="AMBER ff19SB"),
        "ala12": system_summary(
            ala12,
            label="NALA + ALA*10 + CALA in TIP3P",
            model="AMBER ff19SB + TIP3P",
        ),
    }
    (output_root / "system-summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return summary


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile", choices=("smoke", "teaching"), default="smoke")
    parser.add_argument("--output", type=Path, default=Path("data/generated"))
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    build(args.profile, args.output.resolve())
