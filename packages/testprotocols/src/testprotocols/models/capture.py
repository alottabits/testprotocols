"""Packet-capture data models.

What a capture keeps, as typed values rather than a tool's filter grammar. A driver lowers a
:class:`CaptureFilter` to whatever its device filters with (an expression, an access list,
match fields) and refuses a field it cannot express.
"""

from __future__ import annotations

from dataclasses import dataclass
from ipaddress import IPv4Address, IPv6Address

from testprotocols.models.sdwan_appliance import RuleProtocol


@dataclass(frozen=True)
class CaptureFilter:
    """What a capture keeps. A ``None`` field does not constrain; every set field must match.

    *protocol* is the transport (``RuleProtocol.ANY`` constrains nothing, like ``None``);
    *host* an address matched as source or destination; *port* a TCP or UDP port matched as
    source or destination, 1 to 65535 (a driver refuses another value). An expression in a
    tool's own grammar is not part of the contract.
    """

    protocol: RuleProtocol | None = None
    host: IPv4Address | IPv6Address | None = None
    port: int | None = None
