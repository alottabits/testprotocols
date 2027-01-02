"""RADIUS- and AAA-domain data models."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, StrEnum

from testprotocols.models.networking import Secret, SecretForm


class ServiceStatus(StrEnum):
    """The state of a daemon a test controls (``RadiusServer.get_status``)."""

    RUNNING = "running"
    STOPPED = "stopped"
    ERROR = "error"


class AaaProtocol(Enum):
    """The AAA protocol a registered server speaks.

    Deliberately a plain ``Enum``, not a ``StrEnum``: as a login source it never compares equal to a
    server name.
    """

    RADIUS = "radius"
    TACACS_PLUS = "tacacs+"

    @property
    def default_port(self) -> int:
        """The protocol's well-known port (RADIUS authentication 1812, TACACS+ 49)."""
        return 1812 if self is AaaProtocol.RADIUS else 49


class AaaContainerKind(StrEnum):
    """The kind of object that holds an AAA server (``AaaContainer``)."""

    ENTRY = "entry"  # a named entry that holds several servers
    SERVER_GROUP = "server_group"


@dataclass(frozen=True)
class AaaContainer:
    """The object an AAA server is part of and exists only in, by its kind and the device's own name
    (``AaaServerConfig.held_in``)."""

    kind: AaaContainerKind
    name: str


@dataclass
class AaaServerConfig:
    """Configuration of a registered AAA server, as seen from the client side.

    *secret* is the server's shared secret as the family gives it: ``list_servers`` and
    ``get_server`` return it, and every driver fills it from its read, ``UNREADABLE`` only where
    the family's read gives no form a write can take. The default serves a record a caller builds
    without a secret, which indeed holds no form a write can take; a driver never leaves it at
    the default for a secret it did not read. A test that removed a server puts it back with
    ``AaaClient.add_server(..., secret=found.secret)`` where the read gave ``CLEAR`` or
    ``DEVICE_STORED``; where it gave ``UNREADABLE``, the caller supplies the secret. *secret* is
    left out of ``repr`` and is keyword-only. Formerly ``RadiusServerConfig``.

    *acct_secret* is the secret the server's accounting uses where it is another one than *secret*.
    ``None`` means that *secret* serves both: the family holds one, or it holds two that are equal
    in the form it gives. Where it holds two and the forms cannot be compared, the accounting secret
    is reported in its form. *acct_secret* is left out of ``repr``.

    ``port`` is always the resolved authentication port: a server added with ``port=None`` reads
    back with its protocol's default. For a server held without a port, it is the port the device
    uses, by its documentation, which can differ from the protocol's default. Where no document
    prints the default of a port held so, the read raises the no-acknowledgement error, naming the
    server and the port. ``acct_port`` is the RADIUS accounting port the device holds for the
    server, or None where it holds none. On a family whose entry always has one, it reads that port,
    the device's default included, also for a server added with None. Whether operator sessions are
    accounted is another setting, which ``OperatorLogin.get_accounting`` reads. TACACS+ accounts
    over its authentication connection, so for a TACACS+ server ``acct_port`` is None and whether
    operator sessions are accounted is ``OperatorLogin.set_accounting`` with
    ``AccountingScope.SESSIONS``.

    ``enabled`` is the registered server's administrative state, as ``SyslogServer.enabled``
    states it for a destination; ``acct_port`` is its accounting part only.

    *server_id* is the device's own identifier of the server, as text, and the server's key; the
    driver's docstring states its form. It holds every part that makes the server unique, the
    protocol, the instance and *held_in* included. A read always fills it; it is ``None`` only on a
    record a caller builds. A caller never writes one into this record, and a test compares it only
    within one device.

    *name* is ``None`` where the server has no name of its own. A driver does not put the device's
    identifier there, except where ``add_server`` takes only that as the name.

    *held_in* is the object this server is part of and exists only in: the named entry whose further
    server it is (``ENTRY``), or the group it is private to (``SERVER_GROUP``). The first server of
    a named entry carries the entry's *name*, and *held_in* ``None``. A group that only refers to a
    server is not *held_in*.

    *vrf* is the routing instance of the server itself: the one it names, else the one its named
    entry names. ``None``: neither names one, or it is the default one, which has no other name here
    (``docs/archetypes/README.md``, "One meaning of `vrf`"). With *group_vrfs* ``()`` the server is
    reached there. *group_vrfs* is filled only where the server states no instance and the groups
    that use it decide: it holds each instance they give, ``None`` for the default one, without
    repeats, and the server is reached in those. A group whose instance has no effect on the server
    is not in it. Where a server and its group both state an instance and the family's documents do
    not say which counts, the read raises the no-acknowledgement error.

    *source*, *source_interface* and *timeout_ms* are settings of the server's own entry, or of the
    named object it is kept in (a template, a scheme, an entry with several servers). There they are
    shared: a write changes the other servers too, every one of them reads the new value, and the
    driver's docstring states it (``docs/archetypes/README.md``, "Shared-object scope"). A value
    held by a server group that only refers to the server, by an instance, by the protocol or by the
    device is not reported here: the fields read ``None``, and the driver's docstring names the
    setting that decides then (``lossy:``).

    *source* and *source_interface* are by the rules of ``NtpServer``, for authentication; a
    separate one for accounting has no field. *timeout_ms* is how long the device waits for the
    answer to one request before it sends it again or turns to the next server, in milliseconds.
    ``None``: the entry, as the device shows it, states none; a value behind it or the family's
    default applies, and the driver's docstring says which. Where the device shows a timeout on
    every entry, the read gives it, the default included, also for a server added with ``None`` (a
    stated exception to "Reads back").
    """

    name: str | None  # None: the device holds the server without a name of its own
    address: str
    port: int  # authentication port
    acct_port: int | None  # accounting port the device holds, or None
    protocol: AaaProtocol = AaaProtocol.RADIUS
    secret: Secret = field(default=Secret(SecretForm.UNREADABLE), repr=False, kw_only=True)
    acct_secret: Secret | None = field(default=None, repr=False, kw_only=True)
    enabled: bool = field(default=True, kw_only=True)  # the registered server's own state
    server_id: str | None = field(default=None, kw_only=True)  # the device's own identifier
    held_in: AaaContainer | None = field(default=None, kw_only=True)  # the object it is part of
    vrf: str | None = field(default=None, kw_only=True)  # the server's own instance
    group_vrfs: tuple[str | None, ...] = field(default=(), kw_only=True)  # where groups decide it
    source: str | None = field(default=None, kw_only=True)  # an address of the device
    source_interface: str | None = field(default=None, kw_only=True)  # None = the entry names none
    timeout_ms: int | None = field(default=None, kw_only=True)  # None = the entry states none


