"""Pins of the routing-processes change (``docs/proposals/2026-12-25-routing-processes.md``).

One section per item, P1 to P5: the shape, the sentences each docstring gains and the ones it loses.
"""

from __future__ import annotations

import ast
import dataclasses
import importlib
import inspect
import typing
from pathlib import Path

import pytest
from _helpers import assert_str_value, protocol_attrs
from testprotocols import bgp as bgp_module
from testprotocols import ospf as ospf_module
from testprotocols.bgp import Bgp, BgpWhiteBox
from testprotocols.models.sdwan_appliance import BgpConfig, BgpProcess
from testprotocols.models.switch_routing import (
    OspfAddressFamily,
    OspfConfig,
    OspfNeighborStatus,
    OspfProcess,
    OspfVersion,
)
from testprotocols.models.wan_edge import RouteEntry
from testprotocols.ospf import Ospf

ROOT = Path(__file__).resolve().parents[3]
EMPTY = inspect.Parameter.empty
VRF = ("vrf", "str | None", None)
VERSION = ("version", "OspfVersion", EMPTY)


def _flat(relative: str) -> str:
    return " ".join((ROOT / relative).read_text(encoding="utf-8").split())


def _doc(obj: object) -> str:
    return " ".join((inspect.getdoc(obj) or "").split())


def _shape(
    member: typing.Callable[..., object],
) -> tuple[list[str], list[tuple[str, str, object]], str]:
    """The positional names, the keyword-only parameters and the return annotation."""
    sig = inspect.signature(member)
    positional = [
        n for n, p in sig.parameters.items() if p.kind is not p.KEYWORD_ONLY and n != "self"
    ]
    keywords = [
        (n, str(p.annotation), p.default)
        for n, p in sig.parameters.items()
        if p.kind is p.KEYWORD_ONLY
    ]
    return positional, keywords, str(sig.return_annotation)


def _record(cls: type) -> list[tuple[str, object]]:
    assert dataclasses.is_dataclass(cls)
    return [(f.name, f.type) for f in dataclasses.fields(cls)]


# --- P1: Ospf, a listing and a selection ---


def test_p1_records() -> None:
    assert [m.name for m in OspfAddressFamily] == [
        "IPV4_UNICAST",
        "IPV6_UNICAST",
        "IPV4_MULTICAST",
        "IPV6_MULTICAST",
        "NONE",
        "UNSTATED",
    ]
    for member in OspfAddressFamily:
        assert_str_value(member, member.name.lower())
    assert _record(OspfProcess) == [
        ("vrf", "str | None"),
        ("version", "OspfVersion"),
        ("address_family", "OspfAddressFamily"),
        ("device_id", "str | None"),
    ]
    process = OspfProcess(
        vrf=None,
        version=OspfVersion.V2,
        address_family=OspfAddressFamily.IPV4_UNICAST,
        device_id="1",
    )
    with pytest.raises(dataclasses.FrozenInstanceError):
        process.vrf = "blue"  # type: ignore[misc]  # frozen is what is under test
    with pytest.raises(TypeError):
        OspfProcess(None, OspfVersion.V2)  # type: ignore[call-arg, misc]  # keyword-only


def test_p1_records_are_exported() -> None:
    models = importlib.import_module("testprotocols.models")
    routing = importlib.import_module("testprotocols.models.switch_routing")
    for name, cls in (
        ("OspfProcess", OspfProcess),
        ("OspfAddressFamily", OspfAddressFamily),
        ("BgpProcess", BgpProcess),
    ):
        assert getattr(models, name) is cls
        assert name in models.__all__
    assert {"OspfProcess", "OspfAddressFamily"} <= set(routing.__all__)


def test_p1_signatures() -> None:
    assert _shape(Ospf.list_ospf_processes) == ([], [], "list[OspfProcess]")
    optional = ("version", "OspfVersion | None", None)
    assert _shape(Ospf.get_ospf_config) == ([], [VRF, optional], "OspfConfig | None")
    assert _shape(Ospf.set_ospf_config) == (["config"], [VRF, optional], "None")
    unnamed, named = typing.get_overloads(Ospf.get_ospf_config)
    assert _shape(unnamed) == ([], [VRF, ("version", "None", None)], "OspfConfig | None")
    assert _shape(named) == ([], [VRF, VERSION], "OspfConfig | None")
    write, remove = typing.get_overloads(Ospf.set_ospf_config)
    assert _shape(write) == (["config"], [VRF, optional], "None")
    assert _shape(remove) == (["config"], [VRF, VERSION], "None")
    assert inspect.signature(write).parameters["config"].annotation == "OspfConfig"
    assert inspect.signature(remove).parameters["config"].annotation == "None"
    assert "list_ospf_processes" in protocol_attrs(Ospf)


