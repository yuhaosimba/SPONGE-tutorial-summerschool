#!/usr/bin/env python3
"""Build the two tutorial systems with Xponge."""

from __future__ import annotations

import json
from pathlib import Path

import Xponge
import Xponge.forcefield.amber.ff19sb  # noqa: F401
import Xponge.forcefield.amber.tip3p  # noqa: F401


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "data/generated"


def molecule_summary(molecule, label: str, force_field: str) -> dict:
    residues = list(molecule.residues)
    return {
        "label": label,
        "force_field": force_field,
        "atom_count": sum(len(residue.atoms) for residue in residues),
        "residue_count": len(residues),
    }


def main() -> None:
    alad_dir = OUTPUT / "alad"
    ala12_dir = OUTPUT / "ala12"
    alad_dir.mkdir(parents=True, exist_ok=True)
    ala12_dir.mkdir(parents=True, exist_ok=True)

    ace = Xponge.ResidueType.get_type("ACE")
    ala = Xponge.ResidueType.get_type("ALA")
    nme = Xponge.ResidueType.get_type("NME")
    wat = Xponge.ResidueType.get_type("WAT")

    alad = ace + ala + nme
    alad.box_length = [999.0, 999.0, 999.0]
    Xponge.save_pdb(alad, str(alad_dir / "ALAD.pdb"))
    Xponge.save_sponge_input(alad, "ALAD", dirname=str(alad_dir))

    ala12 = Xponge.get_peptide_from_sequence("AAAAAAAAAAAA")
    ala12 = Xponge.add_solvent_box(ala12, wat, 10.0)
    Xponge.save_pdb(ala12, str(ala12_dir / "ALA12.pdb"))
    Xponge.save_sponge_input(ala12, "ALA12", dirname=str(ala12_dir))

    summary = {
        "ala12_padding_angstrom": 10.0,
        "alad": molecule_summary(alad, "ACE-ALA-NME", "AMBER ff19SB"),
        "ala12": molecule_summary(
            ala12, "NALA + ALA*10 + CALA in TIP3P", "AMBER ff19SB + TIP3P"
        ),
    }
    (OUTPUT / "system-summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
