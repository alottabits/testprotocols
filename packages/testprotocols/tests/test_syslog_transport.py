"""Pins of the change ``docs/proposals/2026-12-25-syslog-transport.md``.

The texts each item gives a docstring, the ones it replaces, and the shape of what it adds, P1 to
P3; then the documents and registers that repeat them. The transport nobody states
(``SyslogTransport.UNSTATED``) is the maintainer's decision of 2026-12-27, in the proposal's
"Design delta (2026-12-27)".
"""

from __future__ import annotations

import dataclasses
import importlib
import inspect
from enum import StrEnum
from pathlib import Path

import pytest
from testprotocols import models
from testprotocols.models.syslog import SyslogRole, SyslogServer, SyslogTransport
from testprotocols.ntp_config import NtpConfig
from testprotocols.syslog_config import SyslogConfig

ROOT = Path(__file__).resolve().parents[3]


def _flat(relative: str) -> str:
    return " ".join((ROOT / relative).read_text(encoding="utf-8").split())


def _doc(module: str, qualname: str) -> str:
    obj: object = importlib.import_module(f"testprotocols.{module}")
    for part in qualname.split(".") if qualname else ():
        obj = getattr(obj, part)
    return " ".join((inspect.getdoc(obj) or "").split())


#: item, module, object, a text its docstring states.
GAINED: list[tuple[str, str, str, str]] = [
    (
        "P1",
        "models.syslog",
        "SyslogServer",
        "A destination is identified by *host*, *port*, *transport* and *vrf* together (the host "
        "an address by value or a name without regard to case; ``docs/archetypes/README.md``, "
        '"Matched by key"): one host on two ports, over two transports or in two routing '
        "instances is two destinations. A family that identifies a destination by less refuses the "
        "second one per value. The same four twice in a request is a caller error "
        "(``ValueError``), naming them, whatever the other fields say; another value of a field "
        "outside the key on a held destination edits that entry.",
    ),
    (
        "P1",
        "models.syslog",
        "SyslogServer",
        "*port* is 514 where the caller states none, whatever *transport* is: a caller who asks "
        "for another transport than UDP states the port. A read reports the port the device uses: "
        "an entry that prints none reads the default the family documents for its transport, and "
        "where the family documents none the read raises the no-acknowledgement error, naming the "
        "entry.",
    ),
    (
        "P1",
        "models.syslog",
        "SyslogServer",
        "*transport* is how the messages travel. A transport the family has no form for is refused "
        "per value. A family with no transport setting, and an entry that prints none, read the "
        "transport the family's documents state; where they state none either, the read reports "
        "``UNSTATED`` and does not raise for it. A word the driver does not recognise makes the "
        "read raise the no-acknowledgement error, naming the entry. ``BEEP`` is syslog over BEEP "
        '(RFC 3195), also where the family calls it "legacy reliable"; whether that session is '
        "encrypted is not reported, and a driver that can hold it says so.",
    ),
    (
        "P1",
        "models.syslog",
        "SyslogServer",
        "``UNSTATED`` is part of the key, as every transport is. On a write it asks for the "
        "destination without choosing a transport. It is taken, and the destination sent, where "
        "the family's setting, or the form of it the destination takes, names no transport and no "
        "document states one; a transport that form cannot name is refused there per value, the "
        "message naming ``UNSTATED``, since it could not read back. Elsewhere a new destination "
        "with ``UNSTATED`` is refused per value. A held destination that reads ``UNSTATED`` and is "
        "asked for by the same key is kept, on every family. Where the family's form has a field "
        "for the transport and lets it be left out, the device may fill one in: the read then "
        "reports that transport, which is another key, and the driver's docstring states what is "
        "known of its family.",
    ),
    (
        "P1",
        "models.syslog",
        "SyslogServer",
        "With ``UNSTATED`` that default is the one the documents give an entry that names no "
        "transport.",
    ),
    (
        "P1",
        "models.syslog",
        "SyslogTransport",
        "``UNSTATED`` names no transport: neither the device nor its documentation says how the "
        "messages travel.",
    ),
    (
        "P1",
        "models.syslog",
        "SyslogServer",
        "*vrf* is the routing instance the destination is reached in; ``None`` means the device's "
        "main table. The main table has no name in this contract: a driver refuses the family's "
        "own name for it per value, the message pointing to ``None``, and a read reports it as "
        "``None``. A family with no form for a routing instance refuses a *vrf* per value. A *vrf* "
        "that is well-formed but that the device does not hold raises ``KeyError`` before anything "
        "is sent.",
    ),
    (
        "P1",
        "syslog_config",
        "SyslogConfig.get_syslog_servers",
        "Every destination the device holds is reported, whatever its transport, one switched off "
        "with ``enabled=False`` and one in a routing instance with its *vrf*. One case is left out "
        "by design: where the family holds its destinations per part of its network, and its "
        "documents do not establish that such a part is a routing instance, the read reports the "
        "destinations of the one part the driver manages. The driver's docstring names that part "
        "and says that the others are not reported.",
    ),
    (
        "P1",
        "syslog_config",
        "SyslogConfig.set_syslog_servers",
        "a destination of a part of the network that ``get_syslog_servers`` leaves out by design "
        "is left as held",
    ),
    (
        "P1",
        "syslog_config",
        "SyslogConfig.set_syslog_servers",
        "A destination the write keeps, keeps the settings the record has no field for: its "
        "facility, severity, source and message format. A new destination takes the family's "
        "default for each; where the family's form requires a value, or its default message format "
        "is not a syslog format, the driver sends a value, a syslog format for the latter, and its "
        "docstring states which. The write does not touch such a setting where the family holds it "
        "once for the device.",
    ),
    (
        "P1",
        "syslog_config",
        "SyslogConfig.set_syslog_servers",
        "Where the family's removal names less than the key, and would also take a destination the "
        "request keeps, the request is refused per value, naming both. A request that leaves both "
        "out is sent. Writing the list without both, and then with the one to keep, is the way "
        "out.",
    ),
    (
        "P2",
        "models.syslog",
        "SyslogServer",
        "*tls_profile* is the device's own name of the object that decides how the server of a "
        "``TLS`` destination is verified (a TLS profile, an SSL policy, a trustpoint, a CA "
        "certificate); ``None`` means the entry names none. The object must exist: a name the "
        "device does not hold raises ``KeyError`` before anything is sent, and no member of this "
        "capability creates it. With another *transport* than ``TLS`` it is a ``ValueError``. A "
        "family whose TLS form requires a name refuses ``None`` with ``TLS`` for a new destination "
        "per value; a family whose TLS form takes none refuses a name per value. A family whose "
        "TLS form takes a name or a port, not both, refuses a name with another *port* than its "
        "documented default per value. A held ``TLS`` destination that names no object reads "
        "``None`` and is kept when "
        "it is written back so, also on a family that requires a name. A certificate the device "
        "presents for itself is not this field: the driver's docstring names it, and a write that "
        "keeps the destination keeps it. Where an entry names an object and the family's "
        "documents do not establish whether it verifies the server, the read raises the "
        "no-acknowledgement error, naming the entry.",
    ),
    (
        "P3",
        "syslog_config",
        "SyslogConfig.get_syslog_enabled",
        "Return whether syslog's own switch is on: the one switch above all the destinations "
        "``get_syslog_servers`` reports.",
    ),
    (
        "P3",
        "syslog_config",
        "SyslogConfig.get_syslog_enabled",
        "``True``, ``False``, or ``None`` where the family has no such switch. Three cases: where "
        "the family holds the switch, the read returns its state; where the family's cited pages "
        "establish that it has no such switch, the read returns ``None`` and the write refuses; "
        "where the cited pages neither show the switch nor establish its absence, both members "
        "raise ``NotSupportedError``. The switch of one destination is ``SyslogServer.enabled``, "
        "never this one, also on a family that holds a single destination.",
    ),
    (
        "P3",
        "syslog_config",
        "SyslogConfig.set_syslog_enabled",
        "Write syslog's own switch; the member writes the switch only. Where the switch also "
        "governs other logging of the device (a local buffer, local files, traps), the write is "
        "sent all the same, and the driver's docstring states what else it reaches.",
    ),
    (
        "P3",
        "syslog_config",
        "SyslogConfig.set_syslog_enabled",
        "Raises ``NotSupportedError`` where the family has no such switch, and where the cited "
        "pages neither show the switch nor establish its absence (``get_syslog_enabled``).",
    ),
    (
        "P3",
        "syslog_config",
        "SyslogConfig.set_syslog_enabled",
        "A write rejected at any step raises naming the step; the driver puts nothing back. The "
        "state is then the as-found switch where the family commits atomically, otherwise the "
        "steps applied before the rejection.",
    ),
    (
        "P3",
        "syslog_config",
        "SyslogConfig.set_syslog_servers",
        "The write does not touch syslog's own switch (``set_syslog_enabled``).",
    ),
    (
        "P3",
        "syslog_config",
        "",
        "In scope: read/replace the syslog-server list, and syslog's own switch.",
    ),
]

