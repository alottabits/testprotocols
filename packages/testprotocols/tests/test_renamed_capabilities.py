"""Renamed capabilities and models keep their old names for the deprecation period as plain
aliases of the new classes; nothing warns at run time."""

from __future__ import annotations

import ast
import importlib
import subprocess
import sys
from pathlib import Path

import pytest

RENAMES = [
    ("testprotocols.appliance_nat", "ApplianceNat", "testprotocols.nat_rules", "NatRules"),
    (
        "testprotocols.appliance_uplinks",
        "ApplianceUplinks",
        "testprotocols.wan_uplinks",
        "WanUplinks",
    ),
    ("testprotocols.radius_client", "RadiusClient", "testprotocols.aaa_client", "AaaClient"),
    (
        "testprotocols.models.radius",
        "RadiusServerConfig",
        "testprotocols.models.radius",
        "AaaServerConfig",
    ),
]
_SENTENCE = "Removal not before the first release 6 months after the release that deprecates it."


@pytest.mark.parametrize(("old_mod", "old", "new_mod", "new"), RENAMES)
def test_an_old_name_is_the_new_class(old_mod: str, old: str, new_mod: str, new: str) -> None:
    old_cls: object = getattr(importlib.import_module(old_mod), old)
    assert old_cls is getattr(importlib.import_module(new_mod), new)
    assert not hasattr(old_cls, "__deprecated__")  # an alias carries no marker


@pytest.mark.parametrize(("old_mod", "old", "new_mod", "new"), RENAMES)
def test_an_alias_states_its_deprecation(old_mod: str, old: str, new_mod: str, new: str) -> None:
    source = Path(importlib.import_module(old_mod).__file__ or "").read_text(encoding="utf-8")
    body = ast.parse(source).body
    index = next(
        i
        for i, node in enumerate(body)
        if isinstance(node, ast.Assign)
        and any(isinstance(t, ast.Name) and t.id == old for t in node.targets)
    )
    doc = body[index + 1]
    assert isinstance(doc, ast.Expr) and isinstance(doc.value, ast.Constant)
    assert " ".join(str(doc.value.value).split()) == f"Deprecated: use {new}. {_SENTENCE}"


def test_the_old_names_import_and_build_without_a_warning() -> None:
    code = (
        "import warnings; warnings.simplefilter('error')\n"
        "from testprotocols import ApplianceNat, ApplianceUplinks, RadiusClient, SwitchAcl\n"
        "from testprotocols.models import AaaProtocol, RadiusServerConfig\n"
        "config = RadiusServerConfig('r1', '192.0.2.1', 1812, None)\n"
        "assert config.protocol is AaaProtocol.RADIUS\n"
        "import testprotocols.devices.switch, testprotocols.devices.sdwan\n"
    )
    result = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, check=False
    )
    assert result.returncode == 0, result.stderr


def test_no_module_resolves_names_at_run_time() -> None:
    import testprotocols
    import testprotocols.models

    assert not hasattr(testprotocols, "__getattr__")
    assert not hasattr(testprotocols.models, "__getattr__")
