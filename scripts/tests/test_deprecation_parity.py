"""Tests for scripts/deprecation_parity.py."""

from __future__ import annotations

from pathlib import Path

from deprecation_parity import deprecation_paragraph, normalise, problems

REPO = Path(__file__).resolve().parents[2]

SENTENCE = (
    "Deprecated: use read_value. Removal not before the first release 6 months after the "
    "release that deprecates it."
)
GAUGE = f'''\
from typing import Protocol

from testprotocols._compat import deprecated


class Gauge(Protocol):
    @deprecated(
        "{SENTENCE}",
        category=None,
    )
    def get_value(self) -> str:
        """Return the value as text.

        Deprecated: use :meth:`read_value`. Removal not before the first release 6 months
        after the release that deprecates it.
        """
        ...

    def read_value(self) -> int:
        """Return the value."""
        ...

    def set_value(self, value: str) -> None:
        """Set the value. *value* as text is deprecated: pass an int."""
        ...

    def get_unit(self) -> str:
        """Return the unit."""
        ...
'''
REGISTER = """\
# Deprecation register

**testprotocols**

| item | replacement | kind | deprecated in | earliest removal |
| --- | --- | --- | --- | --- |
| `testprotocols.gauge:Gauge.get_value` | `read_value` | member | next release | later |
| `Gauge.set_value(value)`: `str` | `int` | parameter | next release | later |
"""


def write_tree(
    root: Path,
    gauge: str = GAUGE,
    register: str = REGISTER,
    *,
    module_source: dict[str, str] | None = None,
    rows: list[str] | None = None,
) -> Path:
    """A tree with ``gauge.py``, any extra modules and the register plus any extra rows."""
    src = root / "packages" / "testprotocols" / "src" / "testprotocols"
    src.mkdir(parents=True)
    (src / "__init__.py").write_text("", encoding="utf-8")
    (src / "gauge.py").write_text(gauge, encoding="utf-8")
    for name, text in (module_source or {}).items():
        (src / name).write_text(text, encoding="utf-8")
    register += "".join(f"{row}\n" for row in rows or [])
    (root / "packages" / "testprotocols" / "DEPRECATIONS.md").write_text(register, "utf-8")
    return root


def test_the_repository_is_consistent() -> None:
    assert problems(REPO) == []


def test_a_consistent_tree_passes(tmp_path: Path) -> None:
    assert problems(write_tree(tmp_path)) == []


def test_normalise_drops_markup() -> None:
    assert normalise("use :meth:`~x.read`  now") == "use x.read now"
    assert deprecation_paragraph("Text.\n\nDeprecated: go.\n  Later.\n\nMore.") == (
        "Deprecated: go.\n  Later."
    )


def test_marker_and_docstring_must_agree(tmp_path: Path) -> None:
    gauge = GAUGE.replace("Removal not before the first release 6 months\n", "Removal soon\n")
    found = problems(write_tree(tmp_path, gauge=gauge))
    assert len(found) == 1
    assert "gauge.py:" in found[0] and "differs from the docstring" in found[0]


def test_a_marked_member_needs_a_row(tmp_path: Path) -> None:
    register = REGISTER.replace("`testprotocols.gauge:Gauge.get_value`", "`Gauge.other`")
    found = problems(write_tree(tmp_path, register=register))
    assert any("no row of" in p and "Gauge.get_value" in p for p in found)


def test_a_deprecated_enum_is_registered_as_a_class(tmp_path: Path) -> None:
    enum = (
        "from enum import StrEnum\n\n"
        "from testprotocols._compat import deprecated\n\n\n"
        "@deprecated(\n"
        '    "Deprecated, with no successor.",\n'
        "    category=None,\n"
        ")\n"
        "class Mode(StrEnum):\n"
        '    """A mode.\n\n'
        "    Deprecated, with no successor.\n"
        '    """\n\n'
        '    ON = "on"\n'
    )
    row = "| `testprotocols.mode:Mode` | none (no successor) | class | next release | later |"
    tree = write_tree(tmp_path, module_source={"mode.py": enum}, rows=[row])
    assert problems(tree) == []


def test_a_member_row_names_a_marked_member(tmp_path: Path) -> None:
    register = REGISTER + "| `Gauge.get_unit` | none | member | next release | later |\n"
    found = problems(write_tree(tmp_path, register=register))
    assert found == [
        "packages/testprotocols/DEPRECATIONS.md:9: member row names `Gauge.get_unit`, "
        "which carries no @deprecated (precise-types-design.md, rule C2)"
    ]


def test_a_parameter_row_needs_the_docstring_to_state_it(tmp_path: Path) -> None:
    gauge = GAUGE.replace(" *value* as text is deprecated: pass an int.", "")
    found = problems(write_tree(tmp_path, gauge=gauge))
    assert len(found) == 1 and "Gauge.set_value" in found[0]


def test_a_released_row_is_checked_too(tmp_path: Path) -> None:
    register = REGISTER.replace("next release | later", "0.1.0 | 2026-01-01")
    assert problems(write_tree(tmp_path, register=register)) == []
    register += "| `Gauge.get_unit` | none | member | 0.1.0 | 2026-01-01 |\n"
    found = problems(write_tree(tmp_path / "unmarked", register=register))
    assert found == [
        "packages/testprotocols/DEPRECATIONS.md:9: member row names `Gauge.get_unit`, "
        "which carries no @deprecated (precise-types-design.md, rule C2)"
    ]