def test_p1_only_the_read_without_version_is_marked() -> None:
    tree = ast.parse(Path(ospf_module.__file__).read_text("utf-8"))
    marked = [
        (node.name, ast.unparse(d))
        for node in ast.walk(tree)
        if isinstance(node, ast.FunctionDef)
        for d in node.decorator_list
        if "deprecated" in ast.unparse(d)
    ]
    ((name, marker),) = marked
    assert name == "get_ospf_config"
    assert "category=None" in marker
    sentence = (
        "Deprecated: the call without *version*; pass *version*. At removal *version* becomes"
        " required. Removal not before the first release 6 months after the release that"
        " deprecates it."
    )
    assert sentence in marker
    assert sentence in _doc(Ospf.get_ospf_config)
    register = _flat("packages/testprotocols/DEPRECATIONS.md")
    assert (
        "| `testprotocols.ospf:Ospf.get_ospf_config` without `version` | `version`, an"
        " `OspfVersion`; at removal `version` becomes required | parameter | next release | next"
        " release + 6 months |"
    ) in register


def test_p1_one_driver_signature_satisfies_both_overload_pairs() -> None:
    class Driver:
        def list_ospf_processes(self) -> list[OspfProcess]:
            return []

        def get_ospf_config(
            self, *, vrf: str | None = None, version: OspfVersion | None = None
        ) -> OspfConfig | None:
            return None

        def set_ospf_config(
            self,
            config: OspfConfig | None,
            *,
            vrf: str | None = None,
            version: OspfVersion | None = None,
        ) -> None:
            return None

        def get_ospf_router_id(self, *, vrf: str | None = None, version: OspfVersion) -> str | None:
            return None

        def get_ospf_neighbors(
            self, *, vrf: str | None = None, version: OspfVersion
        ) -> list[OspfNeighborStatus]:
            return []

    device: Ospf = Driver()  # the type checkers judge the assignment
    assert isinstance(device, Ospf)
    found = device.get_ospf_config(version=OspfVersion.V3)
    device.set_ospf_config(None, version=OspfVersion.V3)
    assert found is None


@pytest.mark.parametrize(
    "sentence",
    [
        "This contract names one by ``(vrf, version)``: the routing instance it serves and its"
        " OSPF version. The device's own process ID or name is a label"
        " (``OspfProcess.device_id``), never an argument.",
        "``None`` is the instance the driver works in by default, which its docstring names; it"
        ' has no other name here (``docs/archetypes/README.md``, "One meaning of ``vrf``"). The'
        " empty string is malformed (``ValueError``). An instance the device does not hold raises"
        " ``KeyError``, from the driver's own read before any write; no member creates one.",
        "and so does a driver that does not reach one yet, which its docstring states.",
        "``get_ospf_config`` alone still takes a call without it, for a deprecation period. A"
        " version the family does not read is refused per value.",
        "``OspfVersion.V3`` the OSPFv3 instance that carries IPv6 unicast.",
        "No other member reads, writes or removes one, and none of its own settings or"
        " neighbours appears in the answer for ``V3``.",
        "every read of that key raises the no-acknowledgement error naming both by"
        " ``device_id``. An OSPFv3 instance for another address family does not answer to the"
        " key.",
    ],
)
def test_p1_class_docstring(sentence: str) -> None:
    assert sentence in _doc(Ospf)


def test_p1_listing_docstring() -> None:
    doc = _doc(Ospf.list_ospf_processes)
    for sentence in (
        "Return every OSPF process the device holds, switched off or not, in no particular order.",
        "One entry per ``(vrf, version, address_family)`` and process: two processes of one key"
        " are two entries. Where one device process serves several instances or address families,"
        " each is an entry, with the same ``device_id``.",
        "The listing does not raise because a process holds something ``OspfConfig`` cannot"
        " state. An empty list means the device holds no OSPF process.",
    ):
        assert sentence in doc, sentence


