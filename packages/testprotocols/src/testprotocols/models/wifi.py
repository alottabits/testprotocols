"""WiFi-domain data models and vocabularies.

The closed vocabularies are enums (``WifiBand``, ``WifiSecurityMode``, ``MfpMode``,
``WifiAclMode``, ``WifiPhyMode``, ``ChannelWidth``, ``MeshRole``); every member equals
the string the released contract used (``WifiBand.GHZ_5 == "5GHz"``). A model field
that holds one is typed ``E | str``: a plain string naming a member is stored as given.
``WifiStation.capability_flags`` stays ``list[str]``, the device's own words.

Deprecated: the plain ``str`` form of each such field; each narrows to its enum. Removal
not before the first release 6 months after the release that deprecates it.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import IntEnum, StrEnum


class WifiBand(StrEnum):
    """A radio band. Identifies a radio on a device (one radio per band)."""

    GHZ_2_4 = "2.4GHz"
    GHZ_5 = "5GHz"
    GHZ_6 = "6GHz"


class WifiSecurityMode(StrEnum):
    """The security of a BSS (the access-point side)."""

    OPEN = "Open"
    OWE = "OWE"
    WPA2_PSK = "WPA2-PSK"
    WPA2_EAP = "WPA2-EAP"
    WPA3_SAE = "WPA3-SAE"
    WPA3_EAP = "WPA3-EAP"
    WPA3_EAP_192 = "WPA3-EAP-192"  # WPA3-Enterprise 192-bit mode (CNSA suite, Suite B)
    WPA2_WPA3_PSK_MIXED = "WPA2-WPA3-PSK-Mixed"
    WPA2_WPA3_EAP_MIXED = "WPA2-WPA3-EAP-Mixed"


class MfpMode(StrEnum):
    """Management-frame protection (IEEE 802.11w)."""

    OFF = "off"
    OPTIONAL = "optional"
    REQUIRED = "required"


class WifiAclMode(StrEnum):
    """How a BSS's MAC access-control list is applied."""

    DISABLED = "disabled"  # no MAC filtering; the list is ignored
    ALLOW = "allow"  # allow-list: only listed MACs may associate
    DENY = "deny"  # deny-list: listed MACs are blocked


class WifiPhyMode(StrEnum):
    """An IEEE 802.11 PHY generation (amendment) a radio operates in."""

    A = "a"
    B = "b"
    G = "g"
    N = "n"
    AC = "ac"
    AX = "ax"
    BE = "be"


class ChannelWidth(IntEnum):
    """A channel bandwidth in MHz. The value is the number: ``ChannelWidth(80) == 80``."""

    MHZ_20 = 20
    MHZ_40 = 40
    MHZ_80 = 80
    MHZ_160 = 160
    MHZ_320 = 320


class MeshRole(StrEnum):
    """A mesh participant's role."""

    CONTROLLER = "controller"
    AGENT = "agent"
    CONTROLLER_AND_AGENT = "controller-and-agent"
    UNCOMMISSIONED = "uncommissioned"  # about to be onboarded as an agent


@dataclass
class WifiDfsState:
    """DFS state of a radio.

    A radio is in CAC for ~60s after tuning to a DFS channel; during CAC it
    cannot transmit. Channels on which radar was recently detected enter the
    Non-Occupancy List for ~30 minutes and are unavailable until the NOL ages out.
    """

    is_in_cac: bool
    cac_remaining_seconds: int | None  # None when not in CAC
    nol_channels: list[int] = field(default_factory=list[int])


@dataclass
class WifiCaptiveConfig:
    """Per-BSS captive-portal state."""

    enabled: bool
    redirect_url: str | None


