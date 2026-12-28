"""Data models for syslog destinations: the record ``SyslogConfig`` takes and returns, and
its role and transport vocabularies.

Every archetype set that composes ``SyslogConfig`` uses these records, so they live in
their own module; ``testprotocols.models.sdwan_appliance``, where ``SyslogServer`` and
``SyslogRole`` were first defined, re-exports those two unchanged (``SPLITS.md``).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum


class SyslogRole(StrEnum):
    """Category of log a syslog destination receives."""

    EVENT_LOG = "event_log"
    FLOWS = "flows"
    SECURITY = "security"
    URLS = "urls"


class SyslogTransport(StrEnum):
    """How messages travel to a syslog destination.

    ``UNSTATED`` names no transport: neither the device nor its documentation says how the
    messages travel. ``SyslogServer`` states when a read reports it and a write takes it.
    """

    UDP = "udp"  # one datagram per message, not encrypted
    TCP = "tcp"  # a TCP stream, not encrypted
    TLS = "tls"  # a TCP stream, encrypted with TLS
    BEEP = "beep"  # RFC 3195, syslog over BEEP
    UNSTATED = "unstated"  # neither the device nor its documentation says


@dataclass
class SyslogServer:
    """A syslog destination and the log roles it receives.

    An empty *roles* list means the destination receives every message of the roles the
    family can map (all messages on a family with no selection per destination); a family
    whose mappable roles do not cover every message it sends states the loss in its driver. A
    family that selects messages per role writes every role it can map for an empty list,
    reads those roles back, and refuses, per value, a role it cannot map
    (``docs/archetypes/README.md``, "Per-value refusal"). A family with no selection per
    destination accepts any roles and sends each destination what the device sends; on a
    read it reports the roles whose messages it sends, at least ``SyslogRole.EVENT_LOG``,
    never an empty list.

    A family whose plane holds no port setting refuses a *port* other than the one it sends to per
    value (``docs/archetypes/README.md``, "Per-value refusal").

    *port* is 514 where the caller states none, whatever *transport* is: a caller who asks for
    another transport than UDP states the port. A read reports the port the device uses: an entry
    that prints none reads the default the family documents for its transport, and where the family
    documents none the read raises the no-acknowledgement error, naming the entry. With
    ``UNSTATED`` that default is the one the documents give an entry that names no transport.

    *transport* is how the messages travel. A transport the family has no form for is refused per
    value. A family with no transport setting, and an entry that prints none, read the transport the
    family's documents state; where they state none either, the read reports ``UNSTATED`` and does
    not raise for it. A word the driver does not recognise makes the read raise the
    no-acknowledgement error, naming the entry. ``BEEP`` is syslog over BEEP (RFC 3195), also where
    the family calls it "legacy reliable"; whether that session is encrypted is not reported, and a
    driver that can hold it says so.

    ``UNSTATED`` is part of the key, as every transport is. On a write it asks for the destination
    without choosing a transport. It is taken, and the destination sent, where the family's setting,
    or the form of it the destination takes, names no transport and no document states one; a
    transport that form cannot name is refused there per value, the message naming ``UNSTATED``,
    since it could not read back. Elsewhere a new destination with ``UNSTATED`` is refused per
    value. A held destination that reads ``UNSTATED`` and is asked for by the same key is kept, on
    every family. Where the family's form has a field for the transport and lets it be left out, the
    device may fill one in: the read then reports that transport, which is another key, and the
    driver's docstring states what is known of its family.

    *vrf* is the routing instance the destination is reached in; ``None`` means the device's main
    table. The main table has no name in this contract: a driver refuses the family's own name for
    it per value, the message pointing to ``None``, and a read reports it as ``None``. A family with
    no form for a routing instance refuses a *vrf* per value. A *vrf* that is well-formed but that
    the device does not hold raises ``KeyError`` before anything is sent.

    *tls_profile* is the device's own name of the object that decides how the server of a ``TLS``
    destination is verified (a TLS profile, an SSL policy, a trustpoint, a CA certificate); ``None``
    means the entry names none. The object must exist: a name the device does not hold raises
    ``KeyError`` before anything is sent, and no member of this capability creates it. With another
    *transport* than ``TLS`` it is a ``ValueError``. A family whose TLS form requires a name refuses
    ``None`` with ``TLS`` for a new destination per value; a family whose TLS form takes none
    refuses a name per value. A
    family whose TLS form takes a name or a port, not both, refuses a name with another *port* than
    its documented default per value. A held ``TLS`` destination that names no object reads
    ``None`` and is kept when it is written back so, also on a family that requires a name. A
    certificate the device presents for itself is not this field: the driver's docstring names it,
    and a write that keeps the destination keeps it. Where an entry names an object and the
    family's documents do not establish whether it verifies the server, the read raises the
    no-acknowledgement error, naming the entry.

    A destination is identified by *host*, *port*, *transport* and *vrf* together (the host an
    address by value or a name without regard to case; ``docs/archetypes/README.md``, "Matched by
    key"): one host on two ports, over two transports or in two routing instances is two
    destinations. A family that identifies a destination by less refuses the second one per value.
    The same four twice in a request is a caller error (``ValueError``), naming them, whatever the
    other fields say; another value of a field outside the key on a held destination edits that
    entry.

    ``enabled`` is the destination's administrative state. ``False`` means the device holds the
    destination in its configuration switched off; ``True`` otherwise, also on a family whose
    destination has no such switch. A family that cannot switch a destination off refuses
    ``False`` per value. A destination slot switched off that holds a host is a destination with
    ``enabled=False``; a slot that holds no host is none.
    """

    host: str
    port: int = 514
    roles: list[SyslogRole] = field(default_factory=list[SyslogRole])
    enabled: bool = field(default=True, kw_only=True)  # the destination's own state
    transport: SyslogTransport = field(default=SyslogTransport.UDP, kw_only=True)
    vrf: str | None = field(default=None, kw_only=True)  # the routing instance; None = main table
    tls_profile: str | None = field(default=None, kw_only=True)  # the device's TLS object; TLS only