def test_p1_record_docstrings() -> None:
    process = _doc(OspfProcess)
    assert "always ``IPV4_UNICAST`` for OSPFv2" in process
    assert "a label for messages and reports. ``None`` means that the family gives its" in process
    family = _doc(OspfAddressFamily)
    assert "the four for which RFC 5838 assigns OSPFv3 instance IDs" in family
    assert "``NONE``: the process holds no address family" in family
    # one meaning: a process that holds none is told apart from one the device does not name
    assert family.endswith(
        "``UNSTATED``: the device does not say which one, for example because it tells the family"
        " by an instance ID that RFC 5838 leaves unassigned."
    )
    config = _doc(OspfConfig)
    assert (
        "``Ospf.get_ospf_config`` reads ``None`` where the device holds no process of the"
        " instance and version selected, and ``Ospf.set_ospf_config(None, version=...)`` removes"
        " one. The instance is an argument of both, not a field."
    ) in config
    routing = _doc(importlib.import_module("testprotocols.models.switch_routing"))
    assert (
        "``RoutedInterface.vrf`` names the routing instance an interface is in; an OSPF process is"
        " selected by one (``ospf.Ospf``)."
    ) in routing
    assert "default VRF" not in routing


def test_p1_read_docstring() -> None:
    doc = _doc(Ospf.get_ospf_config)
    for sentence in (
        "Return the configuration of one OSPF process, selected by *vrf* and *version*; ``None``"
        " where the device holds no such process.",
        "do not change the answer; ``list_ospf_processes`` shows them.",
        "Without *version* the read takes the OSPFv2 process of the instance where one is held,"
        " and otherwise the OSPFv3 one, on every family; ``OspfConfig.version`` says which.",
        "Where the only process held for that instance is one the driver or this contract cannot"
        " read, that call raises the no-acknowledgement error naming it, never ``None``.",
    ):
        assert sentence in doc, sentence


def test_p1_write_docstring() -> None:
    doc = _doc(Ospf.set_ospf_config)
    for sentence in (
        "Write *config* to the OSPF process of *vrf* and ``config.version``; ``None`` removes a"
        " process.",
        "writing an OSPFv3 configuration leaves a held OSPFv2 process alone",
        "one that differs from ``config.version`` is a ``ValueError``.",
        "removes the process of *vrf* and *version*, and every one where two answer to that key."
        " *version* is required with ``None``: left out, the call is a ``ValueError`` and nothing"
        " is sent, whatever the device holds.",
        "Where no such process is held it sends nothing, also when the device holds processes of"
        " other instances.",
        "A configuration for a key two held processes answer to raises the no-acknowledgement"
        " error, naming both, and nothing is sent.",
        "A write or a removal that the family could only send by removing one is refused per"
        " value (``NotSupportedError``), naming it, and nothing is sent.",
        "An OSPFv3 process that holds no address family (``OspfAddressFamily.NONE``) answers to no"
        " key, and a removal leaves it as held.",
        "Where no process answers to the key of a configuration for ``V3`` and the instance holds"
        " one such process, the write fills it: it adds the IPv6 unicast address family, and the"
        " process answers to the key from then on.",
        "Where two could take it, the write raises the no-acknowledgement error, naming both, and"
        " nothing is sent.",
        "``None`` then removes that process whole: the state it was found in, without an address"
        " family, is not put back.",
        "On a family whose form for IPv6 does not enter such a process, the write creates a process"
        " as usual, and the driver's docstring says so.",
        "a write for ``V3`` that changes it changes it for the others too, and the driver's"
        " docstring names those settings.",
        "A held process is found by its instance and version, not by its number.",
        "Written where the instance holds no process of that version, it creates the process"
        " switched off.",
    ):
        assert sentence in doc, sentence


def test_p1_every_removal_is_named_with_its_version() -> None:
    source = ROOT / "packages/testprotocols/src/testprotocols"
    left = [str(p) for p in source.rglob("*.py") if "set_ospf_config(None)" in p.read_text("utf-8")]
    assert left == []


def test_p1_a_change_of_ospf_version_is_no_change_of_kind() -> None:
    readme = _flat("docs/archetypes/README.md")
    assert "holds two kinds as separate objects (a DHCP pool and a relay), changing" in readme
    assert "an OSPFv2 and an OSPFv3 process" not in readme


# --- P2: Bgp, a listing and a selection ---


