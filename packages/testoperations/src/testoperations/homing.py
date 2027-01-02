"""Overlay-participation operations over the sdwan_appliance surface.

Two families share this module because both edit the site-to-site VPN
configuration through its paired read and write (``SiteToSiteVpn.get_vpn_config``
/ ``set_vpn_config``; ``docs/archetypes/README.md``, "Read and write reach"):
``set_vpn_config`` writes the fields ``get_vpn_config`` reports, and for the
subnets a request lists every subnet the read reports and states each one's
advertisement; the write never creates or removes a subnet. The two families:

- **Client homing** (``home_client`` / ``realize`` / ``verify_home``): homing a
  client to a location = define the client's fixed LAN VLAN on that location's
  appliance and advertise its subnet into the overlay, withdrawing both from
  the client's previous appliance first (single-definer invariant). The client
  itself never moves; its VLAN/subnet are a fixed identity.
- **Single-subnet advertisement** (``set_subnet_advertised``): flip one local
  subnet's participation in the overlay — whatever makes the subnet local, a
  VLAN or a static route — leaving every other subnet, the role and the hubs
  untouched.

Vendor-agnostic and assertion-free: every argument is a resolved capability
protocol instance (``ApplianceVlans`` / ``SiteToSiteVpn``); callers interpret
results. No vendor SDK is imported here.
"""

from __future__ import annotations

import inspect
from collections.abc import Mapping
from dataclasses import dataclass, replace
from typing import override

from testprotocols.appliance_vlans import ApplianceVlans
from testprotocols.devices.sdwan import SdwanApplianceDevice
from testprotocols.models.sdwan_appliance import (
    SiteToSiteVpnConfig,
    VlanConfig,
    VpnPeerKind,
    VpnPeerState,
    VpnPeerStatus,
    VpnSubnet,
)
from testprotocols.site_to_site_vpn import SiteToSiteVpn

from testoperations._refusal import NotSupportedError, is_refusal
from testoperations._released import ReleasedMapping


@dataclass(frozen=True)
class HomeDetails:
    """What :func:`verify_home` read: the VLAN's *defined_subnet* and *defined_gateway* (each
    ``None`` when the VLAN is not defined on the appliance), the overlay's *peer_states* by
    peer name, and *peers*, every record ``get_vpn_peers`` returned, in the order read and
    unchanged, the kind included (``()`` in a record built with the released three fields).

    Deprecated: ``peer_states``, the overlay's states by peer name; use ``peers``. The mapping holds
    the ``VpnPeerKind.SITE`` records only: a gateway or an unknown record that shares a site's name
    never merges into the site's entry, and a caller that needs their states reads ``peers``. A peer
    has one record per session (``VpnPeerStatus``), so during the period the mapping holds, for each
    site name, the state its records share; a name whose records differ is left out of the mapping,
    so that the mapping never states a state no record has. Such records can be those of two hubs
    that carry one name (``VpnHub.tunnel_address``). Reading the field never warns. At removal
    ``peer_states`` goes and ``peers`` stays. Removal not before the first release 6 months after
    the release that deprecates it.
    """

    defined_subnet: str | None
    defined_gateway: str | None
    peer_states: Mapping[str, VpnPeerState]
    peers: tuple[VpnPeerStatus, ...] = ()

    def released_form(self) -> dict[str, object]:  # object: deprecated form kept until removal
        """The released ``details`` dict."""
        return {
            "defined_subnet": self.defined_subnet,
            "defined_gateway": self.defined_gateway,
            "peer_states": {name: state.value for name, state in self.peer_states.items()},
        }


