# Proposal: WAN mode split

| Field | Value |
| --- | --- |
| Date | 2026-12-15 |
| Use case | `wan-mode-split` — maintainer-originated: a test reads a gateway's WAN connection, changes one part of it and puts it back, on every family, before 0.14.0 |
| Round | 3 |
| Status | `accepted with conditions` |

Revised 2026-12-25, before the first review: read again against the own-state change and the accepted
driver rules. The IPv6 part, the PPPoE password, the unknown connection name, the
removal of a connection, the interface beneath it and the uplink name were added. Round 2, of the same day, answers the first review ("Round 2 — response to
conditions"), and round 3 the second.

## Summary

`WanMode` is the request enum and the result enum of `WanConnection`, and it holds a cannot-tell
member, `UNKNOWN`. That breaks rule 2 of "The cannot-tell member". The IPv6 part has the opposite
fault: it has no such member, so one driver reports a method the device never stated. The PPPoE
password reads `None` everywhere, also where the device gives it. This proposal corrects the record
while no release carries it, says what an unknown connection name does, adds the removal of a
connection and a field for the interface beneath it, and settles the uplink name.

| Item | Subject | In 0.13.0 | Mechanism |
| --- | --- | --- | --- |
| P1 | The addressing mode: a request enum with `AS_HELD`, a result enum with `UNKNOWN`; a request record and a read record; a restore helper in `testoperations` | no | extend |
| P2 | The IPv6 part: the same split; "no IPv6 part" and "a part held switched off" are two values | no | extend |
| P3 | The PPPoE password is a `Secret`; the credentials are split into a request record and a read record | no | extend |
| P4 | `set_wan_connection` creates a connection where the family can; `remove_wan_connection` takes it away | no | extend |
| P5 | The uplink name where one interface carries several uplinks (wording) | the reads; not the naming rule | extend |
| P6 | The interface beneath a WAN connection: a field in the request and in the read | no | extend |

**Release status.** `WanMode`, `WanIpv6Mode`, `PppoeCredentials`, `WanConnectionConfig` and
`WanConnection` came with the CPE gateway archetype, which is new in 0.14.0: a search of the tag
`v0.13.0` finds none of them. P1 to P4 and P6 therefore need no deprecation period, no `@deprecated` marker
and no row in `DEPRECATIONS.md`. The reversible-writes proposal calls `WanMode` a released member (its
"Out of scope" and its note N4). That is not correct; the `GAPS.md` entry of 2026-12-13 already says so.

**Order of merging.** The reversible-writes and own-state changes are on `main`; this proposal builds
on their "Undo" and "Secrets" rules and on the request and result pairs they added. Its `feat:` PR
lands after the `feat:` PR of `docs/proposals/2026-12-24-driver-rules.md` (accepted, not yet built),
because its docstrings use two texts that change adds: the refusal grounds (P1, item 3 there) and the
error table (P7 there). No code depends on that order. The two changes edit different capability files,
except `wan_link_admin.py`, where P5 below applies P1, item 5 of that proposal.

## Items

### P1 — model and capability protocol `WanConnection`: the mode split in two

- **Item**: P1, model (`WanMode`, `WanConnectionConfig` in `testprotocols.models.cpe_gateway`),
  capability protocol (`WanConnection`, the return type of its two reads) and operation
  (`testoperations.wan_connection`).
- **Need**: rule 2 of "The cannot-tell member" (`docs/architecture/precise-types-design.md`) reads:

  > It is a member of result enums only. An enum a caller passes has no cannot-tell member;
  > where the caller may leave the choice to the device, that is an explicit member of the
  > request enum (`CpuScope.ANY`), and the request and the result are two enums
  > (`CpuScope`, `CpuCoverage`).

  `WanMode` is passed in `WanConnectionConfig.mode` to `set_wan_connection` and returned in the same
  record by `get_wan_connection` and `list_wan_connections`. On a read, `UNKNOWN` means "cannot tell".
  On a write it means "keep as held", and only for a connection that reads `UNKNOWN`: on any other it is a
  `ValueError`.

  *What goes wrong today.* A test that only changes the VLAN tag must restate the addressing mode, and
  on a PPPoE connection the password too. It cannot say "leave the mode alone". And whether a write of
  `UNKNOWN` is a `ValueError` depends on the device, while that error means that the call is wrong on
  every family (driver rules, P7).

  *What was checked.* `WanSession` holds the state read and the session reset. `WanLinkAdmin` holds the
  administrative state. No other capability writes the addressing method. Two pairs already have the
  shape proposed here: `RemoteLoginAuth` / `RemoteLoginAuthKind` and `AcsClientSwitch` /
  `AcsClientSwitchKind`.
- **Proposed design**: two enums and two records.

  ```python
  from __future__ import annotations

  from dataclasses import dataclass, field
  from enum import Enum, StrEnum

  from testprotocols.models.cpe_gateway import StaticAddressing, WanVlan


  class WanMode(StrEnum):
      """How the WAN connection is to obtain its address: the request enum. IPoE on a tagged
      uplink is ``DHCP`` or ``STATIC`` with the ``vlan`` part set.

      ``AS_HELD`` keeps the addressing method the connection holds, whatever it is, with that
      method's own parts; nothing is sent for them. It is a choice of the caller, not a
      cannot-tell member."""

      DHCP = "dhcp"
      STATIC = "static"
      PPPOE = "pppoe"
      AS_HELD = "as_held"  # keep the method the connection holds; nothing is sent for it


  class WanModeKind(StrEnum):
      """How the WAN connection obtains its address, as read: the result enum.

      ``UNKNOWN``: the device does not state how the connection obtains its address (a family
      that publishes an IP connection without its addressing method), or states a word this
      contract has no member for. A driver reports it and never picks ``DHCP`` or ``STATIC`` in
      its place (``docs/archetypes/README.md``, "Nothing picked", "Unrecognised word"). Until each
      has a member of its own, ``UNKNOWN`` also stands for two states a device does report: IPv4
      switched off, and IPv4 carried over IPv6 (DS-Lite)."""

      DHCP = "dhcp"
      STATIC = "static"
      PPPOE = "pppoe"
      UNKNOWN = "unknown"  # not stated, or no member for what is stated


  class WanKeep(Enum):
      """What a write says for a part it leaves alone: the tag, the PPPoE service name and the
      interface beneath the connection.

      A plain ``Enum``, not a ``StrEnum``: it never compares equal to a name. ``AS_HELD`` keeps
      the part as the device holds it, whatever that is; nothing is sent for it. Where nothing is
      held, as for a connection the device does not hold, it is a ``KeyError``."""

      AS_HELD = "as_held"  # keep the part as the device holds it


  class WanUnreported(Enum):
      """What a read says for a part the family does not publish, or whose place on the device is
      not established: the tag, the PPPoE service name and the interface beneath the connection.

      A plain ``Enum``, for the reason of ``WanKeep``. It never means "none": an untagged
      connection, a session that takes any service and a connection over no interface read
      ``None``. A write that carries it is malformed (``ValueError``)."""

      NOT_REPORTED = "not_reported"  # the device does not state the part


  @dataclass(frozen=True)
  class WanConnectionConfig:
      """One WAN connection as a write takes it: its *name* (the uplink name ``wan_admin`` takes
      too), its *mode* and the mode-specific parts. A part that does not apply to the mode is
      ``None``, and under ``WanMode.AS_HELD`` both ``pppoe`` and ``static`` are; a configuration
      whose parts contradict its mode is rejected before any write. *vlan* ``None`` is an untagged
      uplink, and ``WanKeep.AS_HELD`` keeps the tag as held. *ipv6* ``None`` is no IPv6 part.
      *lower_interface* is the interface the connection is to run over, by the device's own name:
      beneath the tag of *vlan*, and beneath the PPPoE client. Every request states it: a name,
      ``None`` for a connection over no interface, or ``WanKeep.AS_HELD``."""

      name: str
      mode: WanMode
      pppoe: PppoeCredentials | None = None
      static: StaticAddressing | None = None
      vlan: WanVlan | WanKeep | None = None
      ipv6: WanIpv6 | None = None
      lower_interface: str | WanKeep | None = field(kw_only=True)  # always stated


  @dataclass(frozen=True)
  class HeldWanConnection:
      """One WAN connection as the reads return it. *pppoe* is filled exactly when *mode* is
      ``PPPOE``, *static* exactly when it is ``STATIC``. *vlan* ``None`` is an untagged uplink.
      *ipv6* ``None``: the connection has no IPv6 part; one it holds switched off reads
      ``WanIpv6ModeKind.DISABLED``. Both are IPv6 off for traffic.
      *lower_interface* is the interface the connection runs over, by the device's own name:
      beneath the tag of *vlan*, and beneath the PPPoE client; ``None`` is a connection over no
      interface. A tag or an interface the device does not state is
      ``WanUnreported.NOT_REPORTED``, never ``None``.
      ``testoperations.wan_connection.restore_request`` gives the request that writes it back."""

      name: str
      mode: WanModeKind
      pppoe: HeldPppoeCredentials | None = None
      static: StaticAddressing | None = None
      vlan: WanVlan | WanUnreported | None = None
      ipv6: HeldWanIpv6 | None = None
      lower_interface: str | WanUnreported | None = field(kw_only=True)  # always stated
  ```

  The write keeps its signature. The reads change their return type:

  ```python
  from typing import Protocol


  class WanConnection(Protocol):  # extends WanSession, as today
      def set_wan_connection(self, config: WanConnectionConfig) -> None: ...

      def get_wan_connection(self, name: str) -> HeldWanConnection: ...

      def list_wan_connections(self) -> list[HeldWanConnection]: ...
  ```

  *Names.* The request enum keeps the base name and the result enum adds `Kind`, as the two pairs above.
  The request record keeps `WanConnectionConfig`, so the docstrings of `wan_link_admin` and `wan_session`
  that cite `WanConnectionConfig.name` stay. "Held" is the contract's word for what the device holds.
  `WanConnectionState` is taken by the observed session state.

  *The alternatives.*

  | Alternative | Why not |
  | --- | --- |
  | One record with `mode: WanMode \| WanModeKind` | A write of `UNKNOWN` type-checks again: rule 2 is broken in the type |
  | One generic record, `WanConnectionConfig[M]` | Type-correct, but a restore still converts. It saves one class name and adds a type parameter no other model has |
  | `mode: WanMode \| None`, `None` = keep as held | "Omission" (question 12): a missing value never means "leave as is" |
  | Leave it and record the breach, as `StpMode` | `UNKNOWN` keeps two meanings. `StpMode` waits only because it is released |

  *Not reported is not "none".* One reviewed family publishes no tag and no service name. A read there that
  gave `None` would say "untagged" and "any service", and a test of either would pass whatever the device
  holds. So the read says `WanUnreported.NOT_REPORTED`, for these two and for the interface beneath (P6). The
  request side is `WanKeep.AS_HELD`. One enum serves the three parts on each side, and they stay two enums by
  rule 2. On such a family every other value of the part, `None` included, is refused: the write could not
  be read back.

  *What `AS_HELD` covers.* `WanMode.AS_HELD` keeps the addressing method and its own parts: the PPPoE credentials and service
  name, or the static address, gateway and resolvers. The `vlan` and `ipv6` parts belong to no mode and
  are written as given, or kept with an `AS_HELD` of their own. `WanMode.AS_HELD` is accepted on every connection the device holds, also where the
  device states the mode.

  *Restore.* The mapping belongs in `testoperations` (rule C6 of the precise-types design). This is the
  helper with P2, P3 and P6 included:

  ```python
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
      mode = (
          WanMode.AS_HELD if held.mode is WanModeKind.UNKNOWN else WanMode(held.mode.value)
      )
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
      return WanIpv6(
          WanIpv6Mode(held.mode.value), held.requested_prefix_length, held.static_address
      )
  ```

  A test that changes only the tag, and puts it back:

  ```python
  def tag_and_restore(wan: WanConnection, password: Secret) -> None:
      held = wan.get_wan_connection("wan")
      wan.set_wan_connection(
          WanConnectionConfig(
              "wan",
              WanMode.AS_HELD,
              vlan=WanVlan(100),
              ipv6=WanIpv6(WanIpv6Mode.AS_HELD),
              lower_interface=WanKeep.AS_HELD,
          )
      )
      # ... the test checks the tagged uplink ...
      wan.set_wan_connection(restore_request(held, pppoe_password=password))
  ```

  *Errors.*

  | Request | Error |
  | --- | --- |
  | `AS_HELD` with a `pppoe` or `static` part; `PPPOE` without `pppoe`; `STATIC` without `static`; a part of another mode; a value that is no `WanMode` member | `ValueError`, from the arguments alone |
  | `AS_HELD` for a name the device does not hold | `KeyError`: nothing is held to keep (today a `ValueError`) |
  | A mode the family has no selector for | `NotSupportedError`, naming the mode |
  | Under `AS_HELD`, a `vlan` or `ipv6` part the family cannot write without restating the mode, or cannot hold beside the held mode | `NotSupportedError`, naming the part and the way out: state the mode |
  | A mode other than `AS_HELD` on a connection that reads `UNKNOWN` | `NotSupportedError`: the ground is "no way back" |
  | `WanUnreported.NOT_REPORTED` in a request | `ValueError`, from the arguments alone |
  | `WanKeep.AS_HELD` where nothing is held to keep: a connection the device does not hold, or a service name on a held connection that is not `PPPOE` | `KeyError`, naming what is not held |
  | A tag or a service name, `None` included, on a family that does not publish it | `NotSupportedError`: it would not read back; the way out is `WanKeep.AS_HELD` |
  | Any `set_wan_connection`, `AS_HELD` included, on a connection whose read raises | the no-acknowledgement error, naming what the read could not state |

  The fifth row: once such a mode is changed, no request restores it, since `AS_HELD` would keep the new
  mode. Removing the connection and creating it again (P4) is no way back either: a request cannot name the
  held method. It is a way out where the family can do both: the caller gets the mode asked for and gives up
  the held one knowingly. Elsewhere there is none. The message says which. In every row nothing is sent.

  *Nothing to send.* "Writing back what the read returned (`set(get())`) sends no write"
  (`docs/archetypes/README.md`, "Read and write reach") now holds through the helper, with one exception. Where the read gave the PPPoE
  password as `UNREADABLE`, the restore of an unchanged connection sends the credentials again, because the
  driver cannot compare them. The device may then end the session and dial again. A driver that
  compares the held record with the request must compare part by part: two different dataclasses are
  never equal, so the old comparison would send every restore. That holds for the credentials too (P3).

  | Part | Nothing is sent where |
  | --- | --- |
  | `mode`, `pppoe`, `static` | the request says `AS_HELD`; or the two modes have the same name and the parts are equal, addresses by value |
  | the password in `pppoe` | both sides are `CLEAR`, or both are `DEVICE_STORED`, with the same text; in every other case the driver cannot compare and sends it |
  | the service name in `pppoe` | the request says `AS_HELD`; or the two are equal |
  | `vlan` | the request says `AS_HELD`; or the two are equal |
  | `ipv6` | the request says `AS_HELD`; or both are `None`; or the two modes have the same name and the fields are equal |
  | `lower_interface` | the request says `AS_HELD`; or the two are equal, `None` included |

  *Docstring sentences.*
  - `WanMode`, `WanModeKind`, `WanKeep`, `WanUnreported`, `WanConnectionConfig`, `HeldWanConnection`: as in the block above. The
    sentence of `WanMode` that begins "It is a read value: a write may carry it only for a connection that
    reads ``UNKNOWN``" is removed, not moved.
  - `wan_connection`, module: "The configuration is one record with a mode and mode-specific parts, the
    state a separate read record" becomes "The configuration is a request record and a read record, each
    with a mode and mode-specific parts, the state a record of its own".
  - `set_wan_connection`, added: "``WanMode.AS_HELD`` keeps the addressing method and its parts, and is
    accepted on every connection the device holds. Any other mode on a connection that reads
    ``WanModeKind.UNKNOWN`` is refused per value (``NotSupportedError``): no request could restore the
    held method. The way out, where the family can create a connection, is ``remove_wan_connection`` and
    a new write, which gives up the held method and what no read reports; elsewhere there is none.
    ``WanKeep.AS_HELD`` keeps the tag, the service name or the interface beneath. On a family that
    does not publish one of them (it reads ``WanUnreported.NOT_REPORTED``), any other value of it,
    ``None`` included, is refused per value (``NotSupportedError``)."
- **Mechanism**: `extend`
  A driver alone cannot take `UNKNOWN` out of a request enum, and a defaulted field would leave the enum
  as it is. `WanConnection` owns the concern, so no new capability. No period, since nothing is released.
- **Placement**: promote (maintainer change): the enums and records in
  `testprotocols.models.cpe_gateway`, the helper in a new module `testoperations.wan_connection`.
- **Affected**: `WanConnection`, composed by `CpeGatewayDevice`. No released consumer: a 0.13.0 user
  notices nothing.
  - *Driver authors*: the two reads return `HeldWanConnection`; the write accepts `AS_HELD` and compares by
    part. Migration: "read into `HeldWanConnection`, accept `AS_HELD` on every held connection, compare the
    request with the held record part by part; report a tag, a service name or an interface beneath that the
    family does not publish as `WanUnreported.NOT_REPORTED`, and take only `WanKeep.AS_HELD` for it".
  - *Reference drivers*: 5 of 5 change the three members. Three compare whole records today. The one that
    keeps the mode as a separate device object has the most work: on a tag change under `AS_HELD` it moves the
    held address or client object, and takes its values from the device, not from the request.
  - *Exports and tests*: `models/__init__.py` exports `WanModeKind`, `WanKeep`, `WanUnreported` and
    `HeldWanConnection`; P2 and P3 add theirs.
    `test_cpe_gateway_models.py`: the `WanMode` row (l.21) changes and a `WanModeKind` row is added;
    `HeldWanConnection` joins the frozen-record list (l.76), the field-order test (l.106, where
    `WanConnectionConfig` gains `lower_interface` at the end, with no default) and the re-export
    list (l.155). `test_unambiguous_members.py` l.2884: the pin of the removed sentence is replaced by pins
    of the new ones. New tests cover `restore_request`: every member, both password cases, `UNKNOWN`, and
    `NOT_REPORTED` for each of its three parts, and an
    IPv6 part of `None` and of `DISABLED`, each to its own. `WanKeep` and `WanUnreported` are plain `Enum`s: the
    module docstring names them as exceptions beside `Weekday`, and a test of their own pins them, since
    `test_closed_sets` takes `StrEnum`s only.
- **Neutrality evidence**: the reviewed-family list of the CPE gateway
  (`docs/architecture/cpe-gateway-protocol-design.md`). The cells are what the reference drivers do.

  | Family | Reads `UNKNOWN` for | Writes a mode change | `vlan` and `ipv6` with the mode kept |
  | --- | --- | --- | --- |
  | OpenWrt | a protocol with no member | yes | both |
  | prplOS | a mode word with no member | yes | both |
  | RDK-B | IPv4 switched off; a source word with no member | yes | both |
  | FRITZ!OS | every IP connection; every PPP type but the routed one | no, refused per value | refused per value |
  | RouterOS | never: the mode is which object carries the connection | yes | both, by moving the held object |

  | Family | The tag | The service name |
  | --- | --- | --- |
  | OpenWrt, prplOS, RDK-B, RouterOS | published | published |
  | FRITZ!OS | not published: no action of the WAN services reads or writes one | not published: "Not supported, returns “”" (`TR-064_WAN_PPP_Connection`, `GetInfo`) |

  The states that read `UNKNOWN` by deferral: IPv4 switched off on RDK-B and prplOS (`none`), DS-Lite on
  prplOS (`dslite`).

  4 of 5 can fail to state the mode, all four for a device word with no member. All 5 can keep the held
  mode by sending nothing for it, so `AS_HELD` can be implemented everywhere. The refusal over `UNKNOWN`
  is new on 3 (OpenWrt, prplOS, RDK-B); FRITZ!OS refuses every mode change already.

### P2 — model `WanIpv6`: the IPv6 mode split in two

- **Item**: P2, model (`WanIpv6Mode`, `WanIpv6`).
- **Need**: `WanIpv6Mode` has no cannot-tell member, and one enum serves the request and the read. A
  driver that cannot tell the method must then raise, which hides the whole connection, or pick one. One
  reference driver picks: it reports `DHCPV6_PD` for any connection that has an IPv6 address, so a test
  that asserts prefix delegation passes on a connection that uses SLAAC. The record that would carry the
  result type is made in P1; after the release its field could change only with a deprecation.

  A second fault: `None` and `DISABLED` are both read as "IPv6 is off", and nothing says how they differ.
  Two drivers write both to one device value, and two raise over a part that is held switched off.
- **Proposed design**:

  ```python
  class WanIpv6Mode(StrEnum):
      """How the connection is to obtain its IPv6 address and prefix: the request enum.

      ``DISABLED`` switches off the IPv6 part the connection holds and keeps it; to have no IPv6
      part, the connection's *ipv6* is ``None``. ``AS_HELD`` keeps the IPv6 part the connection
      holds, whatever it is; nothing is sent for the method."""

      DISABLED = "disabled"  # switch the held part off, and keep it
      DHCPV6_PD = "dhcpv6_pd"
      SLAAC = "slaac"
      STATIC = "static"
      AS_HELD = "as_held"  # keep the IPv6 part the connection holds


  class WanIpv6ModeKind(StrEnum):
      """How the connection obtains its IPv6 address and prefix, as read: the result enum.

      ``UNKNOWN``: the device does not state the method, or does not state whether IPv6 is
      configured at all, or states a word this contract has no member for. An IPv6 address in use
      does not say how it was obtained, and a word that names only the link the method runs over
      does not either: a driver reports ``UNKNOWN`` and never picks a method. Until each has a
      member of its own, ``UNKNOWN`` also stands for two states a device does report: IPv6 in a
      tunnel, and a DHCPv6 address without a prefix.

      ``DISABLED``: the connection holds an IPv6 part that is switched off. A connection with no
      IPv6 part has *ipv6* ``None``. Both are IPv6 off for traffic: a test that asserts "off"
      accepts both. ``DISABLED`` does not name the method the part has: a test that writes a
      method over it cannot restore the earlier one through the contract."""

      DISABLED = "disabled"  # a part is held, switched off
      DHCPV6_PD = "dhcpv6_pd"
      SLAAC = "slaac"
      STATIC = "static"
      UNKNOWN = "unknown"  # not stated, or no member for what is stated


  @dataclass(frozen=True)
  class WanIpv6:
      """The connection's IPv6 part as a write takes it. *requested_prefix_length* is ``None``
      unless the mode is ``DHCPV6_PD`` and a length is requested; *static_address* is required
      under ``STATIC`` and ``None`` otherwise. Under ``AS_HELD`` and ``DISABLED`` both are
      ``None``."""

      mode: WanIpv6Mode
      requested_prefix_length: int | None = None
      static_address: str | None = None


  @dataclass(frozen=True)
  class HeldWanIpv6:
      """The connection's IPv6 part as the reads return it. *requested_prefix_length* is ``None``
      unless the mode is ``DHCPV6_PD`` and a length is requested. *static_address* is ``None``
      unless the mode is ``STATIC``, and also under ``STATIC`` where the device states no
      address."""

      mode: WanIpv6ModeKind
      requested_prefix_length: int | None = None
      static_address: str | None = None
  ```

  *Two values for "off".* `ipv6=None` is "the connection has no IPv6 part", and `DISABLED` is "a part is held
  and switched off", in both records. The read hides neither. A family that has only one of the two states
  reads that one.

  | The request | Over a part in use | Over a part held off | Over no part |
  | --- | --- | --- | --- |
  | `None` | the part is removed, settings no read reports included; the driver states the loss | the same | nothing is sent |
  | `DISABLED` | the part is switched off and keeps its settings | nothing is sent | `KeyError`: there is nothing to switch off |
  | a method | the part takes the method | the part takes the method and is switched on | the part is created |

  - *A family that cannot hold the state asked for* refuses it per value (`NotSupportedError`), naming the
    other value as the way out. It never writes one as the other: "A write never accepts a value it cannot
    make read back: such a value is refused per value …, never dropped, rounded or substituted" ("Reads back",
    `docs/archetypes/README.md`), and the driver rules name the same ground, *round trip* (P1, item 3). So the
    answer is one for all families, and the driver's docstring states which values the family has.
  - *`DISABLED` over no part* names no method, so there is no part a driver could create without choosing one.
  - *A test that asserts "IPv6 is off"* accepts both values:
    `held.ipv6 is None or held.ipv6.mode is WanIpv6ModeKind.DISABLED`.
  - *What does not come back.* A test that writes a method over a held-off part and then writes `DISABLED` back
    has the part off again, but with the new method: the read did not name the earlier one. And `None` over a
    held-off part cannot be undone by `DISABLED`. The first is recorded in `GAPS.md`.

  *The caller must choose.* `ipv6=None` takes the IPv6 part away. To leave IPv6 alone, a request says
  `WanIpv6(WanIpv6Mode.AS_HELD)`. It is needed for the restore: a part that reads `UNKNOWN` has no other
  request that keeps it, and "Omission" forbids that `None` means it.

  *`AS_HELD` keeps the method, not the wiring.* Where the IPv6 part is a device object tied to the
  connection's interface, a write that moves the connection to a tagged interface moves that object with
  it. The method and its values stay as held.

  *Errors.* The table of P1 holds for the IPv6 part, with these cases:

  | Request | Error |
  | --- | --- |
  | `AS_HELD` or `DISABLED` with a length or an address; `STATIC` without an address | `ValueError`, from the arguments alone |
  | `AS_HELD` for a name the device does not hold | `KeyError` |
  | `DISABLED` where no IPv6 part is held, a new connection included | `KeyError`, naming the IPv6 part |
  | `None` or `DISABLED`, on a family or for a method that does not have that state | `NotSupportedError`: it would not read back; the way out is the other value |
  | A method over a held-off part, where the family could not hold that method switched off | `NotSupportedError`: no way back |
  | Anything but `AS_HELD`, `None` and `DISABLED` included, over a part that reads `UNKNOWN`, or `STATIC` with no address | `NotSupportedError`: no way back; the way out is that of P1 |
  | `AS_HELD` where the held part cannot stand beside the requested mode | `NotSupportedError`, naming both |

  *Settled scope.* Methods a device names and the enum lacks (IPv6 in a tunnel, a DHCPv6 address
  without a prefix) read `UNKNOWN` until after 0.14.0. So do the WAN modes of P1 in the same position
  (IPv4 switched off, DS-Lite). Rule 1 of "The cannot-tell member" asks for a member of its own for each, so
  this is a stated exception to it (decision 10; "Decisions reopened"). Adding a member to a result enum later
  breaks no record and no signature, and until then the two docstrings name the states.

  *Docstring sentences*: as in the block. `set_wan_connection`, added: "``WanIpv6Mode.AS_HELD`` keeps
  the IPv6 part. ``None`` removes it, and ``WanIpv6Mode.DISABLED`` switches it off and keeps it; a family
  that cannot hold the one or the other refuses it per value (``NotSupportedError``), and ``DISABLED`` where
  no part is held raises ``KeyError``. Any other IPv6 part, ``None`` included, over one that reads ``UNKNOWN``, or ``STATIC``
  with no address, is refused per value (``NotSupportedError``): no request could restore it. The way
  out is the same as for the mode."