def test_p2_record_and_signatures() -> None:
    assert _record(BgpProcess) == [("vrf", "str | None"), ("device_id", "str | None")]
    process = BgpProcess(vrf="blue", device_id="64512")
    with pytest.raises(dataclasses.FrozenInstanceError):
        process.vrf = None  # type: ignore[misc]  # frozen is what is under test
    with pytest.raises(TypeError):
        BgpProcess("blue", None)  # type: ignore[misc]  # keyword-only
    assert _shape(Bgp.list_bgp_processes) == ([], [], "list[BgpProcess]")
    assert _shape(Bgp.get_bgp_config) == ([], [VRF], "BgpConfig | None")
    assert _shape(Bgp.set_bgp_config) == (["config"], [VRF], "None")
    assert _shape(Bgp.get_configured_bgp_router_id) == ([], [VRF], "str | None")
    assert _shape(Bgp.set_configured_bgp_router_id) == (["router_id"], [VRF], "None")
    assert "list_bgp_processes" in protocol_attrs(Bgp)


@pytest.mark.parametrize(
    ("owner", "sentence"),
    [
        (
            Bgp,
            "A device can hold a BGP process for each routing instance. This contract names one by"
            " *vrf*, in the vocabulary of ``RouteEntry.vrf``; ``None`` is the instance the driver"
            " works in by default, which its docstring names;",
        ),
        (
            Bgp,
            "Where the device holds two processes of one instance, ``list_bgp_processes`` lists"
            " both, and every read of that instance raises the no-acknowledgement error naming"
            " both by ``device_id``.",
        ),
        (
            Bgp.list_bgp_processes,
            "On a family with one process for all instances, the main table's entry is the process"
            " itself, and each instance it holds a section for is an entry of its own.",
        ),
        (Bgp.list_bgp_processes, "An empty list means the device holds no BGP process."),
        (BgpProcess, "the AS number where the device uses that. A section carries the shared"),
        (
            Bgp.get_bgp_config,
            "``None`` where the device holds no BGP process of *vrf*. Processes of other instances"
            " do not change the answer; ``list_bgp_processes`` shows them.",
        ),
        (
            Bgp.get_bgp_config,
            "The record holds the neighbours and advertised networks of *vrf* alone, on every"
            " family.",
        ),
        (
            Bgp.set_bgp_config,
            "Write *config* to the BGP process of *vrf* (idempotent); ``None`` removes that"
            " process.",
        ),
        (
            Bgp.set_bgp_config,
            "``set_bgp_config(None)`` removes the process of *vrf*, and every one where two answer"
            " to it. Where none is held it sends nothing, also when the device holds processes of"
            " other instances.",
        ),
        (
            Bgp.set_bgp_config,
            "Written where the instance holds no process, it creates the process switched off.",
        ),
        (
            BgpConfig,
            "``Bgp.get_bgp_config`` reads ``None`` where the device holds no process of the"
            " instance selected, and ``Bgp.set_bgp_config(None)`` removes one. The instance is an"
            " argument of both, not a field.",
        ),
        (Bgp.get_configured_bgp_router_id, "an instance with no BGP process reads ``None``"),
        (Bgp.set_configured_bgp_router_id, "the instance holds no BGP process"),
    ],
)
def test_p2_docstrings(owner: object, sentence: str) -> None:
    assert sentence in _doc(owner)


@pytest.mark.parametrize(
    "member", [Bgp.get_configured_bgp_router_id, Bgp.set_configured_bgp_router_id]
)
def test_p2_the_configured_router_id_takes_the_instance(member: object) -> None:
    assert (
        "*vrf* selects the process, as for ``get_bgp_config``. A family that holds no router ID"
        " for BGP in that instance reads ``None`` and refuses a value per value."
    ) in _doc(member)


# --- P3: the operational reads and the reset ---


def test_p3_signatures() -> None:
    assert _shape(Ospf.get_ospf_router_id) == ([], [VRF, VERSION], "str | None")
    assert _shape(Ospf.get_ospf_neighbors) == ([], [VRF, VERSION], "list[OspfNeighborStatus]")
    assert _shape(Bgp.get_bgp_router_id) == ([], [VRF], "str | None")
    assert _shape(Bgp.get_bgp_neighbors) == ([], [VRF], "list[BgpPeerStatus]")
    assert _shape(Bgp.get_learned_routes) == ([], [VRF], "list[RouteEntry]")
    assert _shape(BgpWhiteBox.reset_session) == (["peer"], [VRF], "None")


