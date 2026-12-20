"""Own state per object (proposal 2026-12-18, P1 to P18)."""

from __future__ import annotations

import re
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[3]


def _flat(path: str) -> str:
    return " ".join((_ROOT / path).read_text().split())


def test_the_proposal_is_in_the_tree() -> None:
    assert (_ROOT / "docs/proposals/2026-12-18-own-state-per-object.md").is_file()


# --- P1: the Own state and Kinds of state rules; No side effects amended ---


def _rules_section() -> str:
    readme = _flat("docs/archetypes/README.md")
    start = readme.index("## Driver-facing rules")
    return readme[start : readme.index(" ## ", start + 4)]


def test_p1_rules_are_in_the_readme() -> None:
    readme = _flat("docs/archetypes/README.md")
    section = _rules_section()
    assert re.match(r"## Driver-facing rules Seventeen named rules", section)
    assert "Fifteen named rules" not in readme
    order = [
        section.index(f"- **{name}.**")
        for name in ("No side effects", "Own state", "Kinds of state")
    ]
    assert order == sorted(order)
    own = section[section.index("- **Own state.**") : section.index("- **Kinds of state.**")]
    for sentence in (
        "Every object a capability manages has its own state, read and written through its own"
        " member, and typed by the states the reviewed families' documents show: a `bool` for"
        " two states, an `Enum` for more that exclude each other, two fields for two independent"
        " settings.",
        "A read reports an object whatever its own state.",
        "A member concerns only its own object: its read and its write do not look at, depend"
        " on, promise anything about, or change any other object, whatever that object's state"
        " (the interface a route leaves by, the service an interface belongs to, the process a"
        " neighbour belongs to, a device-wide switch, the list a rule sits in).",
        "Whether an object takes effect depends on other settings of the device, which differ"
        " per family; the contract states an object's own state and nothing about its effect.",
        "A family that cannot hold a state reads the value every object has there and refuses a"
        " write of another per value (`NotSupportedError`) before anything is sent.",
        "Where a family keeps a statement in its configuration without applying it, an object so"
        " held reads as its own state off, and a setting so held inside an object reads as not"
        " set.",
    ):
        assert sentence in own, sentence
    kinds = section[section.index("- **Kinds of state.**") :]
    for sentence in (
        "An administrative state is a setting someone configured: the device holds it until it"
        " is changed, and a member writes it.",
        "An operational state is what the device finds: it changes by itself, and no member"
        " writes it.",
        "A field, and an enum, holds one kind.",
        "Where a family gives one word for both (a port shown as disabled, with no link state"
        " beside it), the operational field reports what the device gives, and the"
        " administrative field is filled from the configuration.",
    ):
        assert sentence in kinds, sentence
    # every other place that lists the rule names names the two
    listings = list(re.finditer(r'"Named statistic"', readme))
    assert len(listings) >= 2
    for hit in listings:
        assert '"Own state" and "Kinds of state"' in readme[hit.end() : hit.end() + 600]


def test_p1_no_side_effects_is_amended() -> None:
    section = _rules_section()
    start = section.index("- **No side effects.**")
    rule = section[start : section.index("- **Own state.**")]
    for sentence in (
        "A write is sent whatever the state of a setting it depends on.",
        "The driver never sets that setting itself.",
        "Where the device refuses the write, the call raises a rejection error.",
        "It binds what the driver sends: what the device itself does to another object when"
        " this one changes is that family's behaviour, and is not refused.",
    ):
        assert sentence in rule, sentence
    for gone in (
        "A write whose prerequisite is not met is refused before it starts",
        "The refusal of sentence 3 is a per-value refusal",
        "is not refused for an unmet prerequisite",
        "Where the family has no cited form for the setting's own write",
    ):
        assert gone not in rule, gone


def test_p1_reach_ambiguous_undo_sentences() -> None:
    section = _rules_section()

    def rule(name: str, following: str) -> str:
        return section[section.index(f"- **{name}.**") : section.index(f"- **{following}.**")]

    assert (
        "An object's own state is never such a parameter where its record has a field for it"
        ' ("Own state"); where the record has none, because fewer than two reviewed families'
        " document the form, this paragraph applies as before."
    ) in rule("Read and write reach", "Reads back")
    assert (
        "An object's own state is not the ambiguous part where its record has a field for it."
    ) in rule("Ambiguous object", "Unrecognised word")
    assert (
        "The loss meant is one inside the member's own object: what a family's device does to"
        ' other objects when this one changes is not stated on the member ("Own state").'
    ) in rule("Undo", "Secrets")


def test_p1_questions_8_and_12() -> None:
    questions = _flat("docs/proposals/README.md")
    assert "and the write is sent whatever that setting's state" in questions
    assert "refuses while that prerequisite is not met" not in questions
    start = questions.index("**Partial reads.**")
    partial = questions[start : questions.index("**One device list.**", start)]
    assert "disabled" not in partial
    assert (
        "An object is not left out for its own state where at least two reviewed families"
        " document the form: its record has a field for it." in partial
    )
    check = questions[questions.index("**Kinds of state.**") :]
    assert check.startswith(
        "**Kinds of state.** No field and no enum holds both a setting the caller writes and a"
        " finding of the device. A value that says someone switched the object off sits in the"
        " object's configuration record; a status enum has no such value."
    )
    assert "a status enum has no such value" in check