- **Mechanism**: `extend`
  The same reasons as P1. An `UNKNOWN` in the present enum would repeat the breach P1 removes.
- **Placement**: promote, beside `WanIpv6Mode`.
- **Affected**: the same three members on 5 of 5 reference drivers; no released consumer. Migration for
  driver authors: "report `WanIpv6ModeKind.UNKNOWN` where the device does not state the method, where the
  driver raised or named one; report a part that is held switched off as
  `WanIpv6ModeKind.DISABLED`, where the driver raised or gave `None`, and `None` only where there is no part;
  on a write remove the part for `None`, switch it off for `DISABLED`, and refuse the one of the two that the
  family cannot hold". `test_cpe_gateway_models.py`: the enum row (l.22) gains `AS_HELD`, a
  `WanIpv6ModeKind` row is added, and the frozen-record list (l.75) gains `HeldWanIpv6`. `models/__init__.py` exports `WanIpv6ModeKind` and `HeldWanIpv6`.
- **Neutrality evidence**: as the reference drivers read it.

  | Family | IPv6 method today | With this item |
  | --- | --- | --- |
  | FRITZ!OS | `DHCPV6_PD` for any IPv6 address, `None` without one; the method is not published | `UNKNOWN`, with an address or without |
  | RDK-B | the source words `DHCP` and `PPP` both read `DHCPV6_PD`; another word raises | `PPP` and any other word read `UNKNOWN` |
  | prplOS | `ppp6` reads `SLAAC`; another word raises | a word with no member reads `UNKNOWN`; `ppp6`: see the check below |
  | OpenWrt | a tunnel protocol on the IPv6 interface raises, and a write replaces it | reads `UNKNOWN`; replacing it is refused |
  | RouterOS | the object that carries it: a DHCPv6 client (always `DHCPV6_PD`) or an address (`STATIC`) | the same, but a client that requests no prefix reads `UNKNOWN` |

  | Family | No IPv6 part | A part held switched off | Today | With this item |
  | --- | --- | --- | --- | --- |
  | OpenWrt | no companion interface | a companion held `disabled '1'`, which netifd does not create (`config.c`, l.169 to l.171) | `None` and `DISABLED`; a write of `DISABLED` over none makes a companion with a method the driver chose | both values, read and written; `DISABLED` over none is a `KeyError` |
  | RouterOS | no DHCPv6 client or address | either one held `disabled` | `None`; a held-off one raises | both values, read and written |
  | prplOS | `IPv6Mode` `none` | `static` with the address's `Enable` false (`ip-manager-ipv6addr.odl`, l.33 to l.38); no other mode has such a switch in the reviewed pages | `None`; the held-off address raises | both values are read. `DISABLED` is written over a static address only. Over a held-off one `STATIC` is sent, and another method is refused |
  | RDK-B | not held: `IPv6Source` always has one of `Static`, `DHCP`, `PPP` and `SLAAC` (`RdkWanManager_v2.xml`, l.483 and l.484) | an `IP.Mode` without IPv6, the source word staying as it is | `None`; both are written as `IPv4 Only` | `DISABLED`, read and written; `None` is refused |
  | FRITZ!OS | not published (check 2) | not published | `None` where no address is in use | `UNKNOWN`; only `AS_HELD` is taken |

  The states that read `UNKNOWN` by deferral: IPv6 in a tunnel on OpenWrt, a DHCPv6 client that requests an
  address only on RouterOS.

  *Device checks.* (1) RDK-B `PPP` and prplOS `ppp6` name the link, and the two drivers read them as two
  different methods: which method does each stand for? Until a document says so, both read `UNKNOWN`, and
  a write that would only read back as `UNKNOWN` is refused. (2) FRITZ!OS documents an IPv6 connection
  status with the word `Unconfigured`: does it say that IPv6 is off, and is a method held
  then? The answer says whether `None` or `DISABLED` is read there. (3) prplOS: does a static address whose
  `Enable` is false leave the connection without IPv6?