@pytest.mark.parametrize(
    ("member", "sentence"),
    [
        (
            Ospf.get_ospf_router_id,
            "*vrf* and *version* select the process, as for ``get_ospf_config``; ``None`` where no"
            " such process runs.",
        ),
        (Ospf.get_ospf_router_id, "also where the process fell back to the device-wide one"),
        (
            Ospf.get_ospf_neighbors,
            "Return the state of every OSPF neighbour of one process (operational read).",
        ),
        (
            Ospf.get_ospf_neighbors,
            "neighbours of other processes, and of an OSPFv3 instance for another address family,"
            " are never in the list. An empty list means the device reports no neighbour for that"
            " selection.",
        ),
        (
            Bgp.get_bgp_router_id,
            "*vrf* selects the process, as for ``get_bgp_config``; ``None`` where no such process"
            " runs.",
        ),
        (Bgp.get_bgp_router_id, "also where the process fell back to the device-wide one"),
        (
            Bgp.get_bgp_neighbors,
            "Return the operational status of every configured neighbour of one process.",
        ),
        (
            Bgp.get_bgp_neighbors,
            "neighbours of other instances are never in the list. An empty list means that no"
            " neighbour is configured in that instance.",
        ),
        (
            Bgp.get_learned_routes,
            "Return the prefixes BGP learned in one instance (operational read; same convention).",
        ),
        (
            Bgp.get_learned_routes,
            "*vrf* selects the instance, as for ``get_bgp_config``; every entry's ``vrf`` is the"
            " one asked for.",
        ),
        (
            BgpWhiteBox.reset_session,
            "Raises ``KeyError`` if *peer* is not a neighbour configured in it. A session to the"
            " same address in another instance is not reset; where the family's command would"
            " reset it too, the call is refused per value and nothing is sent.",
        ),
        (BgpWhiteBox.reset_session, "``BgpPeerStatus.uptime_seconds`` restarting confirms"),
        (BgpWhiteBox.reset_session, "back before the next poll cannot be observed there"),
        (
            RouteEntry,
            "``RoutingRead.get_routing_table`` returns every table's entries, each tagged, where"
            " the device keeps several; ``Bgp.get_learned_routes`` returns the entries of the"
            " instance the caller names.",
        ),
    ],
)
def test_p3_docstrings(member: object, sentence: str) -> None:
    assert sentence in _doc(member)


def test_p3_no_neighbour_is_left_out_for_its_version() -> None:
    assert "for now" not in _doc(Ospf.get_ospf_neighbors)


# --- P4: one process for all instances ---


@pytest.mark.parametrize(
    "sentence",
    [
        "the main table's process is the process itself, held whenever a section is, and *vrf*"
        " names that instance's section of it.",
        "A write of it leaves the neighbours and networks of every section as they are.",
        "``set_bgp_config(None)`` for the main table is refused (``NotSupportedError``) while a"
        " section is held, naming the instances, and nothing is sent",
        "The same holds for a new ``as_number`` that the family can only write by removing the"
        " process.",
        "A configuration for a section is refused (``NotSupportedError``) while no process is"
        " held, naming ``set_bgp_config`` without *vrf*, and nothing is sent",
        "``set_bgp_config(None, vrf=...)`` removes the section alone.",
        "A write with another number is refused per value, naming ``set_bgp_config`` without"
        " *vrf*.",
        "A family whose section has none reads ``True`` and refuses ``False`` per value.",
        "A configuration with no neighbour is written while a redistribution of the instance is"
        " held, which stays; while none is, it would read back ``None``, so it is refused per"
        " value.",
        "An instance with a redistribution only is listed, and reads without neighbours;",
        "a write whose list would have to hold a neighbour of a section is refused per value,"
        " naming the instances.",
        "On a family with a process of its own for each instance, none of this applies: each is"
        " written and removed alone. ``set_bgp_config(None)`` for the main table and a new"
        " ``as_number`` are sent also while another instance holds a process. Where the family's"
        " documentation says that the command reaches further, the driver's docstring states it.",
        # the member's general sentence on removals admits the exception
        "or, for the main table, while a section is held (*One process for all instances*, below)",
    ],
)
def test_p4_docstring(sentence: str) -> None:
    assert sentence in _doc(Bgp.set_bgp_config)