#: The same, for a text the change replaced.
GONE: list[tuple[str, str, str, str]] = [
    (
        "P1",
        "models.syslog",
        "SyslogServer",
        "where they state none, the read raises the no-acknowledgement error",
    ),
    (
        "P1",
        "models.syslog",
        "SyslogServer",
        "A destination is identified by *host* and *port* (",
    ),
    (
        "P1",
        "models.syslog",
        "SyslogServer",
        "one host on two ports is two destinations, and a family",
    ),
    (
        "P1",
        "syslog_config",
        "SyslogConfig.set_syslog_servers",
        "one of another routing instance, which the record cannot name",
    ),
    (
        "P1",
        "syslog_config",
        "SyslogConfig.get_syslog_servers",
        "Every destination the device holds is reported, one switched off",
    ),
    (
        "P3",
        "syslog_config",
        "",
        "read/replace the syslog-server list.",
    ),
]


@pytest.mark.parametrize(("item", "module", "qualname", "text"), GAINED)
def test_the_docstring_states_the_text(item: str, module: str, qualname: str, text: str) -> None:
    assert text in _doc(module, qualname), item


@pytest.mark.parametrize(("item", "module", "qualname", "text"), GONE)
def test_the_docstring_no_longer_states(item: str, module: str, qualname: str, text: str) -> None:
    assert text not in _doc(module, qualname), item