### P3 — models `PppoeCredentials`, `HeldPppoeCredentials`: the password is a `Secret`

- **Item**: P3, model (`PppoeCredentials.password`; `HeldPppoeCredentials`, new).
- **Need**: the docstring says that the password is ``None`` on every read because "no family returns a
  stored secret". That is not true: one reviewed family keeps it as a plain option, and its driver reads
  it and drops it. So a test cannot put back a PPPoE connection it changed, even where the device gave
  everything needed. The README rule "Secrets" already says how a read gives a secret, and the docstring of
  `Secret` names the PPPoE password as a later user.
- **Proposed design**:

  ```python
  from dataclasses import field


  @dataclass(frozen=True)
  class PppoeCredentials:
      """The PPPoE session's credentials as a write takes them. *password* is a ``Secret`` in the
      form ``CLEAR`` or ``DEVICE_STORED``. A family with no input form for stored text refuses
      ``DEVICE_STORED`` per value (``NotSupportedError``); ``UNREADABLE`` is malformed
      (``ValueError``). A caller who does not have the password keeps the held credentials with
      ``WanMode.AS_HELD``. *password* is left out of ``repr``. *service_name* is ``None`` when the
      session accepts any access concentrator's service; ``WanKeep.AS_HELD`` keeps the held
      one."""

      username: str
      password: Secret = field(repr=False)
      service_name: str | WanKeep | None = None


  @dataclass(frozen=True)
  class HeldPppoeCredentials:
      """The PPPoE session's credentials as the reads return them. *password* is a ``Secret`` in
      the form the family gives it (``CLEAR``, ``DEVICE_STORED`` or ``UNREADABLE``), and is left
      out of ``repr``. *service_name* is ``None`` when the session accepts any access
      concentrator's service, and ``WanUnreported.NOT_REPORTED`` where the family does not publish
      it. ``testoperations.wan_connection.restore_request`` gives the credentials that write them
      back."""

      username: str
      password: Secret = field(repr=False)
      service_name: str | WanUnreported | None = field(kw_only=True)  # always stated
  ```

  *Two records.* A type checker now rejects `NOT_REPORTED` in a write and `AS_HELD` in a read, as for `vlan`
  and `lower_interface`. The restore converts the service name in any case, so one record would save nothing.

  *The password means the same in both.* `Secret` stays one type for the request and the read, the recorded
  exception to rule 2 ("The cannot-tell member", 2026-12-11): a password the read gave as `CLEAR` or
  `DEVICE_STORED` is the very value the request takes, with nothing converted. `UNREADABLE` appears on a read
  only and is malformed on a write.

  *A write away from `PPPOE`* is sent whatever form the password has. The way back is the `PPPOE` write,
  with the password as read or as the caller supplies it, as for a removed AAA server
  (`AaaClient.add_server`).

  *Docstring sentences.* In `set_wan_connection`, "``PppoeCredentials.password`` is required on a write
  and ``None`` on every read: the written value is confirmed by ``get_wan_state`` showing
  ``WanStatus.CONNECTED`` after ``AUTHENTICATING``." becomes "The PPPoE password is confirmed by
  ``get_wan_connection`` where the read gives it in the form written, and otherwise by ``get_wan_state``
  showing ``WanStatus.CONNECTED`` after ``AUTHENTICATING``." In the two reads, "every secret ``None``"
  becomes "the PPPoE password in the form the family gives it (``Secret``)". In `Secret`, "so that later
  secrets (a Wi-Fi passphrase, a PPPoE password) take it" becomes "the PPPoE password among them, and a
  Wi-Fi passphrase later".
- **Mechanism**: `extend`
  A retype of an unreleased field, and the split that P1 makes for the connection. A second, optional field beside the text would give two places for one
  password.
- **Placement**: promote. `Secret` exists; the read record sits beside `PppoeCredentials`.
- **Affected**: 5 of 5 reference drivers, in the read and the write; no released consumer. Migration:
  "pass `Secret(SecretForm.CLEAR, text)`; fill the password from the read, `UNREADABLE` where the read
  gives no form a write can take; return `HeldPppoeCredentials` from the reads, with `service_name` stated".
  `test_secret_fields_repr.py` (l.44 and l.89 to l.96) builds the record with a `Secret`, and covers
  `HeldPppoeCredentials` too. `models/__init__.py` exports it, and the frozen-record list of
  `test_cpe_gateway_models.py` gains it.
- **Neutrality evidence**:

  | Family | What a read gives | Form |
  | --- | --- | --- |
  | OpenWrt | a plain option, handed as it is to the PPP daemon (`ppp.sh`) | `CLEAR` |
  | RouterOS | a sensitive parameter: left out of a plain print, shown in clear with `show-sensitive` | `CLEAR` if the interface the driver uses can ask for it; `UNREADABLE` until checked |
  | FRITZ!OS | a set action only (`SetPassword`) | `UNREADABLE` |
  | prplOS, RDK-B | a writable parameter; what a read of it returns is not established | `UNREADABLE` until checked |

  *Device checks.* RouterOS: does the REST read return the password when asked to? prplOS and RDK-B: what
  does a read of the parameter return?

### P4 — capability protocol `WanConnection`: creating and removing a connection

- **Item**: P4, capability protocol (`WanConnection.set_wan_connection`, docstring;
  `WanConnection.remove_wan_connection`, new).
- **Need**: "Write the connection *config* under its ``name``" does not say what an unknown name does. Two
  reference drivers create the connection and three raise `KeyError`. A misspelt name is found by one
  test and makes a second connection in another. And no member takes a connection away, so what such a test
  created stays on the device, against the "Undo" rule. The first half is met in part: a misspelt name in a
  request that names an interface still creates a second connection on those two families, and can now be
  removed.
