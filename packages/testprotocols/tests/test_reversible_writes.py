"""Reversible writes (proposal 2026-12-11, P1 to P14)."""

from __future__ import annotations

import inspect
import re
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[3]


def _doc(obj: object) -> str:
    return " ".join((inspect.getdoc(obj) or "").split())


def _flat(path: str) -> str:
    return " ".join((_ROOT / path).read_text().split())


# --- P1: the Undo, Secrets and No side effects rules ---


def test_p1_rules_are_in_the_readme() -> None:
    readme = _flat("docs/archetypes/README.md")
    start = readme.index("## Driver-facing rules")
    section = readme[start : readme.index(" ## ", start + 4)]
    assert re.match(r"## Driver-facing rules Fifteen named rules", section)
    assert "Twelve named rules" not in readme
    order = [
        section.index(f"- **{name}.**")
        for name in ("Named statistic", "Undo", "Secrets", "No side effects")
    ]
    assert order == sorted(order)
    for sentence in (
        "What a test creates, a member or a stated value removes",
        "valid for writing back to the device it was read from",
        "The driver never sets the prerequisite itself",
        "can anything else on the device depend on it?",
        "is not refused for an unmet prerequisite",
    ):
        assert sentence in section
    # every place that lists the rule names after "Named statistic" names the three
    listings = list(re.finditer(r'"Named statistic"', readme))
    assert len(listings) >= 2
    for hit in listings:
        assert '"Undo", "Secrets" and "No side effects"' in readme[hit.end() : hit.end() + 200]


def test_p1_question_8_carries_no_side_effects() -> None:
    questions = _flat("docs/proposals/README.md")
    assert (
        "no driver could ever show that it worked. A write changes nothing "
        "its paired read does not show"
    ) in questions


def test_p1_flow_export_takes_its_leftovers_away() -> None:
    from testprotocols.flow_export import FlowExport

    doc = _doc(FlowExport.set_flow_export)
    assert "``None`` takes away" in doc
    assert "the collector port and source address" in doc
    assert "returns them to the device's documented default" in doc
