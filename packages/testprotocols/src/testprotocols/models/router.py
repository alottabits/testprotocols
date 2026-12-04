"""Records of the managed-router capabilities."""

from __future__ import annotations

from dataclasses import dataclass

from testprotocols.models.sdwan_appliance import RuleProtocol


@dataclass(frozen=True)
class OutboundNatRule:
    """An outbound source-NAT rule: inside hosts leave *uplink* sharing one address.

    One rule per uplink, keyed by *uplink*; ports are always rewritten (port overload).
    *source_cidrs* limits the inside sources the rule translates, the empty tuple meaning every
    inside source. *translated_address* is the one address the sources share (a pool of one),
    ``None`` meaning the uplink's own address.
    """

    uplink: str  # the WAN interface traffic leaves through; the key
    source_cidrs: tuple[str, ...] = ()  # inside sources translated; () = every inside source
    translated_address: str | None = None  # None = the uplink's own address; else one address


@dataclass(frozen=True)
class NatTranslation:
    """One active address translation the device holds, as ``NatRules.get_translations`` reads.

    *inside_address* is always the host on the inside and *translated_address* what the outside
    sees for it, whichever side opened the flow. A port is ``None`` for a protocol without ports,
    and the ports and destination are ``None`` for a static mapping listed with no flow.
    """

    protocol: RuleProtocol | None  # None = an address-only entry
    inside_address: str  # the host on the inside, as it sends
    inside_port: int | None
    translated_address: str  # what the outside sees for it
    translated_port: int | None
    destination_address: str | None  # the remote end; None where the entry has none
    destination_port: int | None