- **Proposed design**: added to `set_wan_connection`:

  > A name the device does not hold is created where the family can create a connection under it, and raises
  > ``KeyError`` otherwise; ``remove_wan_connection`` takes a created connection away. A write that creates
  > states the interface beneath (``lower_interface``). ``AS_HELD``, for any part, raises ``KeyError`` for such a name in every family: nothing is held to keep.

  Every write states `lower_interface` (P6), so a misspelt name in a write that says `AS_HELD` for it creates
  nothing, on any family. A created connection is one the reads then report. The driver's
  docstring states what a name must meet (on one family, an entry in the WAN zone). The new member:

  ```python
  class WanConnection(Protocol):  # the member added
      def remove_wan_connection(self, name: str) -> None:
          """Remove the connection *name*; paired read ``list_wan_connections``.

          The removal takes the connection whole, settings no read reports included: its PPPoE
          client with the credentials, its DHCP client, its static address, default route and
          resolvers, its IPv6 part, and the tagged interface that carries its ``vlan``. It is
          refused only where the family cannot remove the connection, or where the result would
          not read back. Every object that answers to *name* is removed.

          What is not the connection's own stays: the interface beneath it, a tagged interface
          something else uses, the entry of the connection's name in a firewall zone or an
          interface list, and every route, rule or service that names the connection. None of them
          blocks the removal; what the device then does with them is its reaction.

          A connection whose read raises is removed all the same: the removal needs its name only.
          Writing a found record back (``set_wan_connection``) creates the connection again, over
          the interface it was on, with what the record states. Settings no read reports are not
          restored. A connection whose read gave its method or its IPv6 method as ``UNKNOWN``, or
          a part as ``NOT_REPORTED``, cannot be created again from that read; nor can an IPv6 part
          that was held switched off: such a connection is created with *ipv6* ``None``.

          The driver does not check what runs over the connection. Removing the one the test itself
          reaches the device over can cut off that access, and the acknowledgement with it.

          Raises ``KeyError`` if the device holds no connection *name*. A family that cannot create
          a connection refuses the member whole (``NotSupportedError``, nothing sent).

          A removal rejected at any step raises naming the step; the driver puts nothing back. The
          state is then the as-found connection where the family commits atomically, otherwise the
          steps applied before the rejection: parts of the connection may be left that no read
          reports. The driver's docstring states the order of its steps."""
          ...
  ```

  *Why the zone entry stays.* The list belongs to another function, and creating a connection does not write
  it. On the family that creates only names the WAN zone lists, taking the entry away would also make it
  impossible to create the connection again.

  *What the way back covers.* The record states the interface beneath the connection, or that there is none
  (P6), so a removed connection written back from its earlier read returns where it was, with its tag, method, addresses and
  IPv6 part. What still does not come back:

  | Lost | What the caller can do |
  | --- | --- |
  | Settings no read reports: the MTU, further options of the client or of the tagged interface, an IPv6 part's place on another interface than the connection's | nothing through the contract |
  | The name of a tagged interface that the driver did not name | nothing; the driver makes one under its own name, and a rule that named the old one does not find it |
  | The PPPoE password, where the read gave `UNREADABLE` | pass it to `restore_request` |
  | The administrative state, which this record does not hold | `WanLinkAdmin` |
  | An IPv6 part that read `DISABLED` | write the request with `ipv6=None` (`dataclasses.replace`); with `DISABLED` the write raises `KeyError` |
  | The whole connection, where the read gave a method as `UNKNOWN`, a `STATIC` IPv6 part with no address, or a part as `NOT_REPORTED` | do not remove it: the write back raises `KeyError` |

  That is the stated loss of a removal (driver rules, P1, items 3 and 7), and no ground to refuse. A test
  that wants its found connection back unchanged changes it with `set_wan_connection`, and removes only
  what it created.
- **Mechanism**: `extend`
  The sentence is a promise of the member, so a driver cannot make it alone. The removal needs a member: no
  value of the record means "no such connection", and `WanLinkAdmin` only switches a connection off.
- **Placement**: promote, on the core protocol, as a documented unsupported case where a family lacks it. 2 of 5
  reviewed families support it, below the core threshold ("The evidence bar",
  `docs/archetypes/README.md`). A tier of one member would put the removal apart from the write that creates.
- **Affected**: `WanConnection`, composed by `CpeGatewayDevice`. No released consumer.
  - *Driver authors*: every implementer of `WanConnection` adds the member. A family that cannot create a
    connection adds the stub, with its framework's own error:

    ```python
    class StubWanConnection:
        def remove_wan_connection(self, name: str) -> None:
            raise NotSupportedError("remove_wan_connection: this family creates no WAN connection")
    ```

  - *Reference drivers*: 2 of 5 implement the removal, 3 add the refusal. The writes already create or raise as
    above, apart from the `KeyError` for `AS_HELD` and the interface, which the 2 now take from the request (P6).
  - *Tests*: `test_cpe_gateway_templates.py` (l.18 and l.71) lists the member; a test pins its docstring.
- **Neutrality evidence**:

  | Family | An unknown name | Removal |
  | --- | --- | --- |
  | OpenWrt | created where the WAN firewall zone lists it | deletes the interface section, its IPv6 companion and its own tag section, in one commit; `uci delete` takes a whole section (`cli.c` l.526, `list.c` l.550) |
  | RouterOS | the connection's objects are created | deletes each object, one request each: `DELETE` on a record's URL is the console's `remove` (RouterOS Manual, REST API, "Change the configuration") |
  | prplOS, RDK-B, FRITZ!OS | `KeyError` | refused whole: the reference drivers create no connection, and no reviewed page was found that shows a removal |

  A rejected removal leaves the found connection on OpenWrt, whose steps are staged and committed once. On
  RouterOS the requests before the rejection stand; its driver states the order of the steps, and what is
  left between them, in a `lossy:` line, for the removal and for a move to another interface (P6), as it does
  for a change of mode.

  *Device checks.* OpenWrt: does the reload after the commit take the removed interface down? RouterOS: what
  becomes of a tagged interface's entry in the WAN interface list when the tagged interface is removed?

### P5 — capability protocols `WanUplinks`, `WanLinkAdmin`: the uplink name

- **Item**: P5, capability protocols (`WanUplinks`, module docstring; `WanLinkAdmin`, both members), and
  question 12, *Identity*, of `docs/proposals/README.md`. Wording only.
- **Need**: the uplink name is "the device's own key for the WAN interface". On one reviewed appliance
  family an interface can carry several uplinks, each with its own address, next hop, VLAN and key. Two
  uplinks then have one name. The read fails for the whole device, and no driver can do better, because the
  contract fixes the name to the interface. A driver that changes its names after the release breaks its
  users, so the wording comes first.
- **Proposed design**: in `testprotocols.wan_uplinks`, the sentence "the uplink name is the name
  ``get_uplinks()`` reports for the uplink, the device's own key for the WAN interface, and every member
  that takes or returns an uplink uses that name" becomes:

  > the uplink name is the name ``get_uplinks()`` reports for the uplink, the device's own key for the
  > uplink, and every member that takes or returns an uplink uses that name. Where an interface carries one
  > uplink, that key is the interface's name. Where an interface carries several, each is named by the
  > device's own key of that uplink, never by a label. The name of an uplink therefore changes when a second
  > uplink joins its interface, and changes back when it is alone again: a name read before such a change is
  > read again after it.

  An uplink alone on its interface keeps the name it has today.

  *Members keyed by the interface.* The next sentences stay: where a driver cannot translate one to one, a
  write is refused and a read fails. That covers a steering rule or a NAT rule that names only the
  interface. One sentence is added: "The administrative switch is the exception (``WanLinkAdmin``)."

  *`WanLinkAdmin`.* "Bring down the WAN interface named *uplink*." becomes "Bring down the uplink named
  *uplink*.", and likewise for `bring_wan_up`. Added to both:

  > Where the device holds a switch for the uplink alone, that switch is written. Where the switch is the
  > interface's and the interface carries several uplinks, the write is sent and acts on all of them: each
  > reads the switch in ``admin_enabled``, and the driver's docstring says so.

  This is the "Shared-object scope" rule as the driver rules state it (P1, item 5 there): a shared setting is
  written, not refused for its reach. So a test cannot take down one of two such uplinks on that family,
  and it sees this in the read. `bring_wan_up` is the way back for all of them.

  *Question 12, Identity*: "an uplink is the interface the device names" becomes "an uplink is the interface
  the device names, or the uplink's own key where one interface carries several". The rest of the sentence,
  on labels, stays.

  *The driver work is separate.* A driver may keep failing the read for an interface with several uplinks,
  naming it, and says so in its docstring. The `feat:` PR records this in `GAPS.md`; its trigger is a test
  bed with such an interface, and the entry lists each device check below that is not yet answered.
- **Mechanism**: `extend`
  The present sentence fixes the name, so a driver cannot depart from it alone. No member and no field:
  this is a change of the wording of a released rule. It is made at once, since every uplink reported today
  keeps its name, so no consumer has two readings to bridge.
- **Placement**: promote.
- **Affected**: the three texts; three phrases that call the uplink an interface (`nat_rules.py`, l.242;
  `models/router.py`, `UplinkTranslation` and `OutboundNatRule`); the pin in `test_unambiguous_members.py`,
  l.252; the changelog row on the uplink name. A 0.13.0 user notices nothing: every uplink reported today
  keeps its name. A driver author has nothing to change where an interface carries one uplink.
- **Neutrality evidence**: of the 5 SD-WAN appliance families (Meraki MX, FortiGate, Prisma SD-WAN,
  Catalyst SD-WAN, VeloCloud), VeloCloud shows the case. Its guide lets an operator attach user-defined WAN
  overlays to an interface, among other reasons for a VLAN tag or another public address, and its API gives
  each link a `logicalId` and an `internalId` beside its `name`. Its documented switch is on the interface
  ("Interface Enabled"). On the CPE gateway the uplink name is the connection's name, and nothing changes.

  *Device checks.* VeloCloud: does the API list a second overlay as a second link on the same interface?
  Which of the two keys stays the same when the overlay is edited? Does a link have a switch of its own?

### P6 — models `WanConnectionConfig`, `HeldWanConnection`: the interface beneath the connection

- **Item**: P6, model (`lower_interface` in both records, with `WanKeep` and `WanUnreported` of P1).
- **Need**: no record says which interface a WAN connection runs over. A test that removes a connection
  cannot create it again where it was. And a write that creates one leaves the place to the driver: one
  reference driver takes the first Ethernet port of the WAN list, the other creates a connection over no
  interface at all, which cannot carry a tag. Neither tells the caller. "Nothing picked"
  (`docs/archetypes/README.md`) asks for the opposite.

  *What was checked.* `port_status` reports ports, not which one a connection uses. `WanUplinks` and
  `WanLinkAdmin` name the connection, not what is beneath it.
- **Proposed design**: the field and the enums are in the blocks of P1. The place is a setting of the
  connection, so it is read and written with it.

  | | In the read | In the request |
  | --- | --- | --- |
  | a name | the connection runs over this interface | put the connection on this interface |
  | `None` | the connection runs over no interface | put the connection on no interface |
  | an enum member | `NOT_REPORTED`: the device does not state the interface | `AS_HELD`: keep the connection where it is |

  `None` has one meaning, the same in both records, as an untagged `vlan` has. Neither record has a default.
  In the request the caller states a name, `None` or `AS_HELD`, as with the switch of `Tr069Client.set_acs`:
  "Omission" (question 12) forbids that a missing value means "leave as is". In the read a driver that does
  not know the interface must say so. `AS_HELD` does not mean "the device chooses" for a new connection: it is
  a `KeyError` there, as for the mode. So a caller who creates states the place, and no driver picks one.

  A plain change, and a new connection:

  ```python
  def to_dhcp_and_second_connection(wan: WanConnection) -> None:
      wan.set_wan_connection(
          WanConnectionConfig("wan", WanMode.DHCP, lower_interface=WanKeep.AS_HELD)
      )
      wan.set_wan_connection(WanConnectionConfig("wan2", WanMode.DHCP, lower_interface="eth2"))
  ```

  As before, a request that leaves out `vlan` and `ipv6` asks for an untagged connection with no
  IPv6 part.

  *Which name.* The device's own name of the interface, never a label or a description. For a port it is
  the name `port_status` gives.

  | The connection | What `lower_interface` names |
  | --- | --- |
  | untagged | the interface it runs over; `None` where there is none |
  | with `vlan` | the interface beneath the tag; the tagged interface itself is not named, `vlan` states it |
  | `PPPOE` | the interface the PPPoE client runs over, not the PPP interface; with `vlan`, the one beneath the tag |
  | over a bridge or a bond | the bridge or the bond, one interface with one name; its members are not listed (`L2Bridge` reads those of a bridge) |
  | over several interfaces that no single interface joins | none: the read raises naming them ("Ambiguous object") |

  *A write that changes it* moves the connection, with its tag and its IPv6 part. Its administrative state
  goes with it, as on a change of the tag. The interface it leaves stays as it is, and so does a tagged
  interface something else uses.

  *Errors*, beside those of P1. In every row nothing is sent.

  | Request | Error |
  | --- | --- |
  | An empty name | `ValueError` |
  | `AS_HELD` for a connection the device does not hold | `KeyError`, naming the connection |
  | An interface the device does not hold | `KeyError`, naming the interface. A family whose configuration may name an absent interface takes the name, and its driver says so |
  | A name or `None`, on a family that states no such interface or has no documented form to write it | `NotSupportedError`: no documented form; the way out is `AS_HELD` |
  | `None`, on a family whose connections always run over an interface | `NotSupportedError`: no documented form |
  | `None` with a tag in `vlan` | `ValueError`: there is nothing to tag |
  | A tag in `vlan` with `AS_HELD`, or `AS_HELD` for the tag with `None`, where the result would be a tag over no interface | `NotSupportedError`; the way out is to name an interface, or to leave the tag out |
  | The name of a tagged interface | `NotSupportedError`: it would read back as another name and a tag; the way out is to name the interface beneath and state the tag in `vlan` |
  | An interface on which the reads would not report the connection | `NotSupportedError`: it would not read back; the message says which interfaces qualify |

  *Docstring sentences.* the enums and the two records: as in the blocks of P1.
  `set_wan_connection`, added: "``lower_interface`` moves the connection to the named interface, its tag
  and IPv6 part included; ``None`` leaves it over no interface, and ``WanKeep.AS_HELD`` keeps the one it is
  on. Every request states one of the three. A family that states no such interface takes ``AS_HELD`` only
  (``NotSupportedError`` otherwise)." In the module docstring, the "In
  scope" list "(mode, credentials, static addressing, tag, IPv6 part)" becomes "(mode, credentials, static
  addressing, tag, IPv6 part, the interface beneath)".

  *The alternatives.*

  | Alternative | Why not |
  | --- | --- |
  | `None` = keep in the request, or "not reported" in the read | Two meanings in one value, since a connection can run over no interface |
  | A member "the device chooses" | No reviewed family has such a setting; the choice would be the driver's |
  | The name in `WanVlan` | An untagged connection has a place too |
  | The path of interfaces, tag and PPP included | Repeats `vlan` and `mode`, and can contradict them |
