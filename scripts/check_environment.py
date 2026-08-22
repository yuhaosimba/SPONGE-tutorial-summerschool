#!/usr/bin/env python3
"""Report the tutorial runtime without mutating the environment."""

from __future__ import annotations

import importlib
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path


def resolve_sponge() -> Path | None:
    explicit = os.environ.get("SPONGE_BIN")
    candidate = Path(explicit).expanduser() if explicit else None
    if candidate and candidate.is_file():
        return candidate.resolve()
    located = shutil.which("SPONGE")
    return Path(located).resolve() if located else None


def linked_libraries(binary: Path) -> str:
    if platform.system() != "Linux" or shutil.which("ldd") is None:
        return ""
    return subprocess.run(
        ["ldd", str(binary)],
        check=False,
        capture_output=True,
        text=True,
    ).stdout


def main() -> int:
    packages = {}
    for name in ("Xponge", "numpy", "scipy", "pandas", "matplotlib", "MDAnalysis"):
        try:
            module = importlib.import_module(name)
            packages[name] = getattr(module, "__version__", "installed")
        except Exception as exc:  # pragma: no cover - diagnostic path
            packages[name] = f"ERROR: {type(exc).__name__}: {exc}"

    sponge = resolve_sponge()
    libraries = linked_libraries(sponge) if sponge else ""
    accelerator_links = [
        line.strip()
        for line in libraries.splitlines()
        if "libcuda" in line.lower() or "libcudart" in line.lower()
    ]
    missing_libraries = [
        line.strip() for line in libraries.splitlines() if "not found" in line.lower()
    ]
    probe = None
    if sponge:
        completed = subprocess.run(
            [str(sponge), "-v"], check=False, capture_output=True, text=True
        )
        started = completed.returncode == 0 and "SPONGE" in completed.stdout
        version_line = next(
            (line for line in completed.stdout.splitlines() if line.startswith("v")),
            None,
        )
        probe = {
            "returncode": completed.returncode,
            "started": started,
            "version": version_line,
            "stdout_head": completed.stdout.splitlines()[:3],
            "stderr_head": completed.stderr.splitlines()[:3],
        }
    report = {
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "cpu_count": os.cpu_count(),
        "sponge": str(sponge) if sponge else None,
        "backend_hint": "accelerator" if accelerator_links else "cpu-or-static-accelerator",
        "accelerator_links": accelerator_links,
        "missing_libraries": missing_libraries,
        "runtime_probe": probe,
        "packages": packages,
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    healthy = (
        sponge
        and not missing_libraries
        and probe
        and probe["started"]
    )
    return 0 if healthy else 1


if __name__ == "__main__":
    raise SystemExit(main())