@dataclass
class WifiBssConfig:
    """Configuration of a single BSS, as returned by WifiBss read methods.

    *passphrase* is intentionally absent — write-only across the contract.
    *band*, *security_mode* and *mfp* are :class:`WifiBand`, :class:`WifiSecurityMode`
    and :class:`MfpMode`; a plain string naming a member is stored as given.

    ``enabled`` is the BSS's administrative state, the switch ``WifiBss.set_enabled`` writes.
    On a family whose BSS holds a second switch of its own, for the point that serves the
    network name, ``access_point_enabled`` reads it; ``True`` on a family without one. Neither
    field states the radio's switch (``WifiRadio.get_enabled``).

    ``None`` in *mfp*, *dtim_period* or *captive_portal* means that the device does not report the
    setting for a BSS. It is never replaced by a usual value or by one worked out from
    *security_mode*. No member of ``WifiBss`` takes ``None`` for these three: a caller that writes
    found values back leaves them out.

    *radius_server_name* is ``None`` when the mode is not an Enterprise one, and when the device
    does not name the server of an Enterprise BSS; *security_mode* tells the two apart.

    Deprecated: the plain ``str`` form of *band*, *security_mode* and *mfp*; each field
    narrows to its enum, *mfp* to ``MfpMode | None``. Removal not before the first release 6
    months after the release that deprecates it.
    """

    name: str  # stable logical handle
    band: WifiBand | str
    ssid: str  # broadcast SSID string
    bssid: str  # MAC address assigned to this BSS
    enabled: bool
    broadcast_enabled: bool
    security_mode: WifiSecurityMode | str
    radius_server_name: str | None  # references AaaClient registry; None: see above
    mfp: MfpMode | str | None  # None: not reported
    vlan_id: int | None
    max_clients: int | None
    dtim_period: int | None  # None: not reported
    captive_portal: WifiCaptiveConfig | None  # None: not reported
    access_point_enabled: bool = field(default=True, kw_only=True)  # the serving point's own switch


@dataclass
class WifiStation:
    """An associated station's identity, capabilities, and current stats.

    Stats are point-in-time snapshots; cumulative counters (bytes, packets,
    retries) are since the start of the current association.

    ``None`` in *associated_since*, in a byte or packet counter or in *tx_retries* means that the
    driver cannot give the figure for a station: the device does not report it, or its form is not
    yet established. ``0`` is never a stand-in, and neither is the time of the read. *tx_retries* is
    a count, never a share of recent packets.

    *band* is a :class:`WifiBand`; a plain string naming one is stored as given.

    Deprecated: the plain ``str`` form of *band*; the field narrows to :class:`WifiBand`.
    Removal not before the first release 6 months after the release that deprecates it.

    *capability_flags* are the device's own words, stored as given and in order (for
    example ``["HT", "VHT", "HE"]``, or ``["EHT", "MLO"]`` for Wi-Fi 7).
    """

    mac: str  # canonical: lowercase colon-separated
    bss_name: str  # logical BSS handle the station is associated to
    band: WifiBand | str
    ip_address: str | None  # station's IP if known to the AP (e.g. via DHCP snooping)
    associated_since: float | None  # Unix timestamp; None: see the docstring
    rssi_dbm: int
    snr_db: int | None  # None if the driver doesn't report SNR
    tx_rate_mbps: float  # last known PHY rate AP -> station
    rx_rate_mbps: float  # last known PHY rate station -> AP
    tx_bytes: int | None  # None: see the docstring, as for the four fields below
    rx_bytes: int | None
    tx_packets: int | None
    rx_packets: int | None
    tx_retries: int | None
    capability_flags: list[str] = field(default_factory=list[str])


@dataclass
class WifiAcl:
    """Per-BSS MAC access-control list state. *mode* is a :class:`WifiAclMode`."""

    bss_name: str
    mode: WifiAclMode | str
    # MACs, canonical lowercase colon-separated
    entries: list[str] = field(default_factory=list[str])


@dataclass
class WifiNeighbor:
    """A neighbour BSS observed by an off-channel scan.

    *band* is a :class:`WifiBand`. *security_mode* stays free text: it is a
    best-effort identification of a foreign network and may name a scheme no
    :class:`WifiSecurityMode` lists.
    """

    bssid: str  # MAC, canonical lowercase colon-separated
    ssid: str  # may be empty for hidden SSIDs
    band: WifiBand | str  # the band the scanner observed it on
    channel: int  # operating channel of the neighbour
    rssi_dbm: int
    security_mode: str  # best-effort identification
    last_seen: float  # Unix timestamp of the last beacon/probe-response