- **Mechanism**: `extend`
  A driver has no place to report the name. The record owns the concern, so no new capability.
- **Placement**: promote, on the core records. 2 of 5 reviewed families state and write it, which is what
  "Visibility" (question 12) asks of a field; the others report `NOT_REPORTED` and
  take `AS_HELD` only.
- **Affected**: `WanConnection`, composed by `CpeGatewayDevice`. Both records are new after 0.13.0: a
  0.13.0 user changes nothing.
  - *Driver authors*: "state `HeldWanConnection.lower_interface` in every read: the name, `None` where the
    connection runs over no interface, `NOT_REPORTED` where the family does not state it; write a name or
    `None`, or refuse it; for a new connection take the interface from the request, and raise `KeyError` for
    `AS_HELD`; every request you build states `lower_interface`, `AS_HELD` where nothing should move".
  - *Reference drivers*: 2 of 5 read and write it, and stop choosing a place. The other 3 take `AS_HELD` only.
  - *Tests*: `test_cpe_gateway_models.py` pins that the field is keyword-only and has no default, in both
    records.
- **Neutrality evidence**:

  | Family | What the device holds | Read | Written |
  | --- | --- | --- | --- |
  | OpenWrt | the interface section's `device`, one name, or the older `ifname` (netifd `interface.c`, l.65, l.67 and l.966 to l.970); beneath a tag, the `ifname` of the `8021q` device | the name; `None` where the section holds neither | yes, as `device`; `None` takes the option away |
  | RouterOS | the `interface` of the DHCP client ("Interface the DHCP client runs on."), of the address or of the PPPoE client; beneath a tag, the `interface` of the VLAN interface | the name; a PPPoE client can hold several: raises | yes; for `DHCP` and `STATIC` only an interface in the WAN interface list, since the reads report no other; `None` is refused: the client's `interface` is mandatory |
  | RDK-B | the WAN manager's interface has two writable strings, `Name` and `BaseInterface` (`RdkWanManager_v2.xml`, l.219 and l.231); the page does not say which one names the port | `NOT_REPORTED` until checked | refused until checked |
  | prplOS | an IP interface refers to the one beneath by a path, `LowerLayers`, which is writable; how the WAN manager's own interface refers to it is not established | `NOT_REPORTED` until checked | refused until checked |
  | FRITZ!OS | no interface name; `WANAccessType` states the medium (`DSL`, `Ethernet`) | `NOT_REPORTED` | refused |

  *Device checks.* RDK-B: what do `Name` and `BaseInterface` hold on a running device, and does a write of
  one move the connection? prplOS: which object ties a WAN mode to its port, and can it be written?
  RouterOS: how does a read print a PPPoE client over two interfaces?

## Records the `feat:` PR updates

- `docs/architecture/precise-types-design.md`, "The cannot-tell member": the sentence "`WanMode` breaks
  rule 2 as `StpMode` does" (l.392) gets a dated replacement: `WanMode` / `WanModeKind` and `WanIpv6Mode` /
  `WanIpv6ModeKind` are further instances of rule 2, as `AcsClientSwitch` / `AcsClientSwitchKind` (l.189),
  and so are `WanKeep` / `WanUnreported`. No field admits both: the credentials are split into
  `PppoeCredentials` and `HeldPppoeCredentials`, and the `SecretForm` exception is not extended. The section also gets a dated exception to rule 1: until a proposal after 0.14.0, four
  states a device reports read `UNKNOWN` (IPv4 switched off, DS-Lite, IPv6 in a tunnel, a DHCPv6 address
  without a prefix), and the `GAPS.md` entry below carries them.
- `docs/architecture/cpe-gateway-protocol-design.md`: a dated delta after the one of 2026-12-20. It
  supersedes the write sentence of the 2026-12-09 delta (l.3223), and the password and mode sentences of §6
  (l.779 and l.1472), of the table of writes (l.1429, where the removal gets a row), of §8 (l.1992, l.2069, l.2070, l.2102 and l.2103) and of row M6 (l.2660).
- `packages/testprotocols/GAPS.md`: the entry "2026-12-13 — `WanMode`: split into a request enum and a
  result enum" is closed. In "2026-12-13 — reversible writes", the CPE gateway pass no longer lists
  `PppoeCredentials.password`. The PPP session entry (l.2104) cites the new form. Two entries are
  added. One is on P5. The other names those four states, the families that show each (the neutrality evidence of P1 and P2), what
  would settle each (a member of its own in the result enum, and in the request enum where a family can write
  it), and the trigger: the first change proposal to `WanConnection` after 0.14.0, or a test that must tell
  one of these states from "cannot tell". It has a second point with a trigger of its own: a read that gives
  `WanIpv6ModeKind.DISABLED` does not name the method the switched-off part has; the trigger is a test that
  switches such a part on and must put its method back. It supersedes the DS-Lite lines of the entry of 2026-10-20
  (l.1815 and l.1825). No `SPLITS.md` entry: no member moves between capabilities.
- `CHANGELOG.md`, all under `[Unreleased]`. *Breaking for driver authors*: the row on `WanMode.UNKNOWN`
  (l.1060) is replaced by rows for P1 to P4 and P6 with the migration lines above; it says that no released
  version carries the earlier shape, and gives the stub of P4. *Added*: the `WanConnection` row (l.1734) gains
  `remove_wan_connection`; the models row (l.1797) gains the seven new names, the field
  `lower_interface` and its sentence on the password; `testoperations.wan_connection:restore_request`. *Consumer action*: in the
  temporary row at l.4099 only `WanMode.UNKNOWN` is rewritten; `USB`, `XPON` and `THREAD` stay.

## Release and migration

- **All in 0.14.0**, before the archetype's first release. No released record changes; the migration lines of
  P1 to P4 and P6 are for driver authors.
- **Reference drivers.** The 5 CPE gateway reference drivers implement the changed members before the `feat:`
  PR merges, or refuse per value or whole as the evidence tables state: `remove_wan_connection` on 2 families,
  the refusal on 3. Each acknowledges every call as "The reference corpus" (`docs/archetypes/README.md`) asks:
  it checks the device's direct reply, raises on a rejection, and reads no state back after a write.

## Decisions reopened

| Decision | Where recorded | Item | Why |
| --- | --- | --- | --- |
| A write may carry `WanMode.UNKNOWN` for a connection that reads it | the gateway design, delta of 2026-12-09 | P1 | Rule 2; one value, two meanings |
| The PPPoE password becomes a `Secret` in the CPE gateway pass, after 0.14.0 | `GAPS.md`, 2026-12-13 | P3 | One unreleased field now, a deprecation of the field and of the helper later |
| The PPPoE password is `None` on every read, "because no column returns a stored secret" | the gateway design, §6 | P3 | One family returns it in clear |
| `UNKNOWN` "is never the name for a state the device does report and the enum lacks" (rule 1 of "The cannot-tell member") | `docs/architecture/precise-types-design.md` | P1, P2 | A stated exception for four states, until after 0.14.0 (decision 10). Without it a read would raise or pick a method. A member added to a result enum later breaks no record and no signature |
| `DISABLED` is never read on the family that holds IPv6 objects with a switch of their own | the gateway design, §8 (l.2102) | P2 | The part is held, and the read hid the state behind an error |
| The uplink name is the device's key for the WAN interface | `docs/proposals/2026-12-05-unambiguous-members.md`, P3 | P5 | One interface can carry several uplinks |

## Reviewer questions

0. **Neutrality.** Product names appear only in Neutrality evidence.
1. **Recorded decisions.** See "Decisions reopened". P1 closes the `GAPS.md` entry of 2026-12-13.
2. **Vendor neutrality.** A table per item. Every reviewed family can implement each item, or refuses per
   value.
3. **Placement ladder.** Rung 5. No period for P1 to P4 and P6, because nothing is released; P5 keeps every name.
4. **Correct home.** The types in `testprotocols`; the restore mapping in `testoperations`.
5. **Overlap with capability protocols.** None. `WanConnection` gains its removal; `WanLinkAdmin` switches a
   connection off and keeps it.
6. **Overlap with operations.** No existing operation restores a WAN connection.
7. **One consumer, and why now.** Maintainer-originated, before the archetype's first release. After it, P1
   to P3 each cost a deprecation period, and a required field as in P6 would break every request. All 5 reference
   drivers implement P1 to P4 and P6, or refuse, before the `feat:` PR
   merges.
8. **Every write verifiable.** The paired read shows each part. Under `AS_HELD` it shows the held method. A
   password that reads `UNREADABLE` is confirmed by the session state. A removal is shown by
   `list_wan_connections`. The failure-outcome paragraph of `set_wan_connection` stays, and the removal has
   its own.
9. **Precise types.** Closed enums, tagged unions for a name or a tag, frozen records, `Secret`; no `Any`.
10. **Proportionality.** Four enums (two with a single member, each serving three fields), three records, one
    field in each connection record, one member and one helper are added. No runtime code in
    `testprotocols`. No `OTHER` member.
11. **Method grain.** One write and two reads, as before, and one removal. *Granularity*: the connection stays
    one object, and its removal belongs to one function. *Orthogonal*: the removal leaves the zone's list alone.
12. **Unambiguous members.** Each value has one meaning; `AS_HELD` is an explicit choice and `UNKNOWN` is
    read only. *"Nothing" values*: `None` says that a part is absent, never that it is not
    reported. *Omission*: no `None` means "leave as is", and every request states `lower_interface`. *Kinds of state*: the modes are settings; the
    administrative state stays in `WanConnectionState.admin_enabled`. *Visibility*: the reads leave no
    connection out for what they cannot state. *Identity*: P5; P6 takes the device's own
    name. For the helper, *Cannot-tell values*: it names
    how it treats `UNKNOWN`; *The caller's choice*: it raises for a missing password and never chooses one.

## Maintainer decisions

Of 2026-12-16:

1. The read record is `HeldWanConnection`; `WanConnectionConfig` stays the request record.
2. `list_wan_connections` returns the read record, as `get_wan_connection` does.
3. The restore helper comes in this change, in `testoperations.wan_connection`. (2026-12-25: its password
   parameter takes a `Secret` and is needed only where the read gave none.)