@dataclass(frozen=True, eq=False)
class HomeVerification(ReleasedMapping):
    """The facts :func:`verify_home` read: *vlan_defined*, *subnet_advertised*,
    *peers_reachable* and the *details* behind them.

    Deprecated: reading the record like the released dict (``v["vlan_defined"]``,
    :meth:`as_dict`) still works and warns. The released ``"details"`` entry is a dict with the
    keys of :class:`HomeDetails` and the peer states as their text values.
    """

    vlan_defined: bool
    subnet_advertised: bool
    peers_reachable: bool
    details: HomeDetails

    @override
    def _released(self) -> dict[str, object]:
        return {
            "vlan_defined": self.vlan_defined,
            "subnet_advertised": self.subnet_advertised,
            "peers_reachable": self.peers_reachable,
            "details": self.details.released_form(),
        }


def _refuse_other_instance(vlan: VlanConfig) -> None:
    """Refuse a VLAN of another routing instance than the default one: ``VpnSubnet`` names no
    instance, so the advertisement of its subnet cannot be selected."""
    if vlan.vrf is not None:
        raise NotSupportedError(
            f"homing covers the default routing instance only: {vlan.subnet} is in {vlan.vrf!r}"
        )


def _get_vlan(lan: ApplianceVlans, vlan: VlanConfig) -> VlanConfig:
    """Read the VLAN of *vlan*'s key: by its id, or by its name where it has no id."""
    if vlan.vlan_id is None:
        return lan.get_vlan(name=vlan.name)
    return lan.get_vlan(vlan.vlan_id)


def _delete_if_present(lan: ApplianceVlans, vlan: VlanConfig) -> None:
    """Delete the VLAN of *vlan*'s key from *lan* only if it currently exists (idempotent)."""
    try:
        _get_vlan(lan, vlan)
    except KeyError:
        return
    if vlan.vlan_id is None:
        lan.delete_vlan(name=vlan.name)
    else:
        lan.delete_vlan(vlan.vlan_id)


def _takes_form(member: object) -> bool:
    """Whether *member* accepts a ``form`` argument (a ``form`` parameter or ``**kwargs``)."""
    try:
        parameters = inspect.signature(member).parameters.values()  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return True  # no signature to read: try the current form
    return any(p.name == "form" or p.kind is inspect.Parameter.VAR_KEYWORD for p in parameters)


def _read_config(vpn: SiteToSiteVpn) -> SiteToSiteVpnConfig | None:
    """Read *vpn*'s overlay participation in the current form, in the legacy form where the
    driver refuses ``"current"`` (the operations honour the period of ``VpnRole.DISABLED``).

    A driver still on the released signature (no ``form`` parameter, no ``**kwargs``) is read
    through the legacy form without trying ``"current"``; the member's signature decides, never
    a ``TypeError`` raised inside a driver.

    ``None`` is a device with no overlay participation, which has no local subnet.
    """
    if not _takes_form(vpn.get_vpn_config):
        return vpn.get_vpn_config()  # type: ignore[deprecated]  # pyright: ignore[reportDeprecated]  # the legacy form, for a driver on the released signature
    try:
        return vpn.get_vpn_config(form="current")
    except Exception as error:
        if not is_refusal(error):
            raise
    return vpn.get_vpn_config()  # type: ignore[deprecated]  # pyright: ignore[reportDeprecated]  # the legacy form, for a driver that has not moved yet


def _no_participation(subnet: str) -> NotSupportedError:
    return NotSupportedError(
        f"no overlay participation: the device holds none, so {subnet} is no local subnet"
    )