def test_what_stays_in_the_docstrings() -> None:
    ntp = _doc("ntp_config", "NtpConfig.set_ntp_servers")
    assert "or one of another routing instance, which the record cannot name" in ntp
    get = _doc("syslog_config", "SyslogConfig.get_syslog_servers")
    assert "cannot be stated by the record and is not reported." in get
    put = _doc("syslog_config", "SyslogConfig.set_syslog_servers")
    assert "a server that is not the caller's configuration (one learnt from DHCP)" in put


# --- P1, P2: the record ---


def test_p1_transports() -> None:
    assert issubclass(SyslogTransport, StrEnum)
    # No UNKNOWN: a word the driver does not recognise makes the read raise.
    assert [(m.name, m.value) for m in SyslogTransport] == [
        ("UDP", "udp"),
        ("TCP", "tcp"),
        ("TLS", "tls"),
        ("BEEP", "beep"),
        ("UNSTATED", "unstated"),
    ]
    assert models.SyslogTransport is SyslogTransport
    assert "SyslogTransport" in models.__all__


def test_p1_p2_fields() -> None:
    fields = [(f.name, f.type, f.kw_only) for f in dataclasses.fields(SyslogServer)]
    assert fields == [
        ("host", "str", False),
        ("port", "int", False),
        ("roles", "list[SyslogRole]", False),
        ("enabled", "bool", True),
        ("transport", "SyslogTransport", True),
        ("vrf", "str | None", True),
        ("tls_profile", "str | None", True),
    ]


def test_p1_p2_a_released_construction_asks_for_udp_in_the_main_table() -> None:
    server = SyslogServer("192.0.2.1", 514, [SyslogRole.EVENT_LOG])
    assert server.transport is SyslogTransport.UDP
    assert server.vrf is None
    assert server.tls_profile is None
    assert server.enabled is True


@pytest.mark.parametrize("transport", list(SyslogTransport))
def test_p1_the_port_default_does_not_move_with_the_transport(transport: SyslogTransport) -> None:
    assert SyslogServer("192.0.2.1", transport=transport).port == 514


def test_p1_p2_the_new_fields_are_keyword_only() -> None:
    with pytest.raises(TypeError):
        SyslogServer("192.0.2.1", 514, [], True, SyslogTransport.TLS)  # type: ignore[misc]


