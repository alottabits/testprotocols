"""Device info template.

Defines the abstract contract for a device's inventory identity: the hardware
model and the software version and, where the family publishes them, the
manufacturer, the serial number, the organisationally unique identifier and the
hardware version. Vendor-neutral metadata the driver resolves from its management API,
inventory config, or class knowledge; the coverage axis for model-parameterised
tests. Worded for any closed network product.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class DeviceInfo(Protocol):
    """Abstract contract for device inventory identity.

    ``manufacturer``, ``serial_number``, ``oui`` and ``hardware_version`` are ``None`` where
    the family publishes no such field; no member raises for an unpublished field. A family
    whose management plane the driver cannot reach at all raises the unsupported-capability
    error (``NotSupportedError``) from every member, ``model`` included.
    """

    @property
    def model(self) -> str:
        """Hardware model identifier (e.g. ``"MX250"``)."""
        ...

    @property
    def manufacturer(self) -> str | None:
        """The manufacturer's name as the device publishes it, ``None`` where the family
        publishes no manufacturer field."""
        ...

    @property
    def serial_number(self) -> str | None:
        """The device's serial number, ``None`` where the family publishes no serial-number
        field."""
        ...

    @property
    def software_version(self) -> str:
        """The running software (firmware) version as the device publishes it; the
        confirming observation of ``DeviceLifecycle.upgrade_firmware``."""
        ...

    @property
    def oui(self) -> str | None:
        """The organisationally unique identifier: the vendor-assigned identifier, six
        upper-case hexadecimal digits; a published OUI field, or the first three octets of
        the base (chassis, burned-in) MAC the family prints; ``None`` otherwise; never an
        address an operator or hypervisor can set.

        No separators: a driver that reads a field or an address in another form (colons,
        dashes, lower case) normalises it. The driver takes the identifier from the first of
        these sources the family has:

        1. a published OUI field;
        2. the address the vendor's own documentation calls the base, chassis or system MAC;
        3. where the family prints neither, and only on hardware the vendor itself builds: a
           burned-in address the family prints as permanent and read-only (the
           lowest-numbered port's), or the device MAC a controller API presents as the
           device's identity. This identifier is inferred: the driver states so beside its
           cited source.

        It is never the current, settable address of an interface. It is ``None`` on a
        virtual platform, whose addresses the hypervisor assigns, and on a software image
        running on third-party hardware, where a port's burned-in address is the interface
        maker's assignment, not the vendor's.
        """
        ...

    @property
    def hardware_version(self) -> str | None:
        """The hardware revision, ``None`` where the family publishes no such field."""
        ...
