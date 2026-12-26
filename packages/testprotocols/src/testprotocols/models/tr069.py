"""TR-069 data models: the ACS-side view of a CPE and the CPE-side ACS configuration."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum

from testprotocols.models.networking import Secret


@dataclass
class CpeConnectionStatus:
    """ACS-side view of a CPE record.

    Reflects what the ACS believes about the CPE — not a live probe.
    All fields remain populated when the CPE is offline (from the
    last successful Inform). ``last_inform_time`` is ``None`` only
    when the ACS has never received an Inform from this CPE.

    ``last_boot_time`` is set to the timestamp of the most recent
    Boot Inform (CWMP informEvent "1 BOOT") the ACS received from
    this CPE. Use it to confirm a reboot has actually completed —
    comparing successive ``last_boot_time`` values against a baseline
    is the most reliable post-reboot re-registration signal because
    the ACS keeps the previous CPE record indefinitely (a presence
    check via list_cpes() would trivially pass against the stale
    pre-reboot record).
    """

    online: bool
    last_inform_time: datetime | None = None
    last_boot_time: datetime | None = None
    cached_manufacturer: str | None = None
    cached_model: str | None = None
    cached_serial_number: str | None = None
    cached_hardware_version: str | None = None
    cached_software_version: str | None = None


class AcsClientSwitch(StrEnum):
    """The ACS client switch to write: the request enum.

    ``AS_HELD`` keeps the switch as held; nothing is sent for it.
    """

    ON = "on"
    OFF = "off"
    AS_HELD = "as_held"  # keep the switch as held; nothing is sent for it


class AcsClientSwitchKind(StrEnum):
    """The ACS client switch, as read: the result enum.

    ``UNKNOWN``: the family publishes the switch's write and no read of it.
    """

    ON = "on"
    OFF = "off"
    UNKNOWN = "unknown"  # the family publishes the switch's write and no read of it


@dataclass(frozen=True)
class AcsConfig:
    """The CPE's own ACS configuration.

    *username* and *password* authenticate the CPE to the ACS, *connection_request_username* and
    *connection_request_password* the ACS to the CPE. A user name is ``None`` where the device holds
    none for that direction.

    Each password is a ``Secret`` in the form the device gives it, or ``None`` where the device
    holds none. ``UNREADABLE`` means that the device holds a user name for the direction and does
    not return the password; a mask in its place is no password. Each password is judged on its own:
    a device may return one and not the other. Both are left out of ``repr``.

    A family that returns no password cannot show one held without a user name: there the field
    reads ``None``, and writing that configuration back removes the password.

    ``enabled`` is the ACS client's switch, as read (``AcsClientSwitchKind``): ``UNKNOWN`` only
    where the family publishes the switch's write and no read of it. ``Tr069Client.set_acs`` does
    not write it; it writes the switch its *enabled* names.
    """

    enabled: AcsClientSwitchKind
    url: str
    username: str | None
    password: Secret | None = field(repr=False)
    periodic_inform_enabled: bool
    periodic_inform_interval_s: int
    connection_request_username: str | None
    connection_request_password: Secret | None = field(repr=False)
