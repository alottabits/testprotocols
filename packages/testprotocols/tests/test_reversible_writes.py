"""Reversible writes (proposal 2026-12-11, P1 to P14)."""

from __future__ import annotations

import dataclasses
import inspect
import re
from pathlib import Path

from _helpers import protocol_attrs

M = dataclasses.MISSING

_ROOT = Path(__file__).resolve().parents[3]


def _doc(obj: object) -> str:
    return " ".join((inspect.getdoc(obj) or "").split())


def _fields(cls: type) -> list[tuple[str, str, object]]:
    return [(f.name, str(f.type), f.default) for f in dataclasses.fields(cls)]


def _frozen(cls: type) -> bool:
    return bool(cls.__dataclass_params__.frozen)  # type: ignore[attr-defined]  # CPython dataclass bookkeeping, not in typeshed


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


# --- P10: the tagged secret; SnmpCommunity, AaaServerConfig, the AaaClient server order ---


def test_p10_secret() -> None:
    from testprotocols.models import Secret, SecretForm
    from testprotocols.models import networking as home

    assert Secret is home.Secret and SecretForm is home.SecretForm
    assert {m.name: m.value for m in SecretForm} == {
        "CLEAR": "clear",
        "DEVICE_STORED": "device_stored",
        "UNREADABLE": "unreadable",
    }
    assert _frozen(Secret)
    assert _fields(Secret) == [("form", "SecretForm", M), ("text", "str | None", None)]
    assert "hunter2" not in repr(Secret(SecretForm.CLEAR, "hunter2"))
    assert "__post_init__" not in vars(Secret)
    assert Secret(SecretForm.UNREADABLE, "x").text == "x"


def test_p10_snmp_community_name_is_a_secret() -> None:
    from testprotocols.models import Secret, SecretForm, SnmpAccess, SnmpCommunity
    from testprotocols.snmp_agent import SnmpAgent

    assert _fields(SnmpCommunity)[0][:2] == ("name", "Secret")
    community = SnmpCommunity(Secret(SecretForm.CLEAR, "public-text"), SnmpAccess.READ_ONLY)
    assert "public-text" not in repr(community)
    for member in (SnmpAgent, SnmpAgent.set_communities, SnmpAgent.get_communities):
        doc = _doc(member)
        assert "without their names" not in doc
        assert "``name=None`` on every family" not in doc
    assert "malformed (``ValueError``" in _doc(SnmpAgent.set_communities)


def test_p10_aaa_server_config_secret() -> None:
    from testprotocols.models import AaaServerConfig, RadiusServerConfig, Secret, SecretForm

    assert RadiusServerConfig is AaaServerConfig
    assert _fields(AaaServerConfig)[-1] == ("secret", "Secret", Secret(SecretForm.UNREADABLE))
    last = dataclasses.fields(AaaServerConfig)[-1]
    assert last.kw_only is True and last.repr is False
    released = AaaServerConfig("rad-1", "192.0.2.10", 1812, 1813)
    assert released == AaaServerConfig("rad-1", "192.0.2.10", 1812, 1813)
    assert released.secret == Secret(SecretForm.UNREADABLE)
    assert "intentionally absent" not in _doc(AaaServerConfig)


def test_p10_aaa_client_members() -> None:
    from testprotocols.aaa_client import AaaClient

    add = inspect.signature(AaaClient.add_server).parameters["secret"]
    upd = inspect.signature(AaaClient.update_server).parameters["secret"]
    assert str(add.annotation) == "str | Secret"
    assert str(upd.annotation) == "str | Secret | None" and upd.default is None
    assert {"get_server_order", "set_server_order"} <= protocol_attrs(AaaClient)
    setter = _doc(AaaClient.set_server_order)
    assert "a held server left out is refused per value" in setter
    assert "a name given twice is malformed (``ValueError``)" in setter
    assert "``OperatorLogin.set_login_order``" in setter
    assert "``None`` where the family holds no such device-wide order" in _doc(
        AaaClient.get_server_order
    )
    assert "accounting destination" in _doc(AaaClient.remove_server)

    class Released:
        def add_server(self) -> None: ...
        def update_server(self) -> None: ...
        def remove_server(self) -> None: ...
        def list_servers(self) -> None: ...
        def get_server(self) -> None: ...
        def test_server_reachable(self) -> None: ...

    assert not isinstance(Released(), AaaClient)