@dataclass
class WifiChannelUtilization:
    """Per-radio channel-utilization breakdown.

    All fields are 0-100. ``busy_pct`` is always populated; the
    component splits (tx/rx/interference) are populated only on drivers
    that report them separately. *band* is a :class:`WifiBand`.
    """

    band: WifiBand | str
    busy_pct: int  # total channel occupancy
    tx_pct: int | None  # own transmissions
    rx_pct: int | None  # all reception (own BSS + neighbours)
    interference_pct: int | None  # non-WiFi interference, where the driver can distinguish


@dataclass
class WifiRadioStats:
    """Cumulative per-radio TX/RX/retry counters. *band* is a :class:`WifiBand`.

    ``tx_retries`` and ``tx_failed`` are ``None`` when the device reports no per-radio
    count (TR-181 and Wi-Fi Data Elements define none); ``0`` is never a stand-in.
    """

    band: WifiBand | str
    tx_bytes: int
    rx_bytes: int
    tx_packets: int
    rx_packets: int
    tx_retries: int | None  # retransmitted frames; None: no per-radio count reported
    tx_failed: int | None  # frames given up on (max retries exceeded); None: not reported


@dataclass
class WifiTransitionConfig:
    """Per-BSS k/v/r configuration snapshot."""

    bss_name: str
    rrm_enabled: bool  # 802.11k
    btm_enabled: bool  # 802.11v
    ft_enabled: bool  # 802.11r
    # 802.11r over-the-DS (True) vs over-the-air (False); meaningful only when ft_enabled
    ft_over_ds: bool


@dataclass
class WifiMeshLink:
    """A wireless backhaul link between mesh agents. *band* is a :class:`WifiBand`."""

    band: WifiBand | str
    channel: int
    rssi_dbm: int  # signal strength on the link
    capacity_mbps: float  # estimated PHY-rate capacity in Mbps


@dataclass
class WifiMeshStatus:
    """A mesh participant's local status snapshot. *role* is a :class:`MeshRole`.

    ``enabled`` is the participation switch ``WifiMesh.set_enabled`` writes; ``True`` on a
    family with no such switch. ``meshed`` is whether the device is part of a mesh now, as the
    device reports it; ``None`` where the family does not.
    """

    role: MeshRole | str
    enabled: bool
    parent_mac: str | None  # MAC of this agent's parent; None for the controller / root
    hop_count: int  # 0 for the controller; N for an agent N hops away
    backhaul_link: WifiMeshLink | None  # None when no uplink (root) or mesh disabled
    meshed: bool | None = field(default=None, kw_only=True)  # operational: meshed now


@dataclass
class WifiMeshNode:
    """Identity and position of a mesh agent in the topology. *role* is a :class:`MeshRole`."""

    mac: str  # canonical lowercase colon-separated
    role: MeshRole | str
    parent_mac: str | None  # None for the controller / root
    hop_count: int
    # the agent's wireless backhaul link where the family publishes it; None where it does
    # not, or where the backhaul is wired (a wired link has none of the four facts)
    backhaul_link: WifiMeshLink | None = None


@dataclass
class WifiMeshTopology:
    """The mesh as known to the querying participant.

    Controllers populate the full agent list; pure agents populate
    only the parent + any peers they directly observe.
    """

    controller_mac: str
    agents: list[WifiMeshNode] = field(default_factory=list[WifiMeshNode])


class WpsSessionState(StrEnum):
    """The state of a BSS's WPS session window.

    ``UNKNOWN``: a word the driver does not recognise, and nothing else
    (``docs/archetypes/README.md``, "Unrecognised word").
    """

    IDLE = "idle"
    ACTIVE = "active"
    SUCCESS = "success"
    FAILED = "failed"
    TIMEOUT = "timeout"
    UNKNOWN = "unknown"  # a word the driver does not recognise


class WpsMethod(StrEnum):
    """The WPS method a session was opened with."""

    PUSH_BUTTON = "push_button"
    PIN = "pin"
    UNSTATED = "unstated"  # the device reports the session and not its method


@dataclass(frozen=True)
class WpsState:
    """A BSS's WPS session: its *session* state and the *method* it was opened with. *method* is
    ``None`` exactly while *session* is ``IDLE``, and ``WpsMethod.UNSTATED`` where the device
    reports a session and not the method it was opened with, or where *session* is ``UNKNOWN`` and
    no method is stated."""

    session: WpsSessionState
    method: WpsMethod | None