def test_p4_a_process_per_instance_is_never_refused_for_the_others() -> None:
    doc = _doc(Bgp.set_bgp_config)
    paragraph = doc.partition("On a family with a process of its own for each instance,")[2]
    paragraph = paragraph.partition("A write rejected at any step")[0]
    assert paragraph
    # the one refusal left is of a number the device cannot hold, never of a removal's reach
    assert (
        "Where the device holds one AS number for all its processes, a number"
        " other than theirs would not read back and is refused per value, naming the instance"
        " that holds theirs and the way out: write their"
        " number, or remove the processes of the other instances first"
        " (``set_bgp_config(None, vrf=...)``)."
    ) in paragraph
    assert paragraph.count("refused") == 1
    for text in (doc, _flat("CHANGELOG.md").partition("## [0.13.0]")[0]):
        assert "pages do not establish that removing the main table's process" not in text
        assert "pages do not establish that the others stay" not in text


def test_p4_the_records_name_the_one_as_number_of_a_device() -> None:
    unreleased = _flat("CHANGELOG.md").partition("## [0.13.0]")[0]
    assert (
        "each is written and removed alone, the main table's too; where the device holds one AS"
        " number for all of them, a number other than theirs is refused per value"
    ) in unreleased
    assert "where the device holds one AS number for all its processes, write theirs" in unreleased
    design = _flat("docs/architecture/bgp-protocol-design.md")
    assert "whatever the others hold" not in design
    assert "One refusal remains: where the device holds one AS number for all" in design


def test_p4_the_driver_rules_name_the_exceptions() -> None:
    # No count: another exception is one more ordinal in the rule, and nothing else.
    readme = _flat("docs/archetypes/README.md")
    assert '"Shared-object scope" names the only exceptions.' in readme
    assert "*The only exceptions, which stay refused.* First, a slot" in readme
    for count in ("two", "three", "four"):
        assert f"{count} exceptions" not in readme.lower()
    third = readme.partition("Third, one routing process that serves several instances or")[2]
    rule = third.partition("- **Asynchronous read.**")[0]
    for case in (
        "`Bgp.set_bgp_config` (*One process for all instances*)",
        "the removal of the process, and a new AS number the family can only write by removing it,"
        " while the section of an instance is held",
        "a main-table write whose whole neighbour list would have to hold a neighbour of a section",
        "a section written while no process is held",
        "a section's write with another AS number",
        "`Ospf.set_ospf_config`",
        "a write or a removal that the family could only send by removing the part for another"
        " address family",
    ):
        assert case in rule, case
    assert "a process of its own for each instance" not in rule
    assert "with no address family" not in rule  # such a process is filled, not refused


# --- P5: the device-wide router ID has one writer ---


def test_p5_signatures() -> None:
    assert _shape(Bgp.get_device_router_id) == ([], [VRF], "str | None")
    assert _shape(Bgp.set_device_router_id) == (["router_id"], [VRF], "None")
    assert "set_device_router_id" in protocol_attrs(Bgp)


@pytest.mark.parametrize(
    ("member", "sentence"),
    [
        (
            Bgp.get_device_router_id,
            "Return the router ID configured for *vrf* outside any one protocol; ``None`` where"
            " none is configured.",
        ),
        (
            Bgp.get_device_router_id,
            "A name is refused per value where the family holds one such setting for the whole"
            " device, or where no cited page shows one per instance.",
        ),
        (Bgp.get_device_router_id, "so this member is where the fallback is read"),
        (
            Bgp.set_device_router_id,
            "Write the router ID configured for *vrf* outside any one protocol; ``None`` removes"
            " the configured one.",
        ),
        (
            Bgp.set_device_router_id,
            "The only member of this contract that writes this setting.",
        ),
        (Bgp.set_device_router_id, "The write needs no BGP or OSPF process."),
        (Bgp.set_device_router_id, "the driver resets nothing"),
        (Bgp.set_device_router_id, "Where none is configured, ``None`` sends nothing."),
        (
            Bgp.set_device_router_id,
            "An address that is not an IPv4 dotted quad is malformed (``ValueError``).",
        ),
        (
            Bgp.set_device_router_id,
            "A write rejected at any step raises naming the step; the driver puts nothing back.",
        ),
        (
            Ospf.set_ospf_config,
            "A router ID configured outside the process (``Bgp.get_device_router_id``) stays.",
        ),
        (
            Ospf.set_ospf_config,
            "On a family whose OSPF holds no router ID of its own, any other value is refused per"
            " value, naming ``Bgp.set_device_router_id``.",
        ),
        (
            OspfConfig,
            "On a family whose OSPF holds no router ID of its own, the field reads none configured"
            ' (``""`` until the announced retype) and any other value is refused per value,'
            " naming ``Bgp.set_device_router_id``.",
        ),
        (
            BgpConfig,
            "The router ID configured outside any protocol is read and written by"
            " ``Bgp.get_device_router_id`` and ``Bgp.set_device_router_id``.",
        ),
        (
            Bgp.set_bgp_config,
            "a router ID configured outside the process (``get_device_router_id``) stays",
        ),
        (
            Bgp.get_configured_bgp_router_id,
            "On a family whose BGP holds no router ID of its own, the read is ``None``.",
        ),
        (
            Bgp.set_configured_bgp_router_id,
            "On a family whose BGP holds no router ID of its own, a value is refused per value,"
            " naming ``set_device_router_id``, and ``None`` sends nothing.",
        ),
    ],
)
def test_p5_docstrings(member: object, sentence: str) -> None:
    assert sentence in _doc(member)


