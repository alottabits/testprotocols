"""WAN connection operations — the request that writes a read record back.

``WanConnection`` reads a connection as a ``HeldWanConnection`` and writes it from a
``WanConnectionConfig``: a value only a device reports never enters a request. The mapping from
the one to the other is here, so that a test restores what it found without repeating it.
"""

from __future__ import annotations

from testprotocols.models.cpe_gateway import (
    HeldWanConnection,
    HeldWanIpv6,
    PppoeCredentials,
    WanConnectionConfig,
    WanIpv6,
    WanIpv6Mode,
    WanIpv6ModeKind,
    WanKeep,
    WanMode,
    WanModeKind,
    WanUnreported,
)
from testprotocols.models.networking import Secret, SecretForm


def restore_request(
    held: HeldWanConnection, *, pppoe_password: Secret | None = None
) -> WanConnectionConfig:
    """The request that writes *held*, a record read earlier, back to the device.

    Each ``WanModeKind`` member becomes the ``WanMode`` member of the same name, and ``UNKNOWN``
    becomes ``AS_HELD``; the IPv6 part likewise, where ``STATIC`` with no address also becomes
    ``AS_HELD``. A tag, a service name or a lower interface that reads ``NOT_REPORTED`` becomes
    ``WanKeep.AS_HELD``, never ``None``, which would ask for another state. ``AS_HELD`` puts
    nothing back: ``set_wan_connection`` refuses to change what is so read, and a change made by
    other means stays. An IPv6 part of ``None`` stays ``None``, and one that reads ``DISABLED``
    is written as ``DISABLED``: it is off again, with the method it has by then. After
    ``remove_wan_connection`` a request that holds ``AS_HELD`` or ``DISABLED`` cannot be written
    (``KeyError``): what it would keep or switch off is gone.

    *pppoe_password* is written where the read gave the PPPoE password as ``UNREADABLE``, and is
    not used otherwise: a password the read gave is written back as read. Where it is needed and
    is ``None`` or itself ``UNREADABLE``, ``ValueError``. The helper never writes ``AS_HELD`` in
    place of a missing password, since changed credentials would then stay."""
    pppoe = None
    if held.pppoe is not None:
        password, service = held.pppoe.password, held.pppoe.service_name
        if password.form is SecretForm.UNREADABLE:
            if pppoe_password is None or pppoe_password.form is SecretForm.UNREADABLE:
                raise ValueError(
                    f"{held.name}: the read gave no PPPoE password: pass pppoe_password"
                )
            password = pppoe_password
        pppoe = PppoeCredentials(
            held.pppoe.username,
            password,
            WanKeep.AS_HELD if service is WanUnreported.NOT_REPORTED else service,
        )
    mode = WanMode.AS_HELD if held.mode is WanModeKind.UNKNOWN else WanMode(held.mode.value)
    vlan, lower = held.vlan, held.lower_interface
    return WanConnectionConfig(
        held.name,
        mode,
        pppoe,
        held.static,
        WanKeep.AS_HELD if vlan is WanUnreported.NOT_REPORTED else vlan,
        _ipv6_request(held.ipv6),
        lower_interface=WanKeep.AS_HELD if lower is WanUnreported.NOT_REPORTED else lower,
    )


def _ipv6_request(held: HeldWanIpv6 | None) -> WanIpv6 | None:
    if held is None:
        return None
    no_address = held.mode is WanIpv6ModeKind.STATIC and held.static_address is None
    if held.mode is WanIpv6ModeKind.UNKNOWN or no_address:
        return WanIpv6(WanIpv6Mode.AS_HELD)
    return WanIpv6(WanIpv6Mode(held.mode.value), held.requested_prefix_length, held.static_address)
