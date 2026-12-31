from __future__ import annotations

import tomllib
from pathlib import Path

from setuptools import find_packages

ROOT = Path(__file__).resolve().parents[3]


def test_native_nexus_modules_are_distributed() -> None:
    with (ROOT / "pyproject.toml").open("rb") as handle:
        find = tomllib.load(handle)["tool"]["setuptools"]["packages"]["find"]
    packages = set(
        find_packages(
            where=str(ROOT / find.get("where", ["."])[0]),
            include=find["include"],
            exclude=find.get("exclude", []),
        )
    )
    assert "ui.orb" in packages
    for module in ("nexus.py", "nexus_orb.py", "nexus_i18n.py"):
        assert (ROOT / "ui" / "orb" / module).is_file()