def _set_advertise(vpn: SiteToSiteVpn, subnet: str, advertise: bool) -> None:
    """Read-modify-write *vpn* so *subnet* is advertised (or not), leaving role/hubs intact.

    ``set_vpn_config`` writes the fields ``get_vpn_config`` reports, and a request
    lists every subnet the read reports and states each one's advertisement; the
    write never creates or removes a subnet (``docs/archetypes/README.md``, "Read
    and write reach"). So this withdraws a subnet by writing its entry with
    ``advertise=False``, and writes nothing where the read does not report it; it
    advertises one by setting the flag of the entry the read reports, a subnet the
    read does not report being passed as requested so that the driver's refusal
    reaches the caller. In the configuration it writes, every entry the read reports is
    passed back in its position, and an entry the read does not report is passed as
    requested, for the driver to refuse. The homing
    callers withdraw while the subnet is still local, before they delete its VLAN.
    Subnets match by exact string equality.

    The read is ``get_vpn_config(form="current")``, in the legacy form where the driver
    refuses it. A device that holds no overlay participation (``None``) has no local subnet:
    withdrawing writes nothing, and advertising is refused (``NotSupportedError``, naming the
    absent participation). The record is rebuilt with ``dataclasses.replace``, so ``enabled``
    and the hubs' ``default_route_enabled`` pass through.
    """
    cfg = _read_config(vpn)
    if cfg is None:
        if not advertise:
            return
        raise _no_participation(subnet)
    reported = any(s.subnet == subnet for s in cfg.subnets)
    if not advertise and not reported:
        return
    subnets = [
        VpnSubnet(subnet=s.subnet, advertise=advertise) if s.subnet == subnet else s
        for s in cfg.subnets
    ]
    if not reported:
        subnets.append(VpnSubnet(subnet=subnet, advertise=True))
    vpn.set_vpn_config(replace(cfg, subnets=subnets))


def set_subnet_advertised(vpn: SiteToSiteVpn, subnet: str, advertise: bool) -> None:
    """Read-modify-write *vpn* so *subnet* carries *advertise*; all else preserved.

    ``set_vpn_config`` writes the fields ``get_vpn_config`` reports
    (``docs/archetypes/README.md``, "Read and write reach"), so this reads the
    configuration, changes exactly one thing and writes the record back:

    - an entry for *subnet* that already exists keeps its position and takes
      the requested flag;
    - a subnet the read does not report is not local, so advertising it is
      refused by the write (the driver's ``NotSupportedError`` reaches the
      caller: the subnet is passed as requested), and withdrawing it writes
      nothing;
    - the role and the hubs pass through unchanged.

    Subnets match by exact string equality — the same rule
    :func:`_set_advertise` and :func:`verify_home` apply; no CIDR
    normalisation. Reads report a subnet in its standard spelling
    (``docs/archetypes/README.md``, "Reads back"), so pass *subnet*, and a
    VLAN's subnet, in that spelling (``192.0.2.0/24``): another spelling
    matches no reported entry, so advertising it passes a second entry for
    the driver to refuse, withdrawing it writes nothing, and
    :func:`verify_home` reads it as neither defined nor advertised.

    A converged state performs no write: when the rebuilt configuration equals
    the one read, ``set_vpn_config`` is not called — a configuration push that
    changes nothing is still a push. Idempotent. Assertion-free; raises only on
    operational failure.

    Sibling of the private :func:`_set_advertise`, which the homing operations
    call; both keep a withdrawn subnet's entry with the flag off, and both read the current
    form of ``get_vpn_config`` (the legacy form where the driver refuses it), read ``None``
    as "no local subnet" (withdrawing writes nothing; advertising is refused,
    ``NotSupportedError``, naming the absent participation) and rebuild the record with
    ``dataclasses.replace``, so ``enabled`` passes through.
    """
    cfg = _read_config(vpn)
    if cfg is None:
        if not advertise:
            return
        raise _no_participation(subnet)
    subnets = [
        VpnSubnet(subnet=s.subnet, advertise=advertise) if s.subnet == subnet else s
        for s in cfg.subnets
    ]
    if advertise and not any(s.subnet == subnet for s in cfg.subnets):
        subnets.append(VpnSubnet(subnet=subnet, advertise=True))
    rebuilt = replace(cfg, subnets=subnets)
    if rebuilt == cfg:
        return
    vpn.set_vpn_config(rebuilt)