4. `AS_HELD` is accepted on a connection whose mode the device states.
5. A mode change on a connection that reads `UNKNOWN` is refused per value. (2026-12-25: the ground is "no
   way back", as the driver rules name it.)

Of 2026-12-25:

6. The PPPoE password becomes a `Secret` in this change (P3).
7. The IPv6 mode gets a result enum with `UNKNOWN` and a request member `AS_HELD` (P2).
8. An unknown name is created where the family can, else `KeyError` (P4). `remove_wan_connection` comes in
   0.14.0 with it; a family that cannot create a connection refuses it.
9. An uplink's name may be the uplink's own key; wording only (P5).
10. Modes a device names and the enums lack read `UNKNOWN` until after the release.
    (Round 2: recorded as an exception to rule 1, with the states named.)
11. The interface beneath a WAN connection gets a field in 0.14.0, so that a removed connection can be
    created again where it was (P6).
12. "IPv6 is off" has two values: `None` is no IPv6 part, `DISABLED` is a part held and switched off (P2).

## Open points

Each is written above as recommended. Accepted as recommended by the maintainer on 2026-12-26, all eight.

1. **A password passed to `restore_request` that the read made unnecessary** (P1): not used, no error.
   Recommended, so that one test runs on every family. The alternative is a `ValueError`.
2. **`STATIC` IPv6 with no address** (P2): restored as `AS_HELD`, and a change over it is refused.
   Recommended: `STATIC` without an address is then a `ValueError` on every family.
3. **A word that names only the link** (P2, device check 1): `UNKNOWN` until a document names the method.
   Recommended over the two present readings, which disagree.
4. **Uplinks that share an interface** (P5): only these take their own key; one alone keeps the interface's
   name. Recommended, since no name reported today changes. The alternative, the own key for every uplink of
   such a family, renames them all.
5. **`lower_interface` is always stated in a request** (P6): a required keyword: a name, `None` or
   `AS_HELD`.
   Recommended: "Omission" says that a missing entry never means "leave as is", and `Tr069Client.set_acs`
   takes its `AS_HELD` with no default for that reason. The cost is one more argument in every request, also
   on the 3 families that state no such interface. The alternative is a default of `AS_HELD`, which would need
   an exception to "Omission". `vlan` keeps its default, because `None` there is a value of its own,
   "untagged", which most connections are: leaving it out asks for that and never for "leave as is".
   `None` for the interface asks for a connection over none, which few callers mean, so it is not a default.
6. **A plain request on a family that publishes no tag** (P1): `vlan` left out asks for an untagged
   connection, and that family refuses it; the caller says `AS_HELD`. Recommended: the driver cannot confirm
   "untagged". The alternative, to accept `None` there without effect, would let a test believe it.
7. **`WanVlan.priority`** (P1): `None` stays "no priority is set", also on the two families that document no
   priority for a tag. Recommended: on those no priority can be set through the contract. If a device check
   shows one held, it takes `NOT_REPORTED` as well.
8. **No one request for "IPv6 off" works on every family** (P2): one reviewed family has no "no part" and
   refuses `None`, so there a request that leaves `ipv6` out is refused, and the caller says `DISABLED` or
   `AS_HELD`. Recommended: the device keeps a method while IPv6 is off, and `None` would hide that. The
   alternative, `None` on that family, makes the plain request work and says "no part" where one is held.

## Out of scope

- `StpMode`, the other recorded breach of rule 2, `BridgeConfig.stp_mode` included: it is released and
  takes the deprecation path in its own proposal.
- New members for the modes that read `UNKNOWN` (decision 10).
- The two passwords of `AcsConfig`, and the Wi-Fi passphrase: other proposals.
- The driver work for several uplinks on one interface (P5).
- The WAN MTU: an unreported setting, which the driver names.
- The restore mapping of the remote-login modes: the reversible-writes follow-up.

## Round 2 — response to conditions

| Condition | Resolution | Where |
| --- | --- | --- |
| C1 (P1, P2) | The deferral stands, by the maintainer's decision 10, and is recorded as asked: a reopened decision with its argument, a dated exception in the precise-types design, a `GAPS.md` entry with states, families and trigger that supersedes the DS-Lite lines, and a sentence in both result enums. | "Decisions reopened"; Records; the blocks of P1 and P2 |
| C2 (P2) | The second way, by the maintainer's decision 12. `None` is "no IPv6 part" and `DISABLED` is "a part held and switched off", in both records. A family that lacks one of the states reads the other and refuses the one it lacks: writing it as the other, which the condition also allows, would break "Reads back". Both docstring sentences are there: "off" accepts both values, and the read does not name the held method. | P2; the loss table of P4; Records; open point 8 |
| C3 (P1, P3) | `WanUnreported.NOT_REPORTED` on the read, for the tag, the service name and the interface beneath. `restore_request` maps it to `WanKeep.AS_HELD`, which sends nothing, and never to `None`. `set_wan_connection` refuses every other value there. | P1; P3 |
| C4 (P6) | `None` is now "over no interface" in both records, and "not reported" has its own value, the one of C3. So no further type is needed. Such a connection can be created again. The former open point 6 is settled. | P6; the loss table of P4 |
| C5 (P1–P4, P6) | Stated as a condition of the `feat:` PR. | "Release and migration" |

| Note | Resolution | Where |
| --- | --- | --- |
| N1 | Taken: the exception and its effect on the session are stated. | P1, *Nothing to send* |
| N2 | Taken in the text: a wording change of a released rule, made at once, with the reason. The Mechanism line keeps `extend`, since it must name a rung of the ladder. | P5, *Mechanism* |
| N3 | Taken, in the `wan_uplinks` sentence. | P5 |
| N4 | Taken in part: the `GAPS.md` entry lists each check that is not answered. The entry does not wait for them, since it records the open driver work. | P5 |
| N5 | Taken. | P4, *Need* |
| N6 | Taken. | P4, *Neutrality evidence* |
| N7 | Taken, for both plain enums. | P1, *Exports and tests* |

## Round 3 — response to conditions

| Condition | Resolution | Where |
| --- | --- | --- |
| C1 (P1–P4, P6) | Deferred: it binds the `feat:` PR. | "Release and migration" |
| C2 (P3) | The first way, the split. The reads return `HeldPppoeCredentials`, the request keeps `PppoeCredentials`, and `restore_request` converts. The password keeps one meaning in both, under the recorded `SecretForm` exception, which is not extended. The Records sentence is corrected. | P3; the blocks of P1; Records |

| Note | Resolution | Where |
| --- | --- | --- |
| N1 | Taken. | Open point 5 |

<!-- reviewer: reviewing-change-proposals sha: a982f2e9fee636ddcf983f5d43436771106d945c kind: proposal -->
## Outcome

Decided by the maintainer on 2026-12-26, after the review of fa288b2, which accepted every item, P1 to P4 and
P6 with one condition that binds the `feat:` PR.

| Item | Decision | Date | Binds the `feat:` PR |
| --- | --- | --- | --- |
| P1 | accepted with conditions | 2026-12-26 | condition C1 of the review of fa288b2: the 5 CPE gateway reference drivers implement the changed members before the `feat:` PR merges, or refuse per value or whole as the evidence tables state |
| P2 | accepted with conditions | 2026-12-26 | C1 |
| P3 | accepted with conditions | 2026-12-26 | C1; note N1 of the same review folded in: the heading names both records |
| P4 | accepted with conditions | 2026-12-26 | C1: `remove_wan_connection` on 2 families, the refusal on 3 |
| P5 | accepted | 2026-12-26 | the item as written |
| P6 | accepted with conditions | 2026-12-26 | C1 |

The open points are accepted as recommended.

## Design delta (2026-12-26)

- P1, P2, P3 and P6, clarified: the docstring of `set_wan_connection` gains one sentence, which states what the tables of P1 already say. "On a held connection, ``AS_HELD`` also keeps an untagged uplink, a connection over no interface and the absence of an IPv6 part, and sends nothing for them; for the service name of a connection that is not ``PPPOE`` it raises ``KeyError``." The errors of P6 stand: a request that would leave a tag over no interface is still refused per value.

## Design delta (2026-12-27)

- P6, the prplOS row of the evidence table: "`NOT_REPORTED` until checked" and "refused until checked" are answered by a page.
  The WAN manager's own definition (`wan-manager_WAN_definition.odl`, commit `d69a599c`) gives each WAN entry a writable
  `PhysicalReference`. The reference driver reads and writes `lower_interface` there; it still reads `NOT_REPORTED` and takes
  `AS_HELD` only where the reference is empty: the definition then leaves the port to `PhysicalType`, so the connection has an
  interface that the reference does not state, and `None`, "a connection over no interface", would be untrue. An object that
  is no Ethernet port (a cellular interface, an SSID, the optical interface) reads as the data-model path the device holds,
  which is that family's own name for it. Whether a write moves a connection that is up stays a device check. The docstrings
  do not change.

## Review response (testprotocols review team, 2026-12-25)

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept with conditions | yes | Sound split that closes the 2026-12-13 `GAPS.md` entry. The deferred rule-1 states are not recorded (C1). `vlan` `None` has two meanings on the new read record (C3). Reference drivers (C5) |
| P2 | accept with conditions | yes | Same split, and it removes a driver that picks a method. `None` and `DISABLED` both mean "IPv6 off", and families hold them differently (C2). Rule-1 deferral (C1). C5 |
| P3 | accept with conditions | yes | Reuses `Secret` as the "Secrets" rule intends. `service_name` `None` has two meanings on a family that does not publish it (C3). C5 |
| P4 | accept with conditions | yes | Removal follows the accepted driver rules (P2 there). It is a documented per-method unsupported case at 2 of 5, which "The evidence bar" allows. C5 |
| P5 | accept | yes | Wording only, and no name reported today changes. Notes only |
| P6 | accept with conditions | yes | Needed for the way back after a removal. `None` covers "not stated" and "over no interface" (C4). C5 |

Scope checked: the PR adds one file, `docs/proposals/2026-12-15-wan-mode-split.md`. No other path changes, which matches `KIND=proposal`. The contract-surface report shows no change, as expected for a document.

### 0. Neutrality
Passed. Every product, tool and source-file name (OpenWrt, prplOS, RDK-B, FRITZ!OS, RouterOS, the five SD-WAN appliance families, `netifd`, `uci`, `ppp.sh`, the data-model files) sits inside a **Neutrality evidence** bullet: the P1 block from l.329, P2 from l.438, P3 from l.505, P4 from l.610, P5 from l.672 and P6 from l.773. There are no organisation, customer, site, host, address, person or ticket identifiers. `eth2` in an example is a generic interface name.

### 1. Recorded decisions
- **P1** carries out the `GAPS.md` entry "2026-12-13 — `WanMode`: split into a request enum and a result enum" as its design notes describe it: a keep-as-held request member, a result enum with `UNKNOWN`, and the restore in `testoperations` under C6. It follows the `RemoteLoginAuth` / `RemoteLoginAuthKind` and `AcsClientSwitch` / `AcsClientSwitchKind` precedents in "The cannot-tell member". The reopened gateway-design sentence (a write may carry `WanMode.UNKNOWN`) is listed and argued.
- **P3** reopens two records, and lists and argues both: the §6 "`None` on every read" sentence, and the `GAPS.md` reversible-writes plan to retype the password after 0.14.0.
- **P4** uses the accepted driver rules as written: P2 there ("The removal takes the object whole…", "Every object that answers to the key is removed", a reference elsewhere does not block), and P1 items 3 and 7 for the stated loss. No finding.
- **P5** reopens the uplink-name sentence of `docs/proposals/2026-12-05-unambiguous-members.md` (P3) and lists it. Its `WanLinkAdmin` sentence depends on driver-rules P1 item 5, which is not built yet; the current README "Shared-object scope" (l.458) still reads otherwise. The proposal states the merge order ("Order of merging"), so this is covered.
- **Not listed (C1):** rule 1 of "The cannot-tell member" says `UNKNOWN` "is never the name for a state the device does report and the enum lacks". P2's *Settled scope* and maintainer decision 10 knowingly read such states as `UNKNOWN` until after 0.14.0: IPv4 switched off (the RDK-B row of P1's table), DS-Lite, IPv6 in a tunnel, and a DHCPv6 address without a prefix. The deferral is argued (adding a result member later breaks no signature), so it is not a silent reopening. But it is missing from "Decisions reopened" and from "Records the `feat:` PR updates". The `GAPS.md` entry of 2026-10-20 also still describes DS-Lite as a future `WanIpv6Mode` value or `WanIpv6` field.

### 2. Vendor and tool neutrality
The CPE gateway design records a ratified list: prplOS 4.0, OpenWrt 24.10, RDK-B 2025q4+, FRITZ!OS 8.20+ and RouterOS v7 (§2). P1, P2, P3, P4 and P6 each give a row for all five. P5 uses the SD-WAN appliance design's five families, which is the right list because only `SdwanApplianceDevice` composes `WanUplinks`. `WanLinkAdmin` is also composed by the CPE gateway and the Linux twin; on both the uplink name already names one object, and the proposal says nothing changes there.

Spot checks against the reference corpus (commit `82152e3`) agree with the evidence tables. One driver reports `DHCPV6_PD` for any connection with an IPv6 address. Two map link words to different IPv6 methods. One reads the PPPoE password and drops it. Two create a connection under an unknown name and three raise `KeyError`.

The P5 claim about the VeloCloud product guide (user-defined WAN overlays on one interface; `logicalId` / `internalId` per link) is unverified: the published page could not be fetched (HTTP 404). The proposal carries it as a device check, and P5's decision does not depend on it (N4).

### 3. Placement ladder walked
- **P1, P2, P3 and P6** change records and enums that no release carries. The `GAPS.md` entry records this: "not at the tag `v0.13.0`". So no period and no register row are needed. A driver cannot take `UNKNOWN` out of a request enum, and a defaulted field cannot either. No cheaper rung fits.
- **P4** is a true `extend`. No record value means "no such connection", and `WanLinkAdmin` only switches a connection off.
- **P5** adds no member, but names `extend` as its Mechanism (N2).
- No item proposes a new capability: `WanConnection` owns the concern.

### 4. Correct home
The enums, records and member belong in `testprotocols`. `restore_request` has logic of its own: the name mapping, the `UNKNOWN`-to-`AS_HELD` mapping and the password check. That makes it an operation, and it belongs in `testoperations.wan_connection` (C6). Correct.

### 5. Overlap with capability protocols
None. `WanSession` holds the state read and the reset, `WanLinkAdmin` the administrative state, and `DhcpClient` the lease levers. `FirewallZones` owns the zone list, which P4 deliberately leaves alone on both create and remove. `L2Bridge` owns bridge membership, and P6 only names the bridge.

### 6. Overlap with operations
None. The index lists no WAN operation, and no consumer rebuilds a `WanConnectionConfig` field by field in `testoperations`.

### 7. One consumer, and why now
Substitute accepted: neutrality evidence across the ratified CPE gateway list, plus the reference corpus. Why now: before 0.14.0, these changes need no deprecation period.

**Corpus impact** (CPE gateway archetype, 5 reference families):
- `set_wan_connection`, `get_wan_connection` and `list_wan_connections` are reached by 5 of 5, so P1, P2, P3 and P6 change members every family implements.
- Creating and `remove_wan_connection` (P4): 2 of 5. That is below the majority, so the member is a documented per-method unsupported case on the other 3, as "The evidence bar" allows.
- `lower_interface` (P6): stated and written by 2 of 5; the other 3 read `None` and refuse a name.