def test_p5_no_text_leaves_the_setting_two_writers() -> None:
    for module in (ospf_module, bgp_module):
        text = " ".join(inspect.getsource(module).split())
        assert "BGP and OSPF read one" not in text
        assert "the shared router ID" not in text
    assert "the only one there is" not in _doc(OspfConfig)


# --- The interim this change ends, and what stays of it ---


@pytest.mark.parametrize("member", [Ospf.get_ospf_config, Bgp.get_bgp_config])
def test_no_configuration_read_leaves_a_process_out(member: object) -> None:
    doc = _doc(member)
    assert "beside the one read" not in doc
    assert "holds only such a process" not in doc
    # A held process of the key the driver cannot read is never None, nor silently kept.
    assert (
        "Where the device holds a process of the selection in a form the driver cannot read,"
        in (doc)
    )
    assert "the read raises the no-acknowledgement error naming it, never returning ``None``" in doc
    assert "removes it or fails naming it, never returning as if none were held" in doc


@pytest.mark.parametrize("member", [Ospf.list_ospf_processes, Bgp.list_bgp_processes])
def test_the_listing_says_what_it_may_leave_out(member: object) -> None:
    doc = _doc(member)
    assert "objects that a read leaves out on some families" in doc
    assert "a process of another virtual device or logical system, which no *vrf* names" in doc
    assert "is left out of this read, for now" in doc
    assert "the driver is not bound to" not in doc  # GAPS.md counts no such family any more
    assert (
        "Where the list would be empty and the management interface shows a process left out, the"
        " read raises the no-acknowledgement error naming it; where the interface does not show"
        " it, an empty list does not rule one out."
    ) in doc


def test_gaps_entries() -> None:
    gaps = _flat("packages/testprotocols/GAPS.md")
    assert "a process or neighbour beside the one read" not in gaps
    assert "`Ospf.list_ospf_processes` and `Bgp.list_bgp_processes`" in gaps
    assert '"OSPF runs with router ID X"' in gaps
    assert (
        "an archetype that composes `Ospf` without `Bgp`, with a reviewed family whose OSPF falls"
        " back to the device-wide setting and a test that needs to write it there, brings the home"
        " of the pair back for review"
    ) in gaps
    splits = _flat("packages/testprotocols/SPLITS.md")
    assert "## 2026-12-26 — the instance selection on `Ospf` and `Bgp`" in splits
    assert "## 2026-12-26 — the write of the device-wide router ID moved" in splits
    selection = splits.partition("— the instance selection on `Ospf` and `Bgp`")[2]
    selection = selection.partition("## 2026-12-26")[0]
    assert "no released call breaks" not in selection
    assert "no released signature breaks" in selection
    assert "*Consumer action*" in selection


# --- Fix round 1 of the review: one reading per state, and the sentences no test held ---


@pytest.mark.parametrize(
    "member",
    [Ospf.get_ospf_config, Ospf.set_ospf_config, Bgp.get_bgp_config, Bgp.set_bgp_config],
)
def test_the_configuration_members_state_their_reach(member: object) -> None:
    assert (
        "The answer is for the selected instance of the virtual device the driver manages: a"
        " process of another virtual device or logical system is neither reported nor removed, and"
        " where the management interface does not show it the driver cannot name it, so neither"
        " ``None`` nor a removal that returns rules one out."
    ) in _doc(member)