def test_p1_p2_one_host_held_twice_is_two_records() -> None:
    clear = SyslogServer("192.0.2.1", 514)
    tls = SyslogServer("192.0.2.1", 6514, transport=SyslogTransport.TLS, tls_profile="collector")
    blue = dataclasses.replace(clear, vrf="blue")
    assert clear != dataclasses.replace(clear, transport=SyslogTransport.TCP)
    assert clear != blue
    assert clear != dataclasses.replace(clear, transport=SyslogTransport.UNSTATED)
    assert dataclasses.replace(tls, roles=[SyslogRole.SECURITY]).tls_profile == "collector"
    # Rebuilt from host and port alone, the destination is sent in clear: "Release and migration".
    assert SyslogServer(tls.host, tls.port).transport is SyslogTransport.UDP


# --- P3: the switch pair ---


def test_p3_signatures() -> None:
    read = inspect.signature(SyslogConfig.get_syslog_enabled)
    assert list(read.parameters) == ["self"]
    assert read.return_annotation == "bool | None"
    write = inspect.signature(SyslogConfig.set_syslog_enabled)
    assert [(p.name, p.annotation) for p in write.parameters.values()][1:] == [("enabled", "bool")]
    assert write.parameters["enabled"].default is inspect.Parameter.empty
    assert write.return_annotation == "None"
    assert read == inspect.signature(NtpConfig.get_ntp_enabled)
    assert write == inspect.signature(NtpConfig.set_ntp_enabled)


class _Released:
    def set_syslog_servers(self, servers: list[SyslogServer]) -> None: ...

    def get_syslog_servers(self) -> list[SyslogServer]:
        return []


class _Updated(_Released):
    def get_syslog_enabled(self) -> bool | None:
        return None

    def set_syslog_enabled(self, enabled: bool) -> None: ...


def test_p3_a_driver_without_the_pair_is_no_syslog_config() -> None:
    assert not isinstance(_Released(), SyslogConfig)
    assert isinstance(_Updated(), SyslogConfig)


# --- The documents and registers that repeat the texts ---


@pytest.mark.parametrize(
    ("path", "texts"),
    [
        (
            "docs/archetypes/README.md",
            (
                "`SyslogConfig.get_syslog_enabled`), only a complete command reference",
                "(an NTP server of another routing instance; a syslog destination of a part of"
                " the network that no document establishes as a routing instance)",
                "takes the device's own default for every parameter the read does not report (or"
                " the value its docstring states",
            ),
        ),
        (
            "docs/architecture/l2-switch-protocol-design.md",
            ("**2026-12-27 — syslog: the four-part key, the TLS object, the switch.**",),
        ),
        (
            "docs/architecture/sdwan-appliance-protocol-design.md",
            ("**2026-12-27 — syslog: the four-part key, the TLS object, the switch.**",),
        ),
        (
            "docs/architecture/managed-router-protocol-design.md",
            (
                "| M122 | protocol extension | `testprotocols:SyslogConfig.get_syslog_enabled`",
                "and 7 write a *vrf*, the other 1 refusing it per value",
            ),
        ),
        (
            "docs/architecture/cpe-gateway-protocol-design.md",
            (
                "| `SyslogConfig.set_syslog_servers` (delta of 2026-12-27) |",
                "| `SyslogConfig.set_syslog_enabled` (delta of 2026-12-27) |",
                "one step per server deleted, added or changed",
                "Column 5 writes a *vrf*",
            ),
        ),
        (
            "docs/architecture/precise-types-design.md",
            (
                "`ProbeSpan.UNSTATED`, `UptimeStart.UNSTATED`, `OspfAddressFamily.UNSTATED` "
                "(2026-12-26), `SyslogTransport.UNSTATED` (2026-12-27).",
                "A third exception to rule 2, by the maintainer's decision of 2026-12-27: "
                "`SyslogTransport`",
            ),
        ),
        (
            "docs/proposals/2026-12-25-syslog-transport.md",
            (
                "**P1, a transport nobody states: `SyslogTransport.UNSTATED`, the maintainer's",
                "whether the device keeps a destination that is sent without its transport",
            ),
        ),
        (
            "packages/testprotocols/GAPS.md",
            ("2026-12-27 — `SyslogConfig`: syslog's own switch, a per-method unsupported case",),
        ),
    ],
)
def test_the_documents_state_the_change(path: str, texts: tuple[str, ...]) -> None:
    flat = _flat(path)
    for text in texts:
        assert text in flat, text


def test_the_replaced_register_texts_are_gone() -> None:
    assert "a device-wide logging switch (1 router family" not in _flat(
        "packages/testprotocols/GAPS.md"
    )
    assert "(a server of another routing instance)" not in _flat("docs/archetypes/README.md")