The companion-implementation condition is C5.

### 8. Every write verifiable
- **`set_wan_connection`**: paired read `get_wan_connection`. It returns every part the write sets, including `lower_interface`. Under `AS_HELD` it shows the held method.
  - Where the password reads `UNREADABLE`, the confirmation is indirect (`get_wan_state` reaching `CONNECTED` after `AUTHENTICATING`), and P3 says so.
  - The failure-outcome paragraph stays, covering the multi-step mode, tag and interface changes.
  - What the device forces is stated: RouterOS accepts only WAN-list interfaces for `DHCP`/`STATIC`.
  - No member text asks for a read-back.
- **`remove_wan_connection`**: paired read `list_wan_connections` (and `get_wan_connection` raising `KeyError`). Its failure outcome is stated per family: one commit on OpenWrt, requests before the rejection standing on RouterOS. The loss is stated.

Met.

### 9. Precise types
Met. The vocabularies are closed `StrEnum`s, the records are frozen dataclasses, the password is a `Secret`, there is no `Any` or `object`, and `lower_interface: str | WanLowerInterface` keeps an open name apart from the one keep-as-held choice. `HeldWanIpv6.static_address: str | None` follows the existing address-text convention (`GAPS.md`, 2026-12-02). `WanLowerInterface` is a plain `Enum`, which breaks the module docstring's "every closed set is a `StrEnum`… except `Weekday`" (N7).

### 10. Proportionality
`yes` for every item.
- **P1, P2**: closed sets the contract defines, no `OTHER`, and `UNKNOWN` only on the result enums (rule 2). A type checker now rejects `WanModeKind.UNKNOWN` passed to a write and catches a driver returning a request member from a read. The cost is two enums and two records, with no period.
- **P3**: reuses `Secret`; no twin field.
- **P4**: one member.
- **P6**: a one-member sentinel enum, as `AcsClientSwitch.AS_HELD` does for `set_acs`.
- No item adds runtime code to `testprotocols` (C1, C5); the transition is in `testoperations` (C6).

### 11. Method grain
- **`set_wan_connection`**, checked for orthogonality against every member of `CpeGatewayDevice`. Nothing else writes the mode, credentials, tag, IPv6 part or the interface beneath. The administrative state moves with the connection and is not written. No finding.
- **`remove_wan_connection`**, orthogonal: the zone entry and interface-list entries are left alone, and a tagged interface something else uses stays. Kept whole correctly, since no other member writes its parts. No coarser member is added.
- **Atomic.** RouterOS moves and removes a connection one request at a time, with no commit (N6).
- No orchestration member.

### 12. Unambiguous members
Method, per added or changed model:
- **(a) "Nothing" values.** Three findings: `ipv6` `None` vs `DISABLED` (C2), `vlan` and `service_name` `None` on a family that publishes neither (C3), and `lower_interface` `None` (C4). `pppoe` and `static` `None` follow the mode, with one meaning. `static_address` `None` under `STATIC` has one stated meaning and a stated refusal.
- **(b) Driver-filled enums.** `WanModeKind` and `WanIpv6ModeKind` carry `UNKNOWN`, and their docstrings say an unrecognised word reads as it. The request enums have no cannot-tell member, and `AS_HELD` is an explicit caller choice. Met.
- **(c) Defaults.** `lower_interface` has none on the request, which is right. `restore_request`'s `pppoe_password=None` is not a choice between quantities: it is needed data, and the helper raises when it is missing.
- **(d) Keys.** The connection name is unchanged. P5 widens the uplink key to the uplink's own key where one interface carries several (N3). P6 uses the device's own interface name, never a label.
- **(e)–(h)** No two-form concern. The record write states every part, `lower_interface` explicitly. Reads leave no connection out. No device list is shared with another member.