def verify_home(
    vlan: VlanConfig,
    target_lan: ApplianceVlans,
    target_vpn: SiteToSiteVpn,
) -> HomeVerification:
    """Appliance-side verification that *vlan* is homed on the target appliance.

    Reads (no writes): the VLAN is defined with the expected subnet/gateway, its
    subnet is advertised into the overlay, and the overlay's site peers read
    ``VpnPeerState.REACHABLE``. The verdict is stated over the site peers
    (``VpnPeerStatus.kind``): ``peers_reachable`` is at least one site record, and every
    record that may be a site reads reachable; that is, at least one record reads
    ``kind is VpnPeerKind.SITE``, and every record whose kind is ``VpnPeerKind.SITE`` or
    ``VpnPeerKind.UNKNOWN`` reads ``VpnPeerState.REACHABLE``. A ``VpnPeerKind.GATEWAY``
    record takes no part in the verdict. ``peers_reachable`` is observational — an
    empty peer list (no overlay) reads as False. The in-guest
    half (gateway reachability from the test namespace) is the plugin's
    ``verify_homing``; the caller composes the two vantage points.

    ``details.peers`` holds every record ``get_vpn_peers`` returned, in the order
    read, unchanged, the kind included; a caller that needs every tunnel, gateways
    included, reads ``details.peers``. The deprecated ``details.peer_states`` holds
    the ``VpnPeerKind.SITE`` records only: for each site name, the state its records
    share, leaving out a name whose records differ (:class:`HomeDetails`).

    - *Cannot-tell values.* The verdict acts on ``VpnPeerState.REACHABLE``; a
      record that reads ``VpnPeerState.UNKNOWN`` never counts as reachable and
      never as unreachable: it makes ``peers_reachable``
      ``False``, which says "not every record reads reachable", never "a peer is
      unreachable" (a caller that asserts unreachability reads the records'
      ``state`` for ``VpnPeerState.UNREACHABLE``). Likewise
      a ``VpnPeerKind.UNKNOWN``-kind record never counts as a site and never as a
      gateway: it never makes the verdict ``True``, and one that does not read
      ``VpnPeerState.REACHABLE`` makes it ``False``, which says "not every peer that
      may be a site reads reachable", never "a site is unreachable".
    - *The caller's choice.* The members it composes (``get_vlan``,
      ``get_vpn_config``, ``get_vpn_peers``) take no choice the capability makes
      the caller name, and the operation makes none.
    - *No mixed figures.* ``peers_reachable`` combines one field of one member
      with one meaning (each session's reachability) over the records that may be
      sites, and ``details.peers`` keeps each record as read.

    The overlay is read in the current form of ``get_vpn_config`` (the legacy form where the
    driver refuses it); a device with no participation (``None``) advertises no subnet.

    A *vlan* of another routing instance (``VlanConfig.vrf``) is refused
    (``NotSupportedError``), as in :func:`home_client`.

    Returns a :class:`HomeVerification`. The released dict (keys ``vlan_defined``,
    ``subnet_advertised``, ``peers_reachable``, ``details``) still reads through the record
    with a ``DeprecationWarning``.
    """
    _refuse_other_instance(vlan)
    defined: VlanConfig | None
    try:
        defined = _get_vlan(target_lan, vlan)
        vlan_defined = defined.subnet == vlan.subnet and defined.appliance_ip == vlan.appliance_ip
    except KeyError:
        defined = None
        vlan_defined = False

    cfg = _read_config(target_vpn)
    subnet_advertised = cfg is not None and any(
        s.subnet == vlan.subnet and s.advertise for s in cfg.subnets
    )

    peers = tuple(target_vpn.get_vpn_peers())
    may_be_sites = [p for p in peers if p.kind is not VpnPeerKind.GATEWAY]
    peers_reachable = any(p.kind is VpnPeerKind.SITE for p in peers) and all(
        p.state is VpnPeerState.REACHABLE for p in may_be_sites
    )

    return HomeVerification(
        vlan_defined=vlan_defined,
        subnet_advertised=subnet_advertised,
        peers_reachable=peers_reachable,
        details=HomeDetails(
            defined_subnet=None if defined is None else defined.subnet,
            defined_gateway=None if defined is None else defined.appliance_ip,
            peer_states=_shared_states(tuple(p for p in peers if p.kind is VpnPeerKind.SITE)),
            peers=peers,
        ),
    )


