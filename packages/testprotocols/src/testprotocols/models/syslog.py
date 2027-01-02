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
    NONE = "none"  # no role in full; stands alone (``SyslogServer``)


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
    (``docs/archetypes/README.md``, "Per-value refusal"). A family that can select per destination
    in another form refuses such a role too. Only a family with no selection per destination accepts
    any roles but ``SyslogRole.NONE`` and sends each destination what the device sends; on a read it
    reports the roles whose messages it sends, at least ``SyslogRole.EVENT_LOG``,
    never an empty list.

    A role is listed only where the destination receives all of its messages. A lowest severity does
    not count against it: the role is listed, and the driver's docstring names the limit.
    *other_messages* names, sorted and in the device's own words, the messages the destination
    receives beside those roles, a part of a role among them; the driver's docstring says which role
    such a word belongs to. ``()`` means that there are none. ``SyslogRole.NONE`` means that the
    destination receives no role in full: with *other_messages* it receives those alone, with ``()``
    nothing. It stands alone, and never means "switched off" (*enabled*).

    On a write the destination receives what the record says and nothing else: a held one asked for
    with the same words keeps them, and one asked for without them loses them. A word is written
    where the family's form can state it, so that a removed destination can be put back; any other
    word that the held destination does not carry is refused per value. ``NONE`` beside another role
    is a ``ValueError``. A family with no selection per destination refuses ``NONE`` and any word
    per value, and a family that cannot hold a destination without a selection refuses a request
    for one.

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

    *vrf* is the routing instance the destination is reached in, by the rules of
    ``docs/archetypes/README.md``, "One meaning of `vrf`". ``None`` is the same instance as for
    routes and BGP. A family with no form for one refuses a *vrf* per value; where one list holds
    for every instance of the device, the message says so.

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

    *source* and *source_interface* are by the rules of ``NtpServer``, for the messages to this
    destination.

    *facility* is the facility number (RFC 5424, 0 to 23) that the destination's entry puts on every
    message it sends. It selects nothing: which messages go is *roles* and *other_messages*. A
    number, since vendors give one name to different numbers; a number outside the range is a
    ``ValueError``, and one the family has no word for is refused per value. Whether it is in use is
    not reported.

    The number of a word is the one the family's documentation gives, or the one RFC 5424 gives
    where the word is that RFC's own (``local0`` to ``local7``); the driver lists each word with its
    source. A held word that neither settles makes the read raise the no-acknowledgement error,
    naming the entry and the word; its number in a request is refused per value.

    ``None``: the entry, as the device shows it, states none. Each message then carries its own
    facility, the one the device holds for all destinations, or the family's default, and the
    driver's docstring says which (``lossy:``). Where the device shows a facility on every entry,
    the read gives it, the default included. A family that holds no facility on the entry reads
    ``None`` and refuses a value per value.

    ``None`` in a request leaves the entry without a statement of its own. Where the line requires
    one, the driver sends the documented default, or, where there is none, the number its docstring
    states. Where the device then shows a number, the read gives it (a stated exception to "Reads
    back").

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
    vrf: str | None = field(default=None, kw_only=True)  # the instance; None = the default one
    tls_profile: str | None = field(default=None, kw_only=True)  # the device's TLS object; TLS only
    other_messages: tuple[str, ...] = field(default=(), kw_only=True)  # in the device's words
    source: str | None = field(default=None, kw_only=True)  # an address of the device
    source_interface: str | None = field(default=None, kw_only=True)  # None = the entry names none
    facility: int | None = field(default=None, kw_only=True)  # 0 to 23; None = it states none