@pytest.mark.parametrize("record", ["packages/testprotocols/GAPS.md", "CHANGELOG.md"])
def test_the_records_state_the_same_reach(record: str) -> None:
    assert (
        "answer for the selected instance of the virtual device the driver manages: a process of"
        " another virtual device or logical system is neither reported nor removed, and where the"
        " management interface does not show it the driver cannot name it, so neither `None` nor a"
        " removal that returns rules one out"
    ) in _flat(record)


def test_gaps_the_router_id_is_no_open_pair() -> None:
    gaps = _flat("packages/testprotocols/GAPS.md")
    assert "outbound pairs and the configured BGP router ID pair are new in 0.14.0" not in gaps
    assert "`set_bgp_config` and `set_vpn_config` are released" in gaps


def test_changelog_names_the_calls_that_now_raise_or_refuse() -> None:
    unreleased = _flat("CHANGELOG.md").partition("## [0.13.0]")[0]
    for case in (
        "where the device holds two processes of one key, the configuration, neighbour and route"
        " calls raise the no-acknowledgement error naming both",
        "a new `as_number` or a changed neighbour list is refused where the family could only send"
        " it over the section of an instance",
        "an OSPFv3 write is refused where it could only be sent by removing the part for another"
        " address family",
        "an OSPFv3 process with no address family (`OspfAddressFamily.NONE` in the listing) is"
        " filled by an OSPFv3 configuration",
    ):
        assert case in unreleased, case


@pytest.mark.parametrize(
    ("owner", "sentence"),
    [
        # new with the fix round
        (
            Bgp.get_configured_bgp_router_id,
            "The section of an instance in a shared process that holds no router ID of its own"
            " reads ``None``, also where it inherits the process's.",
        ),
        (
            Bgp.set_bgp_config,
            "A configuration for an instance no process holds a section for, while the device holds"
            " two processes that could take it, raises the no-acknowledgement error naming both,"
            " and nothing is sent.",
        ),
        (
            Ospf.list_ospf_processes,
            "On a family whose OSPFv3 process holds a block for each address family, a process with"
            " no block is one entry, with ``NONE``.",
        ),
        (
            Ospf.list_ospf_processes,
            "An OSPFv3 entry whose ``address_family`` is neither ``IPV6_UNICAST`` nor ``NONE`` is"
            " held, and no other member reaches it; one with ``NONE`` may be filled by a"
            " configuration for ``V3``, and ``set_ospf_config`` says where.",
        ),
        # accepted text no test held
        (
            Bgp,
            'it has no other name here (``docs/archetypes/README.md``, "One meaning of ``vrf``").'
            " The empty string is"
            " malformed (``ValueError``). An instance the device does not hold raises"
            " ``KeyError``, from the driver's own read before any write; no member creates one.",
        ),
        (
            Bgp.set_bgp_config,
            "A configuration for an instance two held processes answer to raises the"
            " no-acknowledgement error, naming both, and nothing is sent.",
        ),
        (
            Ospf.set_ospf_config,
            "Where one device process serves several instances or address families, only the part"
            " selected is removed.",
        ),
        (
            Bgp.set_bgp_config,
            "A stop of the whole process is read on the main table's record, not on the section's.",
        ),
        (
            Bgp.set_bgp_config,
            "the section is the neighbours and redistributions of that instance: it is held while"
            " there is one of either, and ``None`` removes both.",
        ),
        (
            Ospf.set_ospf_config,
            "A new process gets the family's usual process number where that is free, and otherwise"
            " the lowest free one; the driver's docstring states it.",
        ),
        (
            Ospf.get_ospf_config,
            "Processes of other instances, of the other version and of another OSPFv3 address"
            " family do not change the answer;",
        ),
        (Bgp.set_bgp_config, "Its ``as_number`` and ``enabled`` are the process's."),
        (
            Bgp.set_bgp_config,
            "A field the section has no setting for reads empty, and a value for it is refused per"
            " value.",
        ),
        (
            Bgp.get_bgp_config,
            "the main table's record therefore reports none that a section holds.",
        ),
        (
            Bgp.set_device_router_id,
            "A family that refuses ``get_device_router_id`` refuses this member too;",
        ),
        (BgpWhiteBox.reset_session, "*vrf* selects the process, as for ``get_bgp_config``."),
        (
            Ospf.list_ospf_processes,
            "On a family whose OSPFv3 has no address family setting, every OSPFv3 entry is"
            " ``IPV6_UNICAST``.",
        ),
    ],
)
def test_fix_round_1_sentences(owner: object, sentence: str) -> None:
    assert sentence in _doc(owner)
