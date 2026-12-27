"""WAN uplinks — per-uplink status reads.

Defines the abstract contract for observing a device's WAN uplinks: their
operational state and addressing. Read-only — uplink *configuration* (static vs
DHCP, PPPoE, etc.) is a separate concern not yet modelled (add on evidence).

This replaces, for a managed appliance, the Linux-host ``ip_interface`` surface
(per-interface ``ip addr``/``link``/``mtu``/``mac``) which a cloud-managed
appliance does not expose.

**The uplink name.** One rule, cited by every member that takes or returns an uplink: the uplink
name is the name ``get_uplinks()`` reports for the uplink, the device's own key for the uplink, and
every member that takes or returns an uplink uses that name. Where an interface carries one uplink,
that key is the interface's name. Where an interface carries several, each is named by the device's
own key of that uplink, never by a label. The name of an uplink therefore changes when a second
uplink joins its interface, and changes back when it is alone again: a name read before such a
change is read again after it.

Where a family keys a member's device data by a label, a colour or an object id, the driver
translates between that key and the uplink name. Where the translation is not one-to-one, a write is
refused per value (``NotSupportedError`` naming the uplink and the label), and a read fails with the
no-acknowledgement error naming the label rather than reporting an uplink it cannot name, since the
record's key cannot be stated (``docs/archetypes/README.md``, "Ambiguous object"). The
administrative switch is the exception (``WanLinkAdmin``). A label is readable as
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

        The read comes under "Ambiguous object" (``docs/archetypes/README.md``;
        ``UplinkStatus``): an uplink whose state is ambiguous is reported with *state*
        ``UNKNOWN``, and *carrying_traffic* as the family publishes it (two of the product's
        own indicators for the uplink that disagree are such a state); where the ambiguous
        part is *transport*, an address field or the uplink's name, the read fails with the
        no-acknowledgement error, naming the uplink by the device's own identifier. It names no
        uplink it leaves out, so an ambiguous uplink is reported or named in a raise, never left
        out.
        """
        ...

    def get_uplink(self, name: str) -> UplinkStatus:
        """Return the status of the named uplink (e.g. ``"wan1"``).

        *name* is the uplink name (``testprotocols.wan_uplinks``). The record is the one
        ``get_uplinks`` reports for it, under "Ambiguous object" as there.

        Raises KeyError if no uplink with that name exists.
        """
        ...