def test_a_released_parameter_row_needs_the_docstring_to_state_it(tmp_path: Path) -> None:
    gauge = GAUGE.replace(" *value* as text is deprecated: pass an int.", "")
    register = REGISTER.replace("next release | later", "0.1.0 | 2026-01-01")
    found = problems(write_tree(tmp_path, gauge=gauge, register=register))
    assert len(found) == 1 and "Gauge.set_value" in found[0]


_ALIAS = '''"""Old names."""

from testprotocols.gauge import Gauge

OldGauge = Gauge
"""Deprecated: use Gauge. Removal not before the first release 6 months after the release
that deprecates it."""
'''
_ALIAS_ROW = (
    "| `testprotocols.old_gauge:OldGauge` | `Gauge` | alias | next release | "
    "next release + 6 months |"
)


def test_an_alias_row_names_an_unmarked_alias(tmp_path: Path) -> None:
    tree = write_tree(tmp_path, module_source={"old_gauge.py": _ALIAS}, rows=[_ALIAS_ROW])
    assert problems(tree) == []


def test_an_alias_row_without_the_alias_is_reported(tmp_path: Path) -> None:
    tree = write_tree(tmp_path, rows=[_ALIAS_ROW])
    assert any("alias row" in p and "OldGauge" in p for p in problems(tree))


def test_an_alias_needs_its_deprecation_sentence(tmp_path: Path) -> None:
    source = _ALIAS.replace("Deprecated: use Gauge.", "The old name.")
    tree = write_tree(tmp_path, module_source={"old_gauge.py": source}, rows=[_ALIAS_ROW])
    assert any("OldGauge" in p and "Deprecated" in p for p in problems(tree))


def test_a_class_row_naming_an_alias_asks_for_the_alias_kind(tmp_path: Path) -> None:
    row = _ALIAS_ROW.replace("| alias |", "| class |")
    tree = write_tree(tmp_path, module_source={"old_gauge.py": _ALIAS}, rows=[row])
    assert any("kind `alias`" in p for p in problems(tree))


def test_an_alias_row_names_the_alias_target_as_its_replacement(tmp_path: Path) -> None:
    row = _ALIAS_ROW.replace("| `Gauge` |", "| `Nonexistent` |")
    tree = write_tree(tmp_path, module_source={"old_gauge.py": _ALIAS}, rows=[row])
    assert any("OldGauge" in p and "replacement" in p for p in problems(tree))


def test_an_alias_row_names_the_module_of_the_alias(tmp_path: Path) -> None:
    row = _ALIAS_ROW.replace("testprotocols.old_gauge:", "testprotocols.nowhere:")
    tree = write_tree(tmp_path, module_source={"old_gauge.py": _ALIAS}, rows=[row])
    assert any("alias row" in p and "OldGauge" in p for p in problems(tree))


def test_a_public_non_class_assignment_is_not_an_alias(tmp_path: Path) -> None:
    source = _ALIAS.replace("from testprotocols.gauge import Gauge", "import os").replace(
        "OldGauge = Gauge", "OldGauge = os.sep"
    )
    tree = write_tree(tmp_path, module_source={"old_gauge.py": source}, rows=[_ALIAS_ROW])
    assert any("names no module-level alias" in p and "OldGauge" in p for p in problems(tree))


def test_a_member_row_naming_an_alias_is_reported(tmp_path: Path) -> None:
    row = (
        "| `testprotocols.old_gauge:OldGauge.get_value` | `read_value` | member | next release | "
        "next release + 6 months |"
    )
    tree = write_tree(tmp_path, module_source={"old_gauge.py": _ALIAS}, rows=[row])
    assert any("kind `alias`" in p for p in problems(tree))


def test_a_same_name_alias_in_another_module_leaves_a_class_row_alone(tmp_path: Path) -> None:
    # ``testprotocols.other:Gauge = Meter`` is an alias named like the marked class
    # ``testprotocols.gauge:Gauge``; the member row names the class's own module.
    other = '''"""Another module."""


class Meter:
    """A meter."""


Gauge = Meter
"""Another name for a meter."""
'''
    tree = write_tree(tmp_path, module_source={"other.py": other})
    assert problems(tree) == []


_DEVICE = '''"""A device."""

from typing import Protocol

from testprotocols.gauge import Gauge


class Panel(Protocol):
    gauge: Gauge
    """The panel's gauge. {state}"""
'''
_ATTRIBUTE_ROW = (
    "| `testprotocols.panel:Panel.gauge` | `Gauge`; narrows at removal (announced) | attribute "
    "| next release | next release + 6 months |"
)


def test_an_attribute_row_reads_the_attribute_docstring(tmp_path: Path) -> None:
    stated = _DEVICE.format(state="It narrows to a meter at removal (announced).")
    tree = write_tree(tmp_path, module_source={"panel.py": stated}, rows=[_ATTRIBUTE_ROW])
    assert problems(tree) == []


def test_an_attribute_row_needs_the_attribute_docstring_to_state_it(tmp_path: Path) -> None:
    silent = _DEVICE.format(state="")
    tree = write_tree(tmp_path, module_source={"panel.py": silent}, rows=[_ATTRIBUTE_ROW])
    assert any("Panel.gauge" in p and "does not state" in p for p in problems(tree))