RadiusServerConfig = AaaServerConfig
"""Deprecated: use AaaServerConfig. Removal not before the first release 6 months after the
release that deprecates it."""


@dataclass(frozen=True)
class ServerById:
    """A held AAA server named by its ``AaaServerConfig.server_id``, in an order of servers or of
    login sources. A type of its own, so that it is never taken for a name. A read gives it for a
    server without a name, and for each of two servers that carry one name; every other server reads
    as its name. A name that two held servers carry is refused per value on a write, naming each
    *server_id*. On a write a ``ServerById`` may name any held server; one the device does not hold
    raises ``KeyError`` first, on every family. For a server of the other protocol, or of another
    instance, it follows the same rules as a name. A server named twice, by name and by identifier,
    is a caller error (``ValueError``). A server's form can thus change when another server takes
    its name: a test that compares two reads compares the identifiers.
    """

    server_id: str


@dataclass
class RadiusUser:
    """A provisioned RADIUS user, as seen from the server side.

    *password* is intentionally absent — same reasoning as RadiusServerConfig.

    *eap_methods* are the server's own method words, stored as given (for example
    ``PEAP-MSCHAPv2``, ``TTLS-PAP``, ``EAP-TLS``).
    """

    username: str
    eap_methods: list[str] = field(default_factory=list[str])
    attributes: dict[str, str] = field(default_factory=dict[str, str])


@dataclass
class RadiusSession:
    """An active NAS session as tracked by the RADIUS server."""

    session_id: str  # Acct-Session-Id assigned by the NAS
    username: str
    nas_address: str  # IP of the NAS (the AP / switch)
    nas_port: str | None  # NAS-Port-Id, if reported
    calling_station_id: str  # client MAC (canonical lowercase colon-separated)
    called_station_id: str  # AP BSSID + SSID
    start_time: float  # Unix timestamp
    framed_ip_address: str | None  # IP assigned to the client, if known to the server


@dataclass
class RadiusAccountingRecord:
    """A single accounting log entry.

    *record_type* and *terminate_cause* are the server's own words, stored as given:
    *record_type* is for example ``Start``, ``Interim-Update`` or ``Stop``, and
    *terminate_cause* (present on Stop only) for example ``User-Request`` or
    ``Idle-Timeout``.
    """

    timestamp: float  # Unix timestamp the record was received
    session_id: str
    username: str
    nas_address: str
    record_type: str  # "Start", "Interim-Update", "Stop"
    session_time: int | None  # seconds, present on Interim/Stop
    input_octets: int | None
    output_octets: int | None
    input_packets: int | None
    output_packets: int | None
    terminate_cause: str | None  # present on Stop only