Operation checks on `restore_request`: the docstring names how it treats `UNKNOWN` (to `AS_HELD`) and an `UNREADABLE` password (the caller's, else `ValueError`), and it never picks a password. Met.

Each finding:
- **C2 (P2).** `None` ("no IPv6 part: IPv6 is off") and `DISABLED` both mean "IPv6 off". Families differ:
  - OpenWrt holds them as two device states. The gateway design §8, l.1990, says a part of `None` deletes the companion interface; a companion switched off is another state.
  - Two other families write both to the same device value.
  - RouterOS never reads `DISABLED` (§8, l.2102).

  A test that asserts "IPv6 off" by `ipv6 is None` passes on one family and fails on another for the same device state.
- **C3 (P1, P3).** FRITZ!OS publishes no WAN tag (design §2, R5: "no WAN VLAN action") and no service name (R3: "returns ''"). On that family `HeldWanConnection.vlan` `None` ("an untagged uplink") and `service_name` `None` ("accepts any access concentrator's service") mean "not published". A test asserting an untagged uplink passes there whatever the device holds.
- **C4 (P6).** `None` stands for "the family states no such interface" (FRITZ!OS; RDK-B and prplOS until checked) and for "the connection runs over no interface" (OpenWrt, open point 6). Question 12 requires a value of its own even where one family shows the concept. Open point 6 is therefore settled against its recommendation. A distinct value also gives that connection a way back, which today's text denies it.

### Conditions
- C1 (P1, P2): Record the rule-1 deferral.
  - Add it to "Decisions reopened" with its argument.
  - The `feat:` PR adds a dated exception under "The cannot-tell member" (`precise-types-design.md`).
  - It also adds a `GAPS.md` entry naming each device state that reads `UNKNOWN` by deferral (IPv4 switched off, DS-Lite, IPv6 in a tunnel, a DHCPv6 address without a prefix), with the families and the trigger. That entry supersedes the DS-Lite line of the 2026-10-20 entry.
  - The `WanModeKind` and `WanIpv6ModeKind` docstrings say that `UNKNOWN` also stands for these states until then.
- C2 (P2): Give `ipv6` `None` and `WanIpv6Mode.DISABLED` / `WanIpv6ModeKind.DISABLED` one meaning each, in both records, so a test knows which value "IPv6 off" reads as on every family. Either:
  - drop `DISABLED` so that `None` is the only off form; or
  - state `None` as "no IPv6 part" and `DISABLED` as "a part held and switched off". A family that holds only one form then reads that one and writes the other as that one, stated in the driver docstring, or refuses it per value.
- C3 (P1, P3): Where a family publishes no tag or no service name, `HeldWanConnection.vlan` and `PppoeCredentials.service_name` get a reading of their own for "not published" (a tag or a value of its own), apart from "untagged" and "any service". State in the docstrings what `restore_request` and `set_wan_connection` do with it.
- C4 (P6): Give "the connection runs over no interface" a value of its own in the read and the request, apart from `None` ("the family states no such interface"). Update P6's tables and the P4 loss table to match.
- C5 (P1–P4, P6): The 5 CPE gateway reference drivers implement the changed members, or refuse per value or whole as the evidence tables state, before the `feat:` PR merges. This covers `remove_wan_connection` on 2 families with the stub on 3. Each implementation has the plugin driver shape and acknowledges every call: it checks the device's immediate response, raises on a rejection, requires a published positive acknowledgement, and reads no state back after a write (`docs/archetypes/README.md`, "The reference corpus").

### Notes
- N1 (P1): "*Nothing to send*… now holds through the helper" is too strong. Where the read gives the password as `UNREADABLE` (FRITZ!OS, and three others until their device checks), `restore_request` writes a caller-supplied `CLEAR` password and the driver "cannot compare and sends it". Say that a restore of an unchanged PPPoE connection resends the credentials there, and what the session may do.
- N2 (P5): Mechanism `extend` names a member addition, and P5 adds none. Name it as a wording change of a released rule, with its consumer check ("every uplink reported today keeps its name"). Once the driver rules are built, that is their "Change at once" (P1, item 12).
- N3 (P5): Under open point 4, an uplink's name changes from the interface name to its own key when a second uplink joins its interface. Say so in the `wan_uplinks` sentence, so that a test does not keep a name across such a change.
- N4 (P5): The VeloCloud evidence could not be checked against the published guide (the page returned 404). The device checks listed under P5 should be answered before the `GAPS.md` entry is written.
- N5 (P4): A misspelt name in a request that names `lower_interface` still creates a second connection on the 2 creating families. Only the `AS_HELD` case is protected. The need statement could say that this half of the problem stays.
- N6 (P4, P6): RouterOS moves and removes a connection one request at a time, with no commit, as its mode change already does (gateway design §8, l.2102). Its driver should record the step order and the in-between state as a `lossy:` line, as it does for the mode change.
- N7 (P6): `WanLowerInterface` is a plain `Enum`. The `feat:` PR adds it to the module docstring's exception beside `Weekday`, and keeps it out of `test_closed_sets` (typed `type[StrEnum]`).

<!-- reviewer: reviewing-change-proposals sha: 51f6de7330f366641104a92171aa516524fa8512 kind: proposal -->
## Review response (testprotocols review team, 2026-12-25)

Not a status refresh: the delta answers C1 to C4 of the approve-with-conditions review on a982f2e, and C5 is deferred to the `feat:` PR. But the P3 fold-back of C3 lets one shared record type carry a request-only enum and a read-only enum in the same field, and that raises a new condition (C2). So this review counts as a round.

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept with conditions | yes | C1 and C3 met: the rule-1 exception is recorded, and the tag reads `NOT_REPORTED` apart from "untagged". Reference drivers (C1, was C5) |
| P2 | accept with conditions | yes | C2 met: `None` is "no IPv6 part" and `DISABLED` is "a part held off", in both records, and a family refuses the state it lacks. C1 deferral recorded. Reference drivers (C1) |
| P3 | accept with conditions | yes | C3 met for the read. But `PppoeCredentials.service_name` is one type for the request and the read, and it admits both `WanKeep` and `WanUnreported`. That stretches the `SecretForm` exception to rule 2 with no maintainer decision behind it (C2). C1 |
| P4 | accept with conditions | yes | Carried from a982f2e. The loss table and the RouterOS `lossy:` line follow the fold-backs. C1 |
| P5 | accept | yes | Carried from a982f2e. Wording-only change; N2 and N3 of the prior round taken |
| P6 | accept with conditions | yes | C4 met: `None` is "over no interface" in both records, and "not reported" is `WanUnreported.NOT_REPORTED`. C1 |

Scope: the delta is the one proposal file. The PR still adds only `docs/proposals/2026-12-15-wan-mode-split.md`, as `KIND=proposal` expects. It does not escalate to a full review. `WanKeep` (which replaces `WanLowerInterface`) and `WanUnreported` are the values C3 and C4 asked for. The `DISABLED` write semantics are the second option C2 offered.

### Prior conditions
| Condition | Outcome | Evidence |
| --- | --- | --- |
| C1 | met | Reopened: `pr-head/docs/proposals/2026-12-15-wan-mode-split.md:959`. Dated exception and `GAPS.md` entry (states, families, trigger, supersedes the 2026-10-20 DS-Lite lines): `:916-922`, `:926-935`. Docstrings: `:105-107`, `:428-430`. Families per state: `:387-388`, `:550-551` |
| C2 | met | Request and read docstrings: `:411-415`, `:432-437`. Semantics table and refusals: `:468-488`, `:502-508`. Per-family table: `:542-548`. Restore: `:237-238`. Loss row: `:699`. Maintainer decision 12: `:1019`. Open point 8: `:1046-1049` |
| C3 | met (read side; the request side raises C2 below) | `WanUnreported`: `:126-134`. Read fields: `:173`, `:583-589`. Rationale: `:206-211`. `restore_request` maps it to `WanKeep.AS_HELD`: `:234-235`, `:250-251`, `:261`. `set_wan_connection` errors and docstring: `:305-307`, `:343-345`. Evidence: `:382-385` |
| C4 | met | `:146`, `:164-166`, `:175`, `:816-826`. Errors: `:863-866`. Evidence (`NOT_REPORTED` on 3): `:906-908`. Loss table: `:700` |
| C5 | deferred | Stated as binding the `feat:` PR: `:947-950` |

### 0. Neutrality
Passed on the changed lines. The new product, tool and file names all sit inside **Neutrality evidence** bullets: the P1 tag and service-name table (`:382-388`), the P2 table (`:542-551`) and the P6 table (`:904-908`). `TR-064_WAN_PPP_Connection`, `ip-manager-ipv6addr.odl`, `RdkWanManager_v2.xml` and netifd `config.c` are among them. The appended prior review and the response table add no identifiers.

### 1. Recorded decisions
- **P1, P2:** the rule-1 exception is listed in "Decisions reopened" (`:959`) with its argument, and it goes into the precise-types design as a dated exception.
- **P2:** the gateway design's "`DISABLED` is never read" (§8, l.2102) is listed and argued (`:960`).
- **P3 (C2):** the Records section (`:919-920`) would write that "`PppoeCredentials.service_name` admits both, as `Secret` does `UNREADABLE`".
  - Rule 2 of "The cannot-tell member" has one recorded exception: `SecretForm`, "by the maintainer's decision of 2026-12-11" (`public-main/docs/architecture/precise-types-design.md:380-386`).
  - Its reason is that "one `Secret` type lets a value that was read be written back unchanged… two types would make every restore convert".
  - For the service name the restore converts anyway: `restore_request` maps `NOT_REPORTED` to `WanKeep.AS_HELD` (`:250-251`). So the recorded reason does not carry over.
  - No maintainer decision and no "Decisions reopened" row covers the extension.
  - The proposal argues the choice (`:593-595`), so this is not a silent reopening, and it is not a `decline`. But as worded, the record would cite a precedent that does not apply.

### 2. Vendor and tool neutrality
The ratified CPE gateway list (gateway design §2) is used, with a row for each of the five families in every new table.

Spot checks against the reference corpus (commit `82152e3`) agree with the new P2 evidence: on two reference families, `None` and `DISABLED` both write one device value, and on one of them a static address held off makes the read raise. The FRITZ!OS service-name citation ("Not supported, returns “”") matches the prior review's reading of the design's R3.

### 7. One consumer, and why now
Unchanged. Substitute accepted: the ratified list plus the reference corpus.

Corpus impact (CPE gateway, 5 families):
- `lower_interface`: written by 2 of 5. The other 3 now read `NOT_REPORTED` and take `AS_HELD` only.
- The tag and the service name: `NOT_REPORTED` on 1 of 5.
- IPv6 off: both values on 2 of 5. 1 of 5 has `DISABLED` only, 1 writes `DISABLED` only over a static part, and 1 reads `UNKNOWN`.

C1 carries the reference-driver condition.

### 8. Every write verifiable
- **`ipv6` `None` / `DISABLED`:** the paired read `get_wan_connection` returns each as written. A family that cannot hold one refuses it rather than writing the other (`:478-482`), so the read never disagrees with the write. The removal of a part states its loss (`:474`).
- **`lower_interface` `None`:** reads back `None`.
- **`WanKeep.AS_HELD`:** sends nothing. The read shows the held value, or `NOT_REPORTED` where the family cannot state it.
- **RouterOS:** the move to another interface and the removal now have their `lossy:` line (`:733-735`).

Met.

### 9. Precise types
Met for `vlan` and `lower_interface`. `str | WanKeep | None` and `str | WanUnreported | None` put a plain one-member `Enum` in a `str` union, as `VpnExclusion.exit` / `ExclusionExit` and `LoginSource` do (`precise-types-design.md:283-287`). The module-docstring exception and the separate test cover both plain enums (`:368-370`). For `service_name`, see Q12 (C2).

### 10. Proportionality
`yes` for every item.
- **Two single-member enums, each serving three fields:** a type checker now rejects `None` where a driver meant "not reported", and an untyped "keep" in a request. The cost is two names.
- **`DISABLED` beside `None`:** two closed values with one meaning each.
- No runtime code goes into `testprotocols`. The mapping stays in `testoperations` (C6).

### 11. Method grain
- **`set_wan_connection`:** the new parts (the IPv6 off state, an interface move, a tag kept as held) are still parts no other member of `CpeGatewayDevice` writes. No finding.
- **Atomic:** the RouterOS step order is now a `lossy:` line (prior N6 taken).

### 12. Unambiguous members
Method, for the changed models:
- **(a) "Nothing" values.**
  - `ipv6` `None` and `DISABLED` now have one meaning each, in both records (`:162`, `:432-435`).
  - `vlan` `None` is "untagged", `lower_interface` `None` is "over no interface", and `service_name` `None` is "any service". "Not published" is `NOT_REPORTED` in each case (`:130-132`, `:166`).
  - `WanVlan.priority` `None` on the two families that document no priority (open point 7) has one meaning, since no priority can be set there. No finding.
- **(b) Driver-filled enums.** `WanUnreported` is the cannot-tell value for the three parts, and reads only. `WanKeep` is a request choice. In `WanConnectionConfig` and `HeldWanConnection` the two never share a field type (`:152-154`, `:173-175`). In `PppoeCredentials.service_name` they do (`:589`), because the record serves both the request and the read. A type checker therefore accepts `WanUnreported.NOT_REPORTED` in a write, and `WanKeep.AS_HELD` from a driver's read. Only a runtime `ValueError` and the docstring stand in the way (C2).
- **(c) Defaults.** `lower_interface` stays required in both records.
- **(d) Keys.** Unchanged.
- **(e)–(h)** No new finding. A family that refuses `None` (RDK-B for `ipv6`; RouterOS for `lower_interface`; FRITZ!OS for `vlan`) refuses per value, which is never a finding under this question.

Operation checks on `restore_request`:
- It names how it treats `NOT_REPORTED` (to `WanKeep.AS_HELD`, never `None`), `UNKNOWN` (to `AS_HELD`) and `DISABLED` (to `DISABLED`, with the method that is no longer known stated).
- It counts no cannot-tell value as a state and chooses nothing for the caller.

Met.

### Conditions
- C1 [was C5] (P1–P4, P6): deferred, as `:947-950` states. The 5 CPE gateway reference drivers implement the changed members, or refuse per value or whole as the evidence tables state, before the `feat:` PR merges. This includes:
  - `NOT_REPORTED` and `AS_HELD`-only on the families that do not publish a part;
  - both IPv6 off values where the family holds them;
  - `remove_wan_connection` on 2 families, with the stub on 3.

  Each implementation has the plugin driver shape and acknowledges every call: it checks the device's immediate response, raises on a rejection, requires a published positive acknowledgement, and reads no state back after a write (`docs/archetypes/README.md`, "The reference corpus").
- C2 (P3): `PppoeCredentials.service_name: str | WanKeep | WanUnreported | None` gives one field both a request-only member and a read-only member (rule 2 of "The cannot-tell member"). Do one of these:
  - **Split it as `vlan` and `lower_interface` are split.** The request takes `str | WanKeep | None` and the read takes `str | WanUnreported | None`. That means a read-side credentials record (for example `HeldPppoeCredentials`, keeping `password: Secret`) in `HeldWanConnection.pppoe`, with `restore_request` converting it.
  - **Keep the one record as a stated exception.** Add a row to "Decisions reopened" and a maintainer decision with a reason of its own, and change the Records sentence at `:919-920` so that it does not call this an instance of the `SecretForm` exception, whose reason (no conversion on restore) does not hold here.

### Notes
- N1 (P1): `vlan` keeps a default of `None` ("untagged") while `lower_interface` is required. With open point 6, a request that omits `vlan` is refused on the family that publishes no tag. That is consistent with "Omission", since the default means a value, not "keep". Open point 5 could say why the tag keeps its default when the interface does not, so the asymmetry reads as chosen.

## Review response (testprotocols review team, 2026-12-25)

Status refresh after the approve-with-conditions review on 51f6de7; not a round.

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept with conditions | yes | `HeldWanConnection.pppoe` now takes the read record, and `restore_request` builds the request credentials. No other change. Reference drivers (C1) |
| P2 | accept with conditions | yes | The `restore_request` docstring now says `DISABLED` after a removal is a `KeyError`. That matches the existing error row (`:510`), so it is not new design. Reference drivers (C1) |
| P3 | accept with conditions | yes | Prior C2 met by the split: `PppoeCredentials.service_name` is `str \| WanKeep \| None`, `HeldPppoeCredentials.service_name` is `str \| WanUnreported \| None`, and the `SecretForm` exception is not extended. Reference drivers (C1) |
| P4 | accept with conditions | yes | Carried from 51f6de7. C1 |
| P5 | accept | yes | Carried from 51f6de7 |
| P6 | accept with conditions | yes | Carried from 51f6de7. C1 |

Scope: the delta changes only `docs/proposals/2026-12-15-wan-mode-split.md`, which is still the PR's only file, as `KIND=proposal` expects. `HeldPppoeCredentials` is the read-side record that the first option of prior C2 named. It adds no member, signature or placement beyond that, so the review does not escalate. The PR body has not changed in substance.

### Prior conditions
| Condition | Outcome | Evidence |
| --- | --- | --- |
| C1 [was C5] | deferred | Stated as binding the `feat:` PR: `pr-head/docs/proposals/2026-12-15-wan-mode-split.md:969-972`; response table `:1109` |
| C2 | met | Split records: `:580-606`. `HeldWanConnection.pppoe: HeldPppoeCredentials \| None`: `:171`. `restore_request` converts (`NOT_REPORTED` → `WanKeep.AS_HELD`, password as read or supplied): `:244-257`. Rationale and the `Secret` exception kept to the password: `:609-615`. Records sentence corrected ("No field admits both … the `SecretForm` exception is not extended"): `:941-942`. Mechanism, placement, migration, exports and tests: `:630-638`. Counts updated (seven names, three records): `:961`, `:1005` |

### 0. Neutrality
Passed on the changed lines. The delta adds no product, tool, organisation or person names outside **Neutrality evidence**. The appended prior review and the round-3 response table add no identifiers.

### 1. Recorded decisions
- **P3:** with the split, the proposal no longer extends the recorded `SecretForm` exception to rule 2 of "The cannot-tell member" (`public-main/docs/architecture/precise-types-design.md:380-386`). `Secret` stays one type for both directions only for the password, for the recorded reason that a `CLEAR` or `DEVICE_STORED` value read back is written unchanged (`:612-615`). The service name now follows rule 2 as `vlan` and `lower_interface` do. No new reopening is needed, and none is listed.

### 7. One consumer, and why now
Unchanged. Substitute accepted: the ratified CPE gateway list plus the reference corpus. The split adds a type, not a concern. The corpus impact counts of the prior review stand: the service name reads `NOT_REPORTED` on 1 of 5 families. C1 carries the reference-driver condition, and `HeldPppoeCredentials` is now in its migration line (`:635`).

### 8. Every write verifiable
- **`set_wan_connection` with `pppoe`:** the paired read `get_wan_connection` returns `HeldPppoeCredentials`. It has the username, the password in the form the family gives, and the service name as held or `NOT_REPORTED`. Under `WanKeep.AS_HELD` the service name sends nothing (`:332`).
- **Comparison:** the "compare part by part" sentence now names the credentials too (`:326`). Request and held credentials are different classes, so a whole-record comparison would never match.

Met.

### 9. Precise types
Met. `service_name` takes `str | WanKeep | None` in the request and `str | WanUnreported | None` in the read. Each is a plain one-member `Enum` in a `str` union, like the `vlan` and `lower_interface` fields already accepted. `HeldPppoeCredentials` is a frozen dataclass. Its `service_name` is keyword-only and has no default, like `lower_interface` (`:606`), so a driver must state it.

### 10. Proportionality
`yes`. The type checker now catches what it did not before: `NOT_REPORTED` passed in a write and `AS_HELD` returned from a driver's read. It costs one record. No runtime code goes into `testprotocols` (C1, C5); the conversion stays in `testoperations` (C6).

### 11. Method grain
No change to any member. No finding.

### 12. Unambiguous members
- **(a) "Nothing" values.** `service_name` `None` is "any service" in both records. "Not published" is `NOT_REPORTED`, and only the read admits it (`:599-600`).
- **(b) Enums.** `WanKeep` and `WanUnreported` no longer share a field type anywhere in the design. The cannot-tell value is on the read side only.
- **(c) Defaults.**
  - Request `service_name` keeps its default `None`, which means a value of its own ("any service"), never "keep". That is consistent with "Omission" and with the `vlan` reasoning now in open point 5 (`:1061-1063`).
  - Read `service_name` has no default.
- **(d)–(h)** No new finding.

Operation checks on `restore_request` (`:228-257`):
- It still names how it treats `NOT_REPORTED` (to `WanKeep.AS_HELD`), `UNREADABLE` (asks for `pppoe_password`, raises without it) and `DISABLED`.
- It now states that `DISABLED`, like `AS_HELD`, cannot be written after `remove_wan_connection`. This agrees with the error row at `:510`.
- It chooses nothing for the caller.

Met.

### Conditions
- C1 [was C1] (P1–P4, P6): deferred, as `:969-972` states. The 5 CPE gateway reference drivers implement the changed members before the `feat:` PR merges, or refuse per value or whole as the evidence tables state. This includes:
  - `HeldPppoeCredentials` from the reads, with `service_name` stated;
  - `NOT_REPORTED` and `AS_HELD`-only on the families that do not publish a part;
  - both IPv6 off values where the family holds them;
  - `remove_wan_connection` on 2 families, with the stub on 3.

  Each implementation has the plugin driver shape and acknowledges every call: it checks the device's immediate response, raises on a rejection, requires a published positive acknowledgement, and reads no state back after a write (`docs/archetypes/README.md`, "The reference corpus").

### Notes
- N1 (P3): The P3 heading (`:566`) still reads "model `PppoeCredentials`: the password is a `Secret`". The item now also adds `HeldPppoeCredentials`, as its Item line and the summary row say. The heading could name both.
