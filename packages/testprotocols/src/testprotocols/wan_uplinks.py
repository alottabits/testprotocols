"""WAN uplinks — per-uplink status reads.

Defines the abstract contract for observing a device's WAN uplinks: their
operational state and addressing. Read-only — uplink *configuration* (static vs
DHCP, PPPoE, etc.) is a separate concern not yet modelled (add on evidence).

This replaces, for a managed appliance, the Linux-host ``ip_interface`` surface
(per-interface ``ip addr``/``link``/``mtu``/``mac``) which a cloud-managed
appliance does not expose.

**The uplink name.** One rule, cited by every member that takes or returns an uplink: the
uplink name is the name ``get_uplinks()`` reports for the uplink, the device's own key for the
WAN interface, and every member that takes or returns an uplink uses that name. Where a family
keys a member's device data by a label, a colour or an object id, the driver translates
between that key and the uplink name. Where the translation is not one-to-one, a write is
refused per value (``NotSupportedError`` naming the uplink and the label), and a read raises
``NotSupportedError`` naming the label rather than reporting an uplink it cannot name, so that
a test tells an untranslatable label from a device failure. A label is readable as
``UplinkStatus.transport``, never a key.

Formerly ``ApplianceUplinks``.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols.models.sdwan_appliance import UplinkStatus


@runtime_checkable
class WanUplinks(Protocol):
    """Abstract contract for observing a device's WAN uplinks."""

    def get_uplinks(self) -> list[UplinkStatus]:
        """Return the status of every WAN uplink.

        Each record's ``name`` is the uplink name (``testprotocols.wan_uplinks``): this read
        defines it.
        """
        ...

    def get_uplink(self, name: str) -> UplinkStatus:
        """Return the status of the named uplink (e.g. ``"wan1"``).

        *name* is the uplink name (``testprotocols.wan_uplinks``).

        Raises KeyError if no uplink with that name exists.
        """
        ...
