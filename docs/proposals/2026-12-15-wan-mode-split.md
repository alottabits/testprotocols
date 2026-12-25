# Proposal: WAN mode split

| Field | Value |
| --- | --- |
| Date | 2026-12-15 |
| Use case | `wan-mode-split` — maintainer-originated: a test reads a gateway's WAN connection, changes one part of it and puts it back, on every family, before 0.14.0 |
| Round | 1 |
| Status | `under review` |

Revised 2026-12-25, before the first review: read again against the own-state change and the accepted
driver rules. The IPv6 part, the PPPoE password, the unknown connection name, the
removal of a connection, the interface beneath it and the uplink name were added.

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
| P2 | The IPv6 part: the same split | no | extend |
| P3 | The PPPoE password is a `Secret` | no | extend |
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
      its place (``docs/archetypes/README.md``, "Nothing picked", "Unrecognised word")."""

      DHCP = "dhcp"
      STATIC = "static"
      PPPOE = "pppoe"
      UNKNOWN = "unknown"  # not stated, or a word with no member


  class WanLowerInterface(Enum):  # P6
      """What a write asks for the interface beneath a connection where it names none.

      A plain ``Enum``, not a ``StrEnum``: it never compares equal to an interface name.
      ``AS_HELD`` keeps the connection on the interface it is on; nothing is sent for it. For a
      connection the device does not hold it is a ``KeyError``: a new connection names its
      interface."""

      AS_HELD = "as_held"  # keep the interface the connection is on


  @dataclass(frozen=True)
  class WanConnectionConfig:
      """One WAN connection as a write takes it: its *name* (the uplink name ``wan_admin`` takes
      too), its *mode* and the mode-specific parts. A part that does not apply to the mode is
      ``None``, and under ``WanMode.AS_HELD`` both ``pppoe`` and ``static`` are; a configuration
      whose parts contradict its mode is rejected before any write. *vlan* ``None`` is an untagged
      uplink. *ipv6* ``None`` is a connection with no IPv6 part: IPv6 is off. *lower_interface* is
      the interface the connection is to run over, by the device's own name: beneath the tag of
      *vlan*, and beneath the PPPoE client. Every request states it: a name, or
      ``WanLowerInterface.AS_HELD``."""

      name: str
      mode: WanMode
      pppoe: PppoeCredentials | None = None
      static: StaticAddressing | None = None
      vlan: WanVlan | None = None
      ipv6: WanIpv6 | None = None
      lower_interface: str | WanLowerInterface = field(kw_only=True)  # always stated


  @dataclass(frozen=True)
  class HeldWanConnection:
      """One WAN connection as the reads return it. *pppoe* is filled exactly when *mode* is
      ``PPPOE``, *static* exactly when it is ``STATIC``. *vlan* ``None`` is an untagged uplink.
      *ipv6* ``None`` is a connection with no IPv6 part: IPv6 is off. *lower_interface* is the
      interface the connection runs over, by the device's own name: beneath the tag of *vlan*, and
      beneath the PPPoE client. ``None``: not reported, the device states no such interface.
      ``testoperations.wan_connection.restore_request`` gives the request that writes it back."""

      name: str
      mode: WanModeKind
      pppoe: PppoeCredentials | None = None
      static: StaticAddressing | None = None
      vlan: WanVlan | None = None
      ipv6: HeldWanIpv6 | None = None
      lower_interface: str | None = field(default=None, kw_only=True)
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

  *What `AS_HELD` covers.* The addressing method and its own parts: the PPPoE credentials and service
  name, or the static address, gateway and resolvers. The `vlan` and `ipv6` parts belong to no mode and
  are written as given. `AS_HELD` is accepted on every connection the device holds, also where the
  device states the mode.

  *Restore.* The mapping belongs in `testoperations` (rule C6 of the precise-types design). This is the
  helper with P2, P3 and P6 included:

  ```python
  from dataclasses import replace

  from testprotocols.models.networking import Secret, SecretForm


  def restore_request(
      held: HeldWanConnection, *, pppoe_password: Secret | None = None
  ) -> WanConnectionConfig:
      """The request that writes *held*, a record read earlier, back to the device.

      Each ``WanModeKind`` member becomes the ``WanMode`` member of the same name, and ``UNKNOWN``
      becomes ``AS_HELD``; the IPv6 part likewise, where ``STATIC`` with no address also becomes
      ``AS_HELD``. A *lower_interface* the read did not report becomes ``AS_HELD`` too. ``AS_HELD``
      puts nothing back: ``set_wan_connection`` refuses to change what is so read, and a change
      made by other means stays. After ``remove_wan_connection`` a request that holds ``AS_HELD``
      cannot be written (``KeyError``): what it would keep is gone.

      *pppoe_password* is written where the read gave the PPPoE password as ``UNREADABLE``, and is
      not used otherwise: a password the read gave is written back as read. Where it is needed and
      is ``None`` or itself ``UNREADABLE``, ``ValueError``. The helper never writes ``AS_HELD`` in
      place of a missing password, since changed credentials would then stay."""
      pppoe = held.pppoe
      if pppoe is not None and pppoe.password.form is SecretForm.UNREADABLE:
          if pppoe_password is None or pppoe_password.form is SecretForm.UNREADABLE:
              raise ValueError(f"{held.name}: the read gave no PPPoE password: pass pppoe_password")
          pppoe = replace(pppoe, password=pppoe_password)
      mode = (
          WanMode.AS_HELD if held.mode is WanModeKind.UNKNOWN else WanMode(held.mode.value)
      )
      lower = held.lower_interface
      return WanConnectionConfig(
          held.name,
          mode,
          pppoe,
          held.static,
          held.vlan,
          _ipv6_request(held.ipv6),
          lower_interface=WanLowerInterface.AS_HELD if lower is None else lower,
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
              lower_interface=WanLowerInterface.AS_HELD,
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
  | Any `set_wan_connection`, `AS_HELD` included, on a connection whose read raises | the no-acknowledgement error, naming what the read could not state |

  The fifth row: once such a mode is changed, no request restores it, since `AS_HELD` would keep the new
  mode. Removing the connection and creating it again (P4) is no way back either: a request cannot name the
  held method. It is a way out where the family can do both: the caller gets the mode asked for and gives up
  the held one knowingly. Elsewhere there is none. The message says which. In every row nothing is sent.

  *Nothing to send.* "Writing back what the read returned (`set(get())`) sends no write"
  (`docs/archetypes/README.md`, "Read and write reach") now holds through the helper. A driver that
  compares the held record with the request must compare part by part: two different dataclasses are
  never equal, so the old comparison would send every restore.

  | Part | Nothing is sent where |
  | --- | --- |
  | `mode`, `pppoe`, `static` | the request says `AS_HELD`; or the two modes have the same name and the parts are equal, addresses by value |
  | the password in `pppoe` | both sides are `CLEAR`, or both are `DEVICE_STORED`, with the same text; in every other case the driver cannot compare and sends it |
  | `vlan` | the two are equal |
  | `ipv6` | the request says `AS_HELD`; or both are `None`; or the two modes have the same name and the fields are equal |
  | `lower_interface` | the request says `AS_HELD`; or both hold the same name |

  *Docstring sentences.*
  - `WanMode`, `WanModeKind`, `WanConnectionConfig`, `HeldWanConnection`: as in the block above. The
    sentence of `WanMode` that begins "It is a read value: a write may carry it only for a connection that
    reads ``UNKNOWN``" is removed, not moved.
  - `wan_connection`, module: "The configuration is one record with a mode and mode-specific parts, the
    state a separate read record" becomes "The configuration is a request record and a read record, each
    with a mode and mode-specific parts, the state a record of its own".
  - `set_wan_connection`, added: "``WanMode.AS_HELD`` keeps the addressing method and its parts, and is
    accepted on every connection the device holds. Any other mode on a connection that reads
    ``WanModeKind.UNKNOWN`` is refused per value (``NotSupportedError``): no request could restore the
    held method. The way out, where the family can create a connection, is ``remove_wan_connection`` and
    a new write, which gives up the held method and what no read reports; elsewhere there is none."
- **Mechanism**: `extend`
  A driver alone cannot take `UNKNOWN` out of a request enum, and a defaulted field would leave the enum
  as it is. `WanConnection` owns the concern, so no new capability. No period, since nothing is released.
- **Placement**: promote (maintainer change): the enums and records in
  `testprotocols.models.cpe_gateway`, the helper in a new module `testoperations.wan_connection`.
- **Affected**: `WanConnection`, composed by `CpeGatewayDevice`. No released consumer: a 0.13.0 user
  notices nothing.
  - *Driver authors*: the two reads return `HeldWanConnection`; the write accepts `AS_HELD` and compares by
    part. Migration: "read into `HeldWanConnection`, accept `AS_HELD` on every held connection, compare the
    request with the held record part by part".
  - *Reference drivers*: 5 of 5 change the three members. Three compare whole records today. The one that
    keeps the mode as a separate device object has the most work: on a tag change under `AS_HELD` it moves the
    held address or client object, and takes its values from the device, not from the request.
  - *Exports and tests*: `models/__init__.py` exports `WanModeKind` and `HeldWanConnection`.
    `test_cpe_gateway_models.py`: the `WanMode` row (l.21) changes and a `WanModeKind` row is added;
    `HeldWanConnection` joins the frozen-record list (l.76), the field-order test (l.106, where
    `WanConnectionConfig` gains `lower_interface` at the end, with no default) and the re-export
    list (l.155). `test_unambiguous_members.py` l.2884: the pin of the removed sentence is replaced by pins
    of the new ones. New tests cover `restore_request`: every member, both password cases, `UNKNOWN`, an
    interface reported and not reported.
- **Neutrality evidence**: the reviewed-family list of the CPE gateway
  (`docs/architecture/cpe-gateway-protocol-design.md`). The cells are what the reference drivers do.

  | Family | Reads `UNKNOWN` for | Writes a mode change | `vlan` and `ipv6` with the mode kept |
  | --- | --- | --- | --- |
  | OpenWrt | a protocol with no member | yes | both |
  | prplOS | a mode word with no member | yes | both |
  | RDK-B | IPv4 switched off; a source word with no member | yes | both |
  | FRITZ!OS | every IP connection; every PPP type but the routed one | no, refused per value | refused per value |
  | RouterOS | never: the mode is which object carries the connection | yes | both, by moving the held object |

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
- **Proposed design**:

  ```python
  class WanIpv6Mode(StrEnum):
      """How the connection is to obtain its IPv6 address and prefix, or ``DISABLED``: the request
      enum. ``AS_HELD`` keeps the IPv6 part the connection holds, whatever it is; nothing is sent
      for the method."""

      DISABLED = "disabled"
      DHCPV6_PD = "dhcpv6_pd"
      SLAAC = "slaac"
      STATIC = "static"
      AS_HELD = "as_held"  # keep the IPv6 part the connection holds


  class WanIpv6ModeKind(StrEnum):
      """How the connection obtains its IPv6 address and prefix, as read: the result enum.

      ``UNKNOWN``: the device does not state the method, or does not state whether IPv6 is
      configured at all, or states a word this contract has no member for. An IPv6 address in use
      does not say how it was obtained, and a word that names only the link the method runs over
      does not either: a driver reports ``UNKNOWN`` and never picks a method."""

      DISABLED = "disabled"
      DHCPV6_PD = "dhcpv6_pd"
      SLAAC = "slaac"
      STATIC = "static"
      UNKNOWN = "unknown"  # not stated, or a word with no member


  @dataclass(frozen=True)
  class WanIpv6:
      """The connection's IPv6 part as a write takes it. *requested_prefix_length* is ``None``
      unless the mode is ``DHCPV6_PD`` and a length is requested; *static_address* is required
      under ``STATIC`` and ``None`` otherwise. Under ``AS_HELD`` both are ``None``."""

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

  *The caller must choose.* `ipv6=None` switches IPv6 off. To leave IPv6 alone, a request says
  `WanIpv6(WanIpv6Mode.AS_HELD)`. It is needed for the restore: a part that reads `UNKNOWN` has no other
  request that keeps it, and "Omission" forbids that `None` means it.

  *`AS_HELD` keeps the method, not the wiring.* Where the IPv6 part is a device object tied to the
  connection's interface, a write that moves the connection to a tagged interface moves that object with
  it. The method and its values stay as held.

  *Errors.* The table of P1 holds for the IPv6 part, with these cases:

  | Request | Error |
  | --- | --- |
  | `AS_HELD` with a length or an address; `STATIC` without an address | `ValueError`, from the arguments alone |
  | `AS_HELD` for a name the device does not hold | `KeyError` |
  | Anything but `AS_HELD`, `None` and `DISABLED` included, over a part that reads `UNKNOWN`, or `STATIC` with no address | `NotSupportedError`: no way back; the way out is that of P1 |
  | `AS_HELD` where the held part cannot stand beside the requested mode | `NotSupportedError`, naming both |

  *Settled scope.* Methods a device names and the enum lacks (IPv6 in a tunnel, a DHCPv6 address
  without a prefix) read `UNKNOWN` until after 0.14.0. So do the WAN modes of P1 in the same position
  (IPv4 switched off, DS-Lite). Rule 1 of "The cannot-tell member" asks for a member of its own for each;
  adding a member to a result enum later breaks no record and no signature.

  *Docstring sentences*: as in the block. `set_wan_connection`, added: "``WanIpv6Mode.AS_HELD`` keeps
  the IPv6 part. Any other IPv6 part, ``None`` included, over one that reads ``UNKNOWN``, or ``STATIC``
  with no address, is refused per value (``NotSupportedError``): no request could restore it. The way
  out is the same as for the mode."
- **Mechanism**: `extend`
  The same reasons as P1. An `UNKNOWN` in the present enum would repeat the breach P1 removes.
- **Placement**: promote, beside `WanIpv6Mode`.
- **Affected**: the same three members on 5 of 5 reference drivers; no released consumer. Migration for
  driver authors: "report `WanIpv6ModeKind.UNKNOWN` where the device does not state the method, where the
  driver raised or named one". `test_cpe_gateway_models.py`: the enum row (l.22) and the frozen-record list
  (l.75). `models/__init__.py` exports `WanIpv6ModeKind` and `HeldWanIpv6`.
- **Neutrality evidence**: as the reference drivers read it.

  | Family | IPv6 method today | With this item |
  | --- | --- | --- |
  | FRITZ!OS | `DHCPV6_PD` for any IPv6 address, `None` without one; the method is not published | `UNKNOWN`, with an address or without |
  | RDK-B | the source words `DHCP` and `PPP` both read `DHCPV6_PD`; another word raises | `PPP` and any other word read `UNKNOWN` |
  | prplOS | `ppp6` reads `SLAAC`; another word raises | a word with no member reads `UNKNOWN`; `ppp6`: see the check below |
  | OpenWrt | a tunnel protocol on the IPv6 interface raises, and a write replaces it | reads `UNKNOWN`; replacing it is refused |
  | RouterOS | the object that carries it: a DHCPv6 client (always `DHCPV6_PD`) or an address (`STATIC`) | the same, but a client that requests no prefix reads `UNKNOWN` |

  *Device checks.* (1) RDK-B `PPP` and prplOS `ppp6` name the link, and the two drivers read them as two
  different methods: which method does each stand for? Until a document says so, both read `UNKNOWN`, and
  a write that would only read back as `UNKNOWN` is refused. (2) FRITZ!OS documents an IPv6 connection
  status with the word `Unconfigured`: does it say that IPv6 is off? If so, `None` is read there.

### P3 — model `PppoeCredentials`: the password is a `Secret`

- **Item**: P3, model (`PppoeCredentials.password`).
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
      """The PPPoE session's credentials. *password* is a ``Secret``: on a read in the form the
      family gives it (``CLEAR``, ``DEVICE_STORED`` or ``UNREADABLE``), on a write ``CLEAR`` or
      ``DEVICE_STORED``. A family with no input form for stored text refuses ``DEVICE_STORED`` per
      value (``NotSupportedError``); ``UNREADABLE`` is malformed on a write (``ValueError``). Where
      the read gave ``UNREADABLE``, the caller supplies the password, or keeps the held
      credentials with ``WanMode.AS_HELD``. *password* is left out of ``repr``. *service_name* is
      ``None`` when the session accepts any access concentrator's service."""

      username: str
      password: Secret = field(repr=False)
      service_name: str | None = None
  ```

  The field keeps its place and stays required. The class serves both records: like `Secret`, it is one
  type for the request and the read.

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
  A retype of an unreleased field. A second, optional field beside the text would give two places for one
  password.
- **Placement**: promote. The type exists.
- **Affected**: 5 of 5 reference drivers, in the read and the write; no released consumer. Migration:
  "pass `Secret(SecretForm.CLEAR, text)`; fill the password from the read, `UNREADABLE` where the read
  gives no form a write can take". `test_secret_fields_repr.py` (l.44 and l.89 to l.96) builds the record
  with a `Secret`.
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
  created stays on the device, against the "Undo" rule.
- **Proposed design**: added to `set_wan_connection`:

  > A name the device does not hold is created where the family can create a connection under it, and raises
  > ``KeyError`` otherwise; ``remove_wan_connection`` takes a created connection away. A write that creates
  > names the interface beneath (``lower_interface``). ``AS_HELD``, for the mode, the IPv6 part or that
  > interface, raises ``KeyError`` for such a name in every family: nothing is held to keep.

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
          restored. A connection whose read did not state its method, its IPv6 method or the
          interface beneath it cannot be created again from that read.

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

  *What the way back covers.* The record names the interface beneath the connection (P6), so a removed
  connection written back from its earlier read returns where it was, with its tag, method, addresses and
  IPv6 part. What still does not come back:

  | Lost | What the caller can do |
  | --- | --- |
  | Settings no read reports: the MTU, further options of the client or of the tagged interface, an IPv6 part's place on another interface than the connection's | nothing through the contract |
  | The name of a tagged interface that the driver did not name | nothing; the driver makes one under its own name, and a rule that named the old one does not find it |
  | The PPPoE password, where the read gave `UNREADABLE` | pass it to `restore_request` |
  | The administrative state, which this record does not hold | `WanLinkAdmin` |
  | The whole connection, where the read gave a method as `UNKNOWN`, a `STATIC` IPv6 part with no address, or no interface | do not remove it: the write back raises `KeyError` |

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
  RouterOS the requests before the rejection stand.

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
  > device's own key of that uplink, never by a label.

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
  bed with such an interface.
- **Mechanism**: `extend`
  The present sentence fixes the name, so a driver cannot depart from it alone. No member and no field.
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

- **Item**: P6, model (`lower_interface` in both records; `WanLowerInterface`, new).
- **Need**: no record says which interface a WAN connection runs over. A test that removes a connection
  cannot create it again where it was. And a write that creates one leaves the place to the driver: one
  reference driver takes the first Ethernet port of the WAN list, the other creates a connection over no
  interface at all, which cannot carry a tag. Neither tells the caller. "Nothing picked"
  (`docs/archetypes/README.md`) asks for the opposite.

  *What was checked.* `port_status` reports ports, not which one a connection uses. `WanUplinks` and
  `WanLinkAdmin` name the connection, not what is beneath it.
- **Proposed design**: the field and the enum are in the blocks of P1. The place is a setting of the
  connection, so it is read and written with it.

  | | In the read | In the request |
  | --- | --- | --- |
  | a name | the connection runs over this interface | put the connection on this interface |
  | no name | `None`, the default: not reported, the device states no such interface | `AS_HELD`: keep the interface the connection is on |

  The request has no default: the caller states a name or `AS_HELD`, as with the switch of
  `Tr069Client.set_acs`. "Omission" (question 12) forbids that a missing value means "leave as is".
  `AS_HELD` does not mean "the device
  chooses" for a new connection: it is a `KeyError` there, as for the mode. So a caller who creates names the
  place, and no driver picks one.

  A plain change, and a new connection:

  ```python
  def to_dhcp_and_second_connection(wan: WanConnection) -> None:
      wan.set_wan_connection(
          WanConnectionConfig("wan", WanMode.DHCP, lower_interface=WanLowerInterface.AS_HELD)
      )
      wan.set_wan_connection(WanConnectionConfig("wan2", WanMode.DHCP, lower_interface="eth2"))
  ```

  As before, a request that leaves out `vlan` and `ipv6` asks for an untagged connection with IPv6 off.

  *Which name.* The device's own name of the interface, never a label or a description. For a port it is
  the name `port_status` gives.

  | The connection | What `lower_interface` names |
  | --- | --- |
  | untagged | the interface it runs over |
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
  | Any name, on a family that states no such interface or has no documented form to write it | `NotSupportedError`: no documented form |
  | A name, over a held connection whose read gives `None` on a family that can write it | `NotSupportedError`: no way back; the way out is to remove the connection and create it |
  | The name of a tagged interface | `NotSupportedError`: it would read back as another name and a tag; the way out is to name the interface beneath and state the tag in `vlan` |
  | An interface on which the reads would not report the connection | `NotSupportedError`: it would not read back; the message says which interfaces qualify |

  *Docstring sentences.* `WanLowerInterface` and the two records: as in the blocks of P1.
  `set_wan_connection`, added: "``lower_interface`` moves the connection to the named interface, its tag
  and IPv6 part included; ``WanLowerInterface.AS_HELD`` keeps the one it is on. Every request states one of the two. A family that
  states no such interface refuses any name (``NotSupportedError``)." In the module docstring, the "In
  scope" list "(mode, credentials, static addressing, tag, IPv6 part)" becomes "(mode, credentials, static
  addressing, tag, IPv6 part, the interface beneath)".

  *The alternatives.*

  | Alternative | Why not |
  | --- | --- |
  | `str \| None` in the request, `None` = keep, or the driver's choice for a new one | Two meanings in one value |
  | A member "the device chooses" | No reviewed family has such a setting; the choice would be the driver's |
  | The name in `WanVlan` | An untagged connection has a place too |
  | The path of interfaces, tag and PPP included | Repeats `vlan` and `mode`, and can contradict them |
- **Mechanism**: `extend`
  A driver has no place to report the name. The record owns the concern, so no new capability.
- **Placement**: promote, on the core records. 2 of 5 reviewed families state and write it, which is what
  "Visibility" (question 12) asks of a field; the others report `None` and refuse a name.
- **Affected**: `WanConnection`, composed by `CpeGatewayDevice`. Both records are new after 0.13.0: a
  0.13.0 user changes nothing.
  - *Driver authors*: "report the interface beneath in `HeldWanConnection.lower_interface`, or `None`; write
    a name or refuse it; for a new connection take the interface from the request, and raise `KeyError` for
    `AS_HELD`; every request you build states `lower_interface`, `AS_HELD` where nothing should move".
  - *Reference drivers*: 2 of 5 read and write it, and stop choosing a place. The other 3 refuse a name.
  - *Exports and tests*: `models/__init__.py` exports `WanLowerInterface`. `test_cpe_gateway_models.py`
    pins that it is a plain `Enum`, that the field is keyword-only in both
    records, that the request has no default for it, and that the read's is `None`.
- **Neutrality evidence**:

  | Family | What the device holds | Read | Written |
  | --- | --- | --- | --- |
  | OpenWrt | the interface section's `device`, one name, or the older `ifname` (netifd `interface.c`, l.65, l.67 and l.966 to l.970); beneath a tag, the `ifname` of the `8021q` device | the name; `None` where the section holds neither | yes, as `device` |
  | RouterOS | the `interface` of the DHCP client ("Interface the DHCP client runs on."), of the address or of the PPPoE client; beneath a tag, the `interface` of the VLAN interface | the name; a PPPoE client can hold several: raises | yes; for `DHCP` and `STATIC` only an interface in the WAN interface list, since the reads report no other |
  | RDK-B | the WAN manager's interface has two writable strings, `Name` and `BaseInterface` (`RdkWanManager_v2.xml`, l.219 and l.231); the page does not say which one names the port | `None` until checked | refused until checked |
  | prplOS | an IP interface refers to the one beneath by a path, `LowerLayers`, which is writable; how the WAN manager's own interface refers to it is not established | `None` until checked | refused until checked |
  | FRITZ!OS | no interface name; `WANAccessType` states the medium (`DSL`, `Ethernet`) | `None` | refused |

  *Device checks.* RDK-B: what do `Name` and `BaseInterface` hold on a running device, and does a write of
  one move the connection? prplOS: which object ties a WAN mode to its port, and can it be written?
  RouterOS: how does a read print a PPPoE client over two interfaces?

## Records the `feat:` PR updates

- `docs/architecture/precise-types-design.md`, "The cannot-tell member": the sentence "`WanMode` breaks
  rule 2 as `StpMode` does" (l.392) gets a dated replacement: `WanMode` / `WanModeKind` and `WanIpv6Mode` /
  `WanIpv6ModeKind` are further instances of rule 2, as `AcsClientSwitch` / `AcsClientSwitchKind` (l.189).
- `docs/architecture/cpe-gateway-protocol-design.md`: a dated delta after the one of 2026-12-20. It
  supersedes the write sentence of the 2026-12-09 delta (l.3223), and the password and mode sentences of §6
  (l.779 and l.1472), of the table of writes (l.1429, where the removal gets a row), of §8 (l.1992, l.2069, l.2070 and l.2103) and of row M6 (l.2660).
- `packages/testprotocols/GAPS.md`: the entry "2026-12-13 — `WanMode`: split into a request enum and a
  result enum" is closed. In "2026-12-13 — reversible writes", the CPE gateway pass no longer lists
  `PppoeCredentials.password`. The PPP session entry (l.2104) cites the new form. One entry is added
  (P5). No `SPLITS.md` entry: no member moves between capabilities.
- `CHANGELOG.md`, all under `[Unreleased]`. *Breaking for driver authors*: the row on `WanMode.UNKNOWN`
  (l.1060) is replaced by rows for P1 to P4 and P6 with the migration lines above; it says that no released
  version carries the earlier shape, and gives the stub of P4. *Added*: the `WanConnection` row (l.1734) gains
  `remove_wan_connection`; the models row (l.1797) gains the five new names, the field
  `lower_interface` and its sentence on the password; `testoperations.wan_connection:restore_request`. *Consumer action*: in the
  temporary row at l.4099 only `WanMode.UNKNOWN` is rewritten; `USB`, `XPON` and `THREAD` stay.

## Decisions reopened

| Decision | Where recorded | Item | Why |
| --- | --- | --- | --- |
| A write may carry `WanMode.UNKNOWN` for a connection that reads it | the gateway design, delta of 2026-12-09 | P1 | Rule 2; one value, two meanings |
| The PPPoE password becomes a `Secret` in the CPE gateway pass, after 0.14.0 | `GAPS.md`, 2026-12-13 | P3 | One unreleased field now, a deprecation of the field and of the helper later |
| The PPPoE password is `None` on every read, "because no column returns a stored secret" | the gateway design, §6 | P3 | One family returns it in clear |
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
9. **Precise types.** Closed enums, frozen records, `Secret`; no `Any`.
10. **Proportionality.** Three enums (one with a single member), two records, one field in each
    connection record, one member and one helper are added. No runtime code in
    `testprotocols`. No `OTHER` member.
11. **Method grain.** One write and two reads, as before, and one removal. *Granularity*: the connection stays
    one object, and its removal belongs to one function. *Orthogonal*: the removal leaves the zone's list alone.
12. **Unambiguous members.** Each value has one meaning; `AS_HELD` is an explicit choice and `UNKNOWN` is
    read only. *Omission*: no `None` means "leave as is", and every request states
    `lower_interface`. *Kinds of state*: the modes are settings; the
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
11. The interface beneath a WAN connection gets a field in 0.14.0, so that a removed connection can be
    created again where it was (P6).

## Open points

Each is written above as recommended.

1. **A password passed to `restore_request` that the read made unnecessary** (P1): not used, no error.
   Recommended, so that one test runs on every family. The alternative is a `ValueError`.
2. **`STATIC` IPv6 with no address** (P2): restored as `AS_HELD`, and a change over it is refused.
   Recommended: `STATIC` without an address is then a `ValueError` on every family.
3. **A word that names only the link** (P2, device check 1): `UNKNOWN` until a document names the method.
   Recommended over the two present readings, which disagree.
4. **Uplinks that share an interface** (P5): only these take their own key; one alone keeps the interface's
   name. Recommended, since no name reported today changes. The alternative, the own key for every uplink of
   such a family, renames them all.
5. **`lower_interface` is always stated in a request** (P6): a required keyword, a name or `AS_HELD`.
   Recommended: "Omission" says that a missing entry never means "leave as is", and `Tr069Client.set_acs`
   takes its `AS_HELD` with no default for that reason. The cost is one more argument in every request, also
   on the 3 families that state no such interface. The alternative is a default of `AS_HELD`, which would need
   an exception to "Omission".
6. **A connection over no interface**, which one reviewed family can hold (P6): it reads `None`, as "not reported", and
   once removed it is not created again. Recommended, since only one family shows it. The alternative is a
   value of its own in both records.

## Out of scope

- `StpMode`, the other recorded breach of rule 2, `BridgeConfig.stp_mode` included: it is released and
  takes the deprecation path in its own proposal.
- New members for the modes that read `UNKNOWN` (decision 10).
- The two passwords of `AcsConfig`, and the Wi-Fi passphrase: other proposals.
- The driver work for several uplinks on one interface (P5).
- The WAN MTU: an unreported setting, which the driver names.
- The restore mapping of the remote-login modes: the reversible-writes follow-up.