def _shared_states(peers: tuple[VpnPeerStatus, ...]) -> dict[str, VpnPeerState]:
    """For each peer name, the state its records share; a name whose records differ is left
    out (no state is derived for it, and it is not mapped to ``VpnPeerState.UNKNOWN``)."""
    states: dict[str, VpnPeerState] = {}
    differing: set[str] = set()
    for p in peers:
        if p.name in differing:
            continue
        held = states.setdefault(p.name, p.state)
        if held is not p.state:
            del states[p.name]
            differing.add(p.name)
    return states


def home_client(
    vlan: VlanConfig,
    target_lan: ApplianceVlans,
    target_vpn: SiteToSiteVpn,
    *,
    previous_lan: ApplianceVlans | None = None,
    previous_vpn: SiteToSiteVpn | None = None,
) -> None:
    """Home a client whose fixed LAN VLAN is *vlan* onto the target appliance.

    Withdraw-before-define: if a previous appliance is given, withdraw the VLAN
    there first, then define + advertise on the target. Withdraw-before-delete: the
    advertisement is withdrawn while the subnet is still local, then the VLAN
    definition is removed; withdrawal keeps the subnet's entry with
    ``advertise=False``. An admitting entry an earlier delete-then-withdraw run left
    behind is for a prefix that is no longer local, so the read does not report it and
    these operations do not clean it; it is removed on the device. Idempotent —
    re-homing to the same target updates the VLAN in place
    (``ApplianceVlans.set_vlan``) and re-advertises the subnet with no duplication.

    A *vlan* of another routing instance (``VlanConfig.vrf``) is refused
    (``NotSupportedError``) before the first write: ``VpnSubnet`` names no instance. One
    without a VLAN id is found by its name.
    """
    _refuse_other_instance(vlan)
    if previous_vpn is not None:
        _set_advertise(previous_vpn, vlan.subnet, advertise=False)
    if previous_lan is not None:
        _delete_if_present(previous_lan, vlan)
    target_lan.set_vlan(vlan)
    _set_advertise(target_vpn, vlan.subnet, advertise=True)


@dataclass
class HomeAssignment:
    """A desired home: the client's fixed VLAN on a specific target appliance."""

    vlan: VlanConfig
    target: SdwanApplianceDevice


def realize(
    assignments: list[HomeAssignment],
    all_appliances: list[SdwanApplianceDevice],
) -> None:
    """Apply a whole homing topology idempotently, enforcing single-definer.

    For each assignment: withdraw the VLAN (advertisement + definition) from every
    appliance that is NOT its target, then define + advertise on the target.
    Withdraw-before-delete: the advertisement is withdrawn while the subnet is still
    local, then the VLAN definition is removed; withdrawal keeps the subnet's entry
    with ``advertise=False``. An admitting entry an earlier delete-then-withdraw run
    left behind is for a prefix that is no longer local, so the read does not report
    it and these operations do not clean it; it is removed on the device. Safe to
    re-run; restore-to-default is this function with the default assignments. An
    assignment of a VLAN of another routing instance is refused (``NotSupportedError``)
    before the first write, as in :func:`home_client`.
    """
    for a in assignments:
        _refuse_other_instance(a.vlan)
    for a in assignments:
        for ap in all_appliances:
            if ap is a.target:
                continue
            _set_advertise(ap.vpn, a.vlan.subnet, advertise=False)
            _delete_if_present(ap.lan, a.vlan)  # neutrality: allow (an attribute, no host)
        a.target.lan.set_vlan(a.vlan)
        _set_advertise(a.target.vpn, a.vlan.subnet, advertise=True)
