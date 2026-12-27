# Proposal: home-gateway records

| Field | Value |
| --- | --- |
| Date | 2026-12-25 |
| Use case | `home-gateway-records` — maintainer-originated: a test reads, changes and restores a home gateway's host blocks, USP controllers, DNS host overrides and ACS configuration, and reads its hosts, without losing what the device holds, before 0.14.0 |
| Round | 2 |
| Status | `accepted` |

## Summary

Six records of the CPE gateway state less than the devices hold. A read then raises for the whole list,
leaves something out, or cannot be written back.

| Item | Subject | Released in 0.13.0 | Mechanism |
| --- | --- | --- | --- |
| P1 | model `HostBlock`: every weekly window of a host | no | extend |
| P2 | capability `UspAgent`: a list of controllers, each with its own state | no | extend |
| P3 | model `DnsHostOverride`: its state, and whether it answers names below | no | defaulted field |
| P4 | model `AcsConfig`: the two passwords as `Secret` | no | extend |
| P5 | model `LanHost`: every address of a host | no | extend |
| P6 | model `WpsState`: a session whose method the device does not state | no | extend |

**Why before 0.14.0.** None of these records or members is in 0.13.0. Until 0.14.0 is released they can
change freely. After it, each change of a field needs a deprecation period.

**Order.** This change lands after the implementation of
`docs/proposals/2026-12-24-driver-rules.md` ("the driver rules" below), whose terms and error classes
it uses. Where both change a docstring, the sentences here are added to the text the driver rules leave.

**Counts.** The CPE gateway archetype has five reviewed families. Three of them implement the `usp` tier. In
the evidence tables, "page" means that the
family's own document or source shows it, and "driver" that only its reference driver does. A driver is
a claim, not evidence. "n.e." means not established.

## Items

### P1 — model `HostBlock`: every weekly window of a host

- **Item**: P1, model (`HostBlock`, `WeeklySchedule`) and the docstrings of `HostFilter`.
- **Need**: `HostBlock.schedule` holds one window with one set of days. "School nights from 21:00,
  weekends from 23:00" cannot be written. A device that holds it makes `get_host_block` raise, and
  `list_host_blocks` raises for every other host as well. Where a device holds one entry per window, one
  driver reports the first entry only, and `unblock_host` removes only that one: the host stays blocked
  after an acknowledged removal. No other member holds a block with a schedule.
- **Proposed design**:

  ```python
  from dataclasses import dataclass

  from testprotocols.models.cpe_gateway import WeeklySchedule


  @dataclass(frozen=True)
  class HostBlock:
      mac: str
      schedules: frozenset[WeeklySchedule] = frozenset()  # empty = at all times
      enabled: bool = True
  ```

  *schedules* replaces *schedule*. The fields of `WeeklySchedule` do not change. A set, because no
  reviewed page gives the windows an order.

  1. **One block per host.** The block is the times at which the host is blocked, not the device's
     entries. A device may hold it in several entries, or as the times at which the host is allowed.
  2. **One spelling.** Different windows can state the same times. A read therefore reports the times in
     one form, and a write accepts any form:

     | Written | Read |
     | --- | --- |
     | Sun–Thu 21:00–07:00; Fri, Sat 23:00–09:00 | the same |
     | Mon 08:00–12:00; Mon 10:00–14:00 | Mon 08:00–14:00 |
     | Fri 18:00–00:00; Sat 00:00–06:00 | Fri 18:00–06:00 |
     | Mon 00:00–00:00; Tue 00:00–06:00 | the same |
     | all seven days 00:00–00:00 | the empty set |

  3. **Two states of one host.** A device can hold one entry of a host switched on and another switched
     off. Each is true. The list read reports both, as the driver rules say for two entries of one key
     (P3 there). The keyed read returns one record and cannot state both, so it raises.
  4. **Removal** takes every entry of the host. An entry that names other hosts too is kept for them.
  5. **Several entries, one change.** Where the family commits as one, the new entries and the removal of
     the old ones go in one commit. Elsewhere the change is several steps, also where a family changes one
     entry in several steps, and between them the host is blocked at other times
     than either block states. The driver's `lossy:` line says so, with its source, and says whether the
     host is then blocked too much or too little. Where the family allows the choice, the driver takes the
     order that blocks too much.

  *Docstring of `WeeklySchedule`*, **replaced** (unreleased). Today:

  > The days and the daily window a block applies on; an *end* before *start* runs past
  > midnight.

  It becomes:

  > The days and the daily window a block applies on. *days* are the days the window starts on. An
  > *end* before *start* runs past midnight, and an *end* equal to *start* is 24 hours. The record
  > holds no check: a driver given empty *days* raises ``ValueError``.

  *Docstring of `HostBlock`.* The first paragraph is **replaced** (unreleased). Today:

  > A per-host block of traffic through the gateway. *mac* is the canonical lowercase
  > colon-separated form; *schedule* is ``None`` for a block that applies at all times.

  It becomes:

  > A per-host block of traffic through the gateway. *mac* is the canonical lowercase
  > colon-separated form. *schedules* are the weekly windows the block applies in; the empty set is a
  > block that applies at all times.
  >
  > *schedules* states the times at which the host is blocked, whatever entries the device holds them
  > in. A read reports them in one form: times that overlap or adjoin are one run; a run of at most 24
  > hours is one window, and a longer one is split every 24 hours from its start; windows with the same
  > start and end are one ``WeeklySchedule`` with all their days; and windows that cover the whole week
  > read as the empty set. A write accepts any set of windows and compares the times, not the windows.

  The paragraph on ``enabled`` stays.

  *Docstring of `HostFilter.block_host`.* The sentence "A ``WeeklySchedule`` whose ``end`` is before its
  ``start`` runs past midnight; ``None`` blocks at all times." is **replaced** (unreleased) by:

  > After the write the host is blocked at the times ``HostBlock.schedules`` states and at no other,
  > also where the device held its block in several entries. Times the family cannot hold are refused
  > per value.
  >
  > Where the device holds entries of the host both switched on and switched off, the write is refused
  > per value, naming the entries, and nothing is sent: ``unblock_host`` first is the way out. An entry
  > that names other hosts too is changed for this host only.

  *Docstring of `HostFilter.unblock_host`.* One paragraph is **added** after the ``KeyError`` sentence:

  > Every entry of the host is removed, one switched off and one the read raises over included. An entry
  > that names other hosts too stays for them. Afterwards the device holds no block on *mac*.

  *Docstring of `HostFilter.get_host_block`.* One paragraph is **added**:

  > Where the device holds entries of the host both switched on and switched off, one record cannot
  > state them: the read raises the no-acknowledgement error, naming the entries.
  > ``list_host_blocks`` reports them.

  *Docstring of `HostFilter.list_host_blocks`*, **replaced** (unreleased). "Return every host block,
  every ``mac`` canonical." becomes:

  > Return every host block, every ``mac`` canonical.
  >
  > A host has one record, however many entries the device holds for it. Only where some of its entries
  > are switched on and others off does it have two: one with the times of the entries switched on, and
  > one, ``enabled=False``, with the times of those switched off. A held entry whose times cannot be
  > stated makes the read raise the no-acknowledgement error, naming the entry.

  *Errors*, by the driver rules (P7 there):

  | The case | The error |
  | --- | --- |
  | Empty *days* | `ValueError` |
  | Times, or `enabled=False`, that the family has no form for | `NotSupportedError`, naming the value and the way out |
  | `block_host` on a host held in both states | `NotSupportedError`, naming the entries; `unblock_host` first |
  | `unblock_host` or `get_host_block` on a host with no block | `KeyError` |
  | A held entry whose times cannot be stated (a daily allowance with no start time; a window switched off inside an entry) | the no-acknowledgement error, naming the entry; `block_host` raises the same, and `unblock_host` is sent |
  | The device rejects what was sent | a rejection error, naming the step |

  *Choice of the author:* the list read reports two records for a host held in both states. The
  alternative is to raise. That is the failure this item removes: one host would again make the read of
  every other host fail. The list read still raises where nothing true can be said of an entry's times.
- **Mechanism**: `extend`
  A second field beside *schedule* (rung 3) would give one block two places for its windows. The record is
  unreleased and is edited in place.
- **Placement**: promote — `testprotocols.models.cpe_gateway`, `testprotocols.host_filter`.
- **Affected**: `HostFilter` on the CPE gateway: all five drivers. No `testoperations` operation reads the
  record.
- **Neutrality evidence**:

  | Family | What the device holds | Windows per host | A switch |
  | --- | --- | --- | --- |
  | prplOS | page: one access-control entry per MAC, with a table of schedules that state when access is allowed; with the policy `Deny` the host is always blocked | several | page: on the entry, and on each schedule |
  | OpenWrt | page: firewall rules with a source MAC, week days, a start and a stop time | one per rule, several rules | page: per rule |
  | RDK-B | page: access policies with a list of MACs, days, a start and an end time | one per policy, several policies | page: per policy |
  | FRITZ!OS | page: a filter profile with a timetable, "List of all points of allow and disallow" | several | none: a stored block that is off has no form (driver) |
  | RouterOS | page: a kid-control entry with one field per week day, typed `multi`; an empty day allows no access | several | page: the entry's *disabled* flag |

  *Documents*: prplOS `tr181-hosts`, `hosts-accesscontrol-definitions.odl` and README; OpenWrt `firewall4`,
  `fw4.uc`; RDK-B `TR181-USGv2.XML`, `X_CISCO_COM_Security.InternetAccess.AccessPolicy`; FRITZ!OS TR-064,
  X_AVM-DE_HostFilter; RouterOS CLI reference, `/ip/kid-control`.

  *What drivers do today.* prplOS, FRITZ!OS and RouterOS raise where the windows differ by day. RDK-B
  finds and removes the first policy of a host only, lists such a host twice, and raises over a policy
  that names several hosts. FRITZ!OS reads an end equal to the start as no time at all, prplOS as 24 hours.

  *A change in several entries.* OpenWrt changes them in one commit. RDK-B holds one policy per window, and
  no commit across policies is established: its driver adds and rewrites first and removes last, so the
  host is blocked too much meanwhile. prplOS changes one entry in several steps. RouterOS and FRITZ!OS
  hold one entry.

  *Corpus impact*: four families can write several windows, RouterOS several on one day after a device
  check. FRITZ!OS has no action that creates a profile, so it writes the times an existing profile holds
  and refuses others per value, as today.

### P2 — capability `UspAgent`: a list of controllers, each with its own state

- **Item**: P2, capability protocol (`UspAgent`) and its model `UspController`.
- **Need**: `get_controller` returns one controller, and `set_controller` writes "the agent's controller".
  One family holds a table. Its driver reads the first enabled entry, and its write deletes every other
  controller, so a test that adds its own removes the operator's, with credentials no read returns.
  The state of a controller cannot be read or written, and nothing removes one, so a test cannot put back
  a device that had none.
- **Proposed design**:

  ```python
  from dataclasses import dataclass, field
  from typing import Protocol, runtime_checkable

  from testprotocols.models.cpe_gateway import UspAgentState, UspTransport


  @dataclass(frozen=True)
  class UspController:
      endpoint_id: str  # the key
      transport: UspTransport
      host: str
      port: int
      path: str | None
      tls: bool
      enabled: bool = field(default=True, kw_only=True)  # the controller's own state


  @runtime_checkable
  class UspAgent(Protocol):
      def set_controller(self, controller: UspController) -> None: ...
      def remove_controller(self, endpoint_id: str) -> None: ...
      def list_controllers(self) -> list[UspController]: ...
      def get_agent_state(self) -> UspAgentState: ...
  ```

  `list_controllers` replaces `get_controller`. `remove_controller` is new. `set_controller` keeps its
  signature and concerns one controller.

  1. **Key.** *endpoint_id* identifies a controller. It is an identifier of the protocol, not a host name,
     and is compared as written.
  2. **The others stay.** Adding, changing or removing one controller leaves the others as held.
  3. **The last controller** can be removed like any other. The list is then empty.
  4. **Settings without a field** are never the driver's choice. A new controller takes the device's own
     default for each. Where the family requires one and documents no default, the add is refused, naming
     the setting.
  5. **A removal is sent**, also over a controller with a credential no read returns. The driver rules
     decide this (P2 there): "The removal takes the object whole, settings no read reports included."
     A change that would lose the credential is refused, because the caller did not ask for that. A removal
     asks for the controller to be gone. The member states the loss.
  6. **An agent that holds one controller only.** Another *endpoint_id* is refused while one is held. The
     driver never replaces it unasked.

  *Module docstring.* "In scope: the controller endpoint and transport (write, read), the agent's own
  endpoint identifier." becomes "In scope: the agent's controllers (write, remove, read), the agent's own
  endpoint identifier."

  *Docstring of `UspController`*, **replaced** (unreleased). Today:

  > The controller the USP agent connects to. *path* is the WebSocket resource path and
  > ``None`` on the other transports, which have none.

  It becomes:

  > One controller of the USP agent. *endpoint_id* is the controller's endpoint identifier and the key,
  > compared as written. *path* is the WebSocket resource path and ``None`` on the other transports,
  > which have none.
  >
  > ``enabled`` is the controller's own administrative state: ``False`` means the device holds the
  > controller switched off; ``True`` otherwise. A family whose controllers have no such switch reads
  > ``True`` and refuses ``False`` per value.
  >
  > The credentials the agent uses with the controller, and the rights the controller has on the
  > device, are not reported; the driver's docstring names those the family holds.

  *Docstring of `UspAgent.set_controller`.* The first sentence, "Write the agent's *controller*; paired
  read ``get_controller``.", is **replaced** (unreleased) by:

  > Add *controller*, or change the held one with its ``endpoint_id``; paired read
  > ``list_controllers``. Every other controller stays as held.
  >
  > A new controller takes the device's own default for each setting the record has no field for; where
  > the family requires such a setting and documents no default, the add is refused per value, naming
  > it. A change keeps those settings as held. Where the family can make the change only
  > by removing the controller and adding it again, and holds a credential that no read returns, the
  > change is refused per value: ``remove_controller`` first is the way out. A family that holds one
  > controller refuses another ``endpoint_id`` per value while one is held, naming the held one, with
  > the same way out. Where the device holds two controllers with this ``endpoint_id``, the write is
  > refused per value, naming them, with the same way out.

  In the failure paragraph, "the as-found controller configuration" becomes "the as-found controller list".

  `UspAgent.remove_controller`, new docstring:

  > Remove the controller *endpoint_id*; paired read ``list_controllers``.
  >
  > Raises ``KeyError`` if the agent holds none. The removal takes the controller whole, settings no
  > read reports included, and every held entry with that ``endpoint_id``. A credential or an access
  > right goes with it: ``set_controller`` brings back what ``UspController`` states and nothing more.
  > The last controller is removed like any other: the list is then empty.
  >
  > A write rejected at any step raises naming the step; the driver puts nothing back. The state is then
  > the as-found controller list where the family commits atomically, otherwise the steps applied before
  > the rejection.

  `UspAgent.list_controllers`, new docstring:

  > Return every controller the agent holds, one switched off with ``enabled=False``; the empty list
  > where it holds none. Two held entries with one ``endpoint_id`` are both reported. A controller the
  > family keeps outside its configured controllers, for a service of its own, is left out; the driver's
  > docstring names it.

  *Errors*, by the driver rules (P7 there):

  | The case | The error |
  | --- | --- |
  | A *path* on a transport other than WebSocket; an empty *endpoint_id* | `ValueError` |
  | A transport, or `enabled=False`, the family has no form for; a second controller where the family holds one; a change that would lose a credential; an add that requires a setting with no field and no documented default; two held entries of the key | `NotSupportedError`, naming the value and the way out |
  | `remove_controller` on an *endpoint_id* the agent does not hold | `KeyError` |
  | A held controller whose transport is not recognised | the no-acknowledgement error, naming the entry |
  | The device rejects what was sent | a rejection error, naming the step |

- **Mechanism**: `extend`
  The state alone would be a defaulted field. The table and the removal need members, and they belong to the
  capability that owns the concern.
- **Placement**: promote — `testprotocols.usp_agent`, `testprotocols.models.cpe_gateway`. The table is by
  page on one family. It is promoted because the members are unreleased, and because a list also states
  truthfully what an agent with one controller, or with none, holds. A single-controller read does not.
- **Affected**: `UspAgent` in the `usp` tier: three drivers.
- **Neutrality evidence**:

  | Family | Controllers | Switch | Removal |
  | --- | --- | --- | --- |
  | FRITZ!OS | page: a table, read by index and count | page: `SetUSPControllerEnableByIndex` | page: `DeleteUSPControllerByIndex` |
  | prplOS | driver: one instance of `LocalAgent.Controller` in the agent's reset file; several n.e. | driver: `Enable` of that instance | n.e. |
  | RDK-B | driver: the same | driver: the same | n.e. |

  FRITZ!OS has an action to add a controller and none to change one, except for its switch. Its read
  returns the user name and not the password. It also returns the access rights. That the endpoint
  identifier is unique in the table is not stated. Its add takes the access rights, a user name and a
  password. The page gives every right the default 0, and lets the user name and the password be empty. A
  new controller there has no rights and no credential; the driver, which grants every right today, stops
  doing so.

  *Document*: FRITZ!OS TR-064, X_AVM-DE_USPController, version 6. Its MyFRITZ controller has a switch
  of its own and is not in the table; it stays out of the list, and the driver's docstring says so.

  *Corpus impact*: FRITZ!OS holds several, and changes only the switch of a controller that has a user
  name, carrying the rights and topics its read returns through every other change. prplOS and RDK-B hold
  one until a device check shows more.

### P3 — model `DnsHostOverride`: its state, and whether it answers names below

- **Item**: P3, model (`DnsHostOverride`) and the docstrings of `DnsForwarder`.
- **Need**: the record holds a name and an address. Two things are missing.
  - *State.* Two families hold an override switched off. Their read raises for the whole list, and
    adding the same override switches it on without saying so.
  - *Reach.* An entry can answer *name* alone, or every name below it too. One driver writes the second
    form and reads it as an ordinary override; another ignores the setting. A test that overrides
    `example.com` cannot see that `www.example.com` is answered as well.
- **Proposed design**:

  ```python
  from dataclasses import dataclass, field


  @dataclass(frozen=True)
  class DnsHostOverride:
      name: str
      address: str
      enabled: bool = field(default=True, kw_only=True)  # the override's own state
      match_subdomains: bool = field(default=False, kw_only=True)  # names below it too
  ```

  The key stays *name* and *address*. The two new fields are settings of the override, not part of the key.

  *Docstring of `DnsHostOverride`*, **replaced** (unreleased). "One name the forwarder answers itself with
  *address*." becomes:

  > One name the forwarder answers itself with *address*. *name* and *address* together identify the
  > override: one name with two addresses is two overrides.
  >
  > ``enabled`` is the override's own administrative state: ``False`` means the device holds the
  > override switched off; ``True`` otherwise. *match_subdomains* is ``True`` where the override also
  > answers every name below *name*, at any depth, unless another entry of the device answers that
  > name; it is ``False`` where the override answers *name* alone. A family that has no form for a value
  > of either field refuses it per value and never reads it.

  *Docstring of `DnsForwarder.add_host_override`.* "Add the host *override*; paired read
  ``list_host_overrides``." is **replaced** (unreleased) by:

  > Add the host *override*, or change the held one with its name and address; paired read
  > ``list_host_overrides``. Both ``enabled`` and ``match_subdomains`` are written. Where the device
  > holds two entries with that name and address, the write is refused per value, naming them:
  > ``remove_host_override`` first is the way out.

  and one paragraph is **added** at the end of the docstring:

  > A write rejected at any step raises naming the step; the driver puts nothing back. The state is then
  > the as-found override list where the family commits atomically, otherwise the steps applied before
  > the rejection.

  *Docstring of `DnsForwarder.remove_host_override`.* Two paragraphs are **added** at the end:

  > ``enabled`` and ``match_subdomains`` are not part of the key: the removal ignores them, and takes
  > every held entry with that name and address.

  > A write rejected at any step raises naming the step; the driver puts nothing back. The state is then
  > the as-found override list where the family commits atomically, otherwise the steps applied before
  > the rejection.

  *Docstring of `DnsForwarder.list_host_overrides`*, **replaced** (unreleased). "Return every configured
  host override." becomes:

  > Return every configured host override, one switched off with ``enabled=False``. Two held entries
  > with one name and address are both reported. An entry that matches names by a pattern, or answers
  > with anything but an address, is not a host override; the driver's docstring names such entries.

  *Errors*: a value the family has no form for, and a write over two held entries of one key, are
  `NotSupportedError`. `remove_host_override` keeps its `KeyError`.
- **Mechanism**: `defaulted field`
  No lower rung fits: no field or member states either setting.
- **Placement**: promote — `testprotocols.models.cpe_gateway`, `testprotocols.dns_forwarder`. Two
  families document each field.
- **Affected**: `DnsForwarder` on the CPE gateway: all five drivers.
- **Neutrality evidence**:

  | Family | `enabled=False` | `match_subdomains=False` | `match_subdomains=True` |
  | --- | --- | --- | --- |
  | RouterOS | page: the entry's *disabled* flag | page: `match-subdomain`, default no | page: the same field |
  | prplOS | page: `Enable` of the host entry | page: "the translation of a LAN hostname to an IP address", with one full name | no field on the page: refused |
  | OpenWrt | driver: none, refused | page: `config domain` and `config hostrecord` | page: `list address`, dnsmasq's `--address` "for any host in the given domains" |
  | RDK-B | driver: none, refused | driver: a line in the hosts file; the dnsmasq manual calls these "individual names" | driver: none, refused |
  | FRITZ!OS | driver: none, refused | driver: the LAN host's own name | driver: none, refused |

  On the last three, `False` is what the documented form describes: one name and its address, with no wider
  match. Whether the resolver also answers names below it was not seen on a device. The driver rules have a
  documented form sent and the open question listed (P1 there, item 3); the driver lists it.

  *Documents*: RouterOS CLI reference, `/ip/dns/static`; prplOS `tr181-dns`, the host definition; the
  dnsmasq manual, `--address` and `--host-record`; OpenWrt `dnsmasq.init`.

  prplOS holds several addresses under one host entry with one switch. Switching off one of two
  addresses there needs an entry of its own for it; where the device does not take one, the driver
  refuses the value and names the other address.

  *Corpus impact*: RouterOS writes all four combinations. OpenWrt writes the exact form for `False` and
  `list address` for `True`, and reads both; today it writes the wide form for every override. An
  individual name that its hosts file or a lease answers differently still wins there. The other three
  write the default *match_subdomains* only.

### P4 — model `AcsConfig`: the two passwords as `Secret`

- **Item**: P4, model (`AcsConfig`) and the docstrings of `Tr069Client.set_acs` and `get_acs`.
- **Need**: both passwords are "``None`` on every read: no family returns a stored secret". That is not
  so: one family keeps them as plain options, and another prints them on request. `None` also has three
  meanings on a read: no password, a password the device withholds, and one the driver dropped. So a
  configuration that was read cannot be written back, and a test that points the gateway to its own ACS
  cannot restore the operator's. One driver takes `None` on a write as "leave the password", which no
  sentence allows.
- **Proposed design**: the type of the two fields becomes `Secret | None`, as other members give a secret
  (`docs/archetypes/README.md`, "Secrets"). The order of the fields does not change, and none gets a
  default.

  ```python
  from dataclasses import dataclass, field

  from testprotocols.models.networking import Secret
  from testprotocols.models.tr069 import AcsClientSwitchKind


  @dataclass(frozen=True)
  class AcsConfig:
      enabled: AcsClientSwitchKind
      url: str
      username: str | None
      password: Secret | None = field(repr=False)
      periodic_inform_enabled: bool
      periodic_inform_interval_s: int
      connection_request_username: str | None
      connection_request_password: Secret | None = field(repr=False)
  ```

  | The field holds | On a read | On a write |
  | --- | --- | --- |
  | `CLEAR` | the device returns the password | written |
  | `DEVICE_STORED` | the device returns its stored form, and has an input form for it | written; refused per value where the family has no such form |
  | `UNREADABLE` | the device holds the credential and does not return its password | `ValueError`: the caller supplies the password |
  | `None` | the device holds no password for this direction, as far as its read can show | no password for this direction, never "leave as held" |

  It follows that `set_acs(get_acs(), enabled=AcsClientSwitch.AS_HELD)` works where the device returns
  the passwords. Where it does not, the call is refused, and the message names the field and the way out:

  ```python
  from dataclasses import replace

  from testprotocols.models.networking import Secret, SecretForm
  from testprotocols.models.tr069 import AcsClientSwitch, AcsConfig
  from testprotocols.tr069_client import Tr069Client


  def restore(client: Tr069Client, found: AcsConfig, password: str) -> None:
      supplied = replace(found, password=Secret(SecretForm.CLEAR, password))
      client.set_acs(supplied, enabled=AcsClientSwitch.AS_HELD)
  ```

  *Docstring of `AcsConfig`.* The first paragraph is **replaced** (unreleased). Today:

  > *username* and *password* authenticate the CPE to the ACS, *connection_request_username*
  > and *connection_request_password* the ACS to the CPE; each is ``None`` where the ACS does
  > not authenticate that direction. The two passwords are required on a write when the ACS
  > authenticates and ``None`` on every read: no family returns a stored secret, and the
  > written value is confirmed by ``Tr069Client.is_tr069_connected`` after the next inform.
  > Both passwords are left out of ``repr``.

  It becomes:

  > *username* and *password* authenticate the CPE to the ACS, *connection_request_username* and
  > *connection_request_password* the ACS to the CPE. A user name is ``None`` where the device holds none
  > for that direction.
  >
  > Each password is a ``Secret`` in the form the device gives it, or ``None`` where the device holds
  > none. ``UNREADABLE`` means that the device holds a user name for the direction and does not return
  > the password; a mask in its place is no password. Each password is judged on its own: a device may
  > return one and not the other. Both are left out of ``repr``.
  >
  > A family that returns no password cannot show one held without a user name: there the field reads
  > ``None``, and writing that configuration back removes the password.

  *Docstring of `Tr069Client.set_acs`.* The second paragraph is **replaced** (unreleased). Today:

  > The two passwords are required on a write when the ACS authenticates and ``None`` on
  > every read; the written values are confirmed by ``is_tr069_connected`` after the next
  > inform.

  It becomes:

  > Each password is written as given: ``None`` writes that direction without a password, and never
  > means that the held one stays. ``None`` for both the user name and the password removes the
  > credential of that direction, a password the read could not show included. A user name without a
  > password, or a password without a user name, is refused per value where the read could not show it. An
  > ``UNREADABLE`` password is a ``ValueError`` naming the field: the caller supplies the password, for
  > example with ``dataclasses.replace``. So the configuration ``get_acs`` returned can be written back
  > where the device returns its passwords. Where it does not, a supplied password is sent whether or not
  > it equals the held one, and is confirmed by ``is_tr069_connected`` after the next inform.

  *Docstring of `Tr069Client.get_acs`*, **replaced** (unreleased). "Return the ACS configuration, both
  passwords ``None``." becomes:

  > Return the ACS configuration, each password in the form the device gives it (``AcsConfig``).

  *Errors*, by the driver rules (P7 there):

  | The case | The error |
  | --- | --- |
  | An `UNREADABLE` password; a `Secret` whose text does not fit its form | `ValueError`, naming the field and the way out |
  | `DEVICE_STORED` where the family has no input form; a user name and password pair whose read could not show it; a direction the family has no credential for | `NotSupportedError`, naming the value and the way out |
  | The device rejects what was sent | a rejection error, naming the step |

  *Choice of the author:* a password that is not returned beside an empty user name reads `None`. The
  device could hold a password with no user name. No reviewed page shows a use for one, and `UNREADABLE`
  there would make every unauthenticated configuration impossible to write back. The docstrings state what
  is lost.
- **Mechanism**: `extend`
  The type of two unreleased fields changes in place. `str | Secret`, as `AaaClient.add_server` takes it, is
  not needed: that `str` is kept only because it was released.
- **Placement**: promote — `testprotocols.models.tr069`, `testprotocols.tr069_client`.
- **Affected**: `Tr069Client` on the CPE gateway: all five drivers. The `GAPS.md` entry on tagged secrets
  for the CPE gateway keeps its two subjects, the Wi-Fi passphrase and `PppoeCredentials.password`.
- **Neutrality evidence**:

  | Family | `password` | `connection_request_password` |
  | --- | --- | --- |
  | OpenWrt | page: a plain option of the client's configuration: `CLEAR` | page: the same: `CLEAR` |
  | RouterOS | page: sensitive, printed in plain text with `show-sensitive`, `*****` for a user without the right: `CLEAR` after a device check | page: the same |
  | prplOS | page: "When read, this parameter returns an empty string, regardless of the actual value": `UNREADABLE` | page: the same |
  | FRITZ!OS | page: no read has an output for it: `UNREADABLE` | page: the same |
  | RDK-B | page: the source returns the value of a function whose body was not read: n.e. | page: the source returns nothing: `UNREADABLE` |

  *Documents*: the `icwmp` UCI reference; RouterOS CLI reference, `/tr069-client`, and "List of menus with
  sensitive parameters"; prplOS data model, `ManagementServer`; FRITZ!OS TR-064, ManagementServer; RDK-B
  `ccsp_management_server.c`.

  *Corpus impact*: no reviewed family has an input form for a stored password, so all five refuse
  `DEVICE_STORED`. RouterOS documents the connection-request user name and password, which its driver
  refuses today; it will write them.

### P5 — model `LanHost`: every address of a host

- **Item**: P5, model (`LanHost`).
- **Need**: `ipv4_address` holds one address. A host with two reads as a host with one, and which one
  depends on the driver: the lease, the first neighbour entry, or the device's own choice. A test that
  looks for a host by its address can miss it. `ipv6_addresses` is empty both where the host has no IPv6
  address and where the family publishes none, so a test reads "no IPv6" from a device that cannot tell.
- **Proposed design**:

  ```python
  from dataclasses import dataclass

  from testprotocols.models.cpe_gateway import HostAttachment


  @dataclass(frozen=True)
  class LanHost:
      mac: str
      ipv4_addresses: tuple[str, ...]  # empty = the gateway knows none
      ipv6_addresses: tuple[str, ...] | None  # None = the family publishes none for any host
      hostname: str | None
      attachment: HostAttachment | None
      interface: str | None
      active: bool
  ```

  *ipv4_addresses* replaces *ipv4_address*. All five families publish IPv4 addresses, so it needs no `None`.
  Both are tuples, as *ipv6_addresses* and `DnsForwarder.get_upstreams` already are. `HostBlock.schedules`
  is a set because a caller writes it, and two blocks with the same windows must compare equal. `LanHost`
  is only read.

  *Docstring of `LanHost`.* "*ipv4_address* and *hostname* are ``None`` where the host has none the gateway
  knows; *interface* is ``None`` where the family publishes no interface." is **replaced** (unreleased) by:

  > *ipv4_addresses* and *ipv6_addresses* are every address the gateway knows for the host, each once, in
  > no meaningful order: compare them as sets. An empty tuple means the gateway knows none for this
  > host. *ipv6_addresses* is ``None`` where the family publishes no IPv6 address of any host.
  > *hostname* is ``None`` where the host has none the gateway knows; *interface* is ``None`` where the
  > family publishes no interface.

  No field marks a primary address: it would be the device's choice on one family and the driver's on
  others.
- **Mechanism**: `extend`
  A second IPv4 field (rung 3) would state one address in two places. The record is unreleased and is edited
  in place.
- **Placement**: promote — `testprotocols.models.cpe_gateway`.
- **Affected**: `HostTable` on the CPE gateway: all five drivers. No `testoperations` operation reads it.
- **Neutrality evidence**:

  | Family | IPv4 | IPv6 |
  | --- | --- | --- |
  | prplOS | page: a primary `IPAddress`, and a table `IPv4Address` of all known addresses | page: a table `IPv6Address` |
  | OpenWrt | driver: the lease and the neighbour table, which can hold several | driver: the neighbour table |
  | RouterOS | driver: lease, ARP and neighbour entries, several possible | page: the IPv6 neighbour table prints the address and the MAC; the driver does not read it today |
  | RDK-B | driver: `IPAddress`; a table of all n.e. | driver: a table `IPv6Address` |
  | FRITZ!OS | page: one `NewIPAddress` per entry | page: no output for one: `None` |

  *Documents*: prplOS `tr181-hosts`, `hosts-definitions.odl`; FRITZ!OS TR-064, Hosts; RouterOS manual, BGP
  unnumbered, the output of `/ipv6/neighbor/print`.

  *Corpus impact*: prplOS, OpenWrt and RouterOS return more addresses than today. FRITZ!OS returns `None`
  for IPv6 instead of an empty tuple. No family returns `None` for want of evidence.

### P6 — model `WpsState`: a session whose method the device does not state

- **Item**: P6, model (`WpsState`; a new member of the enum `WpsMethod`).
- **Need**: the docstring says that *method* is `None` while the session is idle. Two families report a
  running or an ended session without its method, and their drivers return `None` there too. A test that
  follows the docstring takes such a session for an idle one.
- **Proposed design**:

  ```python
  from enum import StrEnum


  class WpsMethod(StrEnum):
      """The WPS method a session was opened with."""

      PUSH_BUTTON = "push_button"
      PIN = "pin"
      UNSTATED = "unstated"  # the device reports the session and not its method
  ```

  *Docstring of `WpsState`*, **replaced** (unreleased). Today:

  > A BSS's WPS session: its *session* state and the *method* it was opened with (``None``
  > while ``IDLE``).

  It becomes:

  > A BSS's WPS session: its *session* state and the *method* it was opened with. *method* is ``None``
  > exactly while *session* is ``IDLE``, and ``WpsMethod.UNSTATED`` where the device reports a session
  > and not the method it was opened with, or where *session* is ``UNKNOWN`` and no method is stated.

  No member takes a `WpsMethod`: `trigger_wps_pbc` and `trigger_wps_pin` are separate. So no caller can ask
  for `UNSTATED`.
- **Mechanism**: `extend`
  The enum and the record are unreleased and are edited in place.
- **Placement**: promote — `testprotocols.models.wifi`.
- **Affected**: `WifiOnboarding.get_wps_state` on the CPE gateway: three drivers return `UNSTATED` where
  they
  return `None` today.
- **Neutrality evidence**:

  | Family | What it says of the method | Returned |
  | --- | --- | --- |
  | prplOS | page: `PairingInProgress`, "Indicates whether WPS pairing is busy", and no method | `UNSTATED` while active |
  | OpenWrt | driver: the push-button state names the method; the last result of an ended session does not | `UNSTATED` for an ended session |
  | FRITZ!OS | driver: a status word that is not recognised gives no method | `UNSTATED` beside `WpsSessionState.UNKNOWN` |
  | RDK-B | page: only a push-button switch; the session is read from it | `PUSH_BUTTON` |
  | RouterOS | driver: no session state; the read is refused whole | — |

  *Documents*: prplOS `pwhm`, `wld_accesspoint.odl`; RDK-B `TR181-WiFi-USGv2.XML`.

## Out of scope

- **The PPPoE password** (`PppoeCredentials.password`) belongs to the proposal on the WAN mode.
- **The Wi-Fi passphrase** as a tagged secret. `GAPS.md` records it.
- **A state per window of a host block.** See open point 2.
- **The credentials, access rights and topics of a USP controller**, and the connection state of the agent
  (`GAPS.md` records the latter).
- **DNS entries that match by a pattern or answer with another record type.**
- **The Wi-Fi records.** See open point 6.

## Release and migration

- **All in 0.14.0**, already a MINOR release.
- **No deprecation, and nothing changes for users of 0.13.0.** None of the six records, and none of the
  members named here, is in that release.

*For users of the unreleased `main`:*

- `HostBlock(mac, schedule)` becomes `HostBlock(mac, frozenset({schedule}))`; `HostBlock(mac, None)`
  becomes `HostBlock(mac)`.
- `get_controller()` becomes `list_controllers()`. `set_controller` no longer removes other controllers:
  call `remove_controller` for each.
- `password="x"` in `AcsConfig` becomes `password=Secret(SecretForm.CLEAR, "x")`. A test that asserts `None`
  on a read asserts the form instead.
- `host.ipv4_address == a` becomes `a in host.ipv4_addresses`. `host.ipv6_addresses` can be `None`.
- `WpsState.method` reads `WpsMethod.UNSTATED` where a session has no stated method.
- `DnsHostOverride(name, address)` asks for *name* alone. A caller who relied on names below it states
  `match_subdomains=True`.

*For driver authors*, the changelog entries of the new records and members state the shapes above. The work:

- `HostFilter`: join the entries of a host, report the times in the one form, and remove every entry.
- `UspAgent`: implement `remove_controller` and `list_controllers`; stop deleting other controllers, and
  stop choosing a setting the record has no field for.
- `DnsForwarder`: fill both fields on a read; refuse per value what the family cannot hold.
- `Tr069Client`: tag both passwords; refuse `UNREADABLE`; stop taking `None` as "leave as held".
- `HostTable`: return every address; return `None` for IPv6 where the family publishes none.
- `WifiOnboarding`: return `UNSTATED` for a session whose method the device does not state.

*Reference drivers.* All five implement P1 and P3 to P6, and the three of the `usp` tier P2, before the
`feat:` PR merges, and each call is acknowledged as `docs/archetypes/README.md`, "The reference corpus",
requires. Where a device check below is open, the driver does what its last column says.

## Decisions reopened

All are in `docs/architecture/cpe-gateway-protocol-design.md`, which gets a dated note.

| Decision | Where recorded | Item | Why it is replaced |
| --- | --- | --- | --- |
| A host block has one schedule | "Host filtering"; manifest M11 | P1 | Every family can hold several windows for one host, and one such host fails the whole list |
| The agent has one controller, with a write and no removal | "Remote management"; manifest M35 | P2 | One family documents a table. The single read hid entries and the write deleted them |
| A host override is a name and an address | the `DnsForwarder` decision; manifest M7 | P3 | Two families document each of the two settings |
| The ACS passwords are `None` on every read, because "no column returns a stored secret" | "Remote management"; manifest M22 | P4 | One family's own page shows them as plain options, another prints them on request |
| `WpsMethod` has two values, and `WpsState.method` is `None` while idle | the `WifiOnboarding` decision; manifest M24 | P6 | Two families report a session without its method |
| A host has one IPv4 address | the `HostTable` decision; manifest M10 | P5 | One family documents a table of them; two more join several sources |

## Reviewer questions

0. **Neutrality.** Product names appear only in Neutrality evidence. No address is used.
1. **Recorded decisions.** See "Decisions reopened".
2. **Vendor neutrality.** Every table lists all reviewed families that implement the capability. What is not
   established is marked.
3. **Placement ladder.** Rung 3 for P3; rung 5 for the others. No new capability.
4. **Correct home.** `testprotocols`: the values are part of records that capabilities take and return.
5. **Overlap with capability protocols.** None. `firewall` keeps refusing the removal of a rule that is a
   host block.
6. **Overlap with operations.** No operation reads these records.
7. **One consumer, and why now.** Maintainer-originated. The neutrality evidence substitutes for a second
   consumer. The records are unreleased, so the change costs no deprecation now.
8. **Every write verifiable.** Each write has its paired read. An ACS password the device does not return is
   confirmed by `is_tr069_connected`, as today. Failure outcomes are stated.
9. **Precise types.** A set of records for windows without an order; `Secret` for a secret; tuples of
   addresses, one meaning per element; an enum value for a method the device does not state.
10. **Proportionality.** Three new fields, changed types or names on four, one read replaced, one member
    and one enum value added. No runtime code in `testprotocols`.
11. **Method grain.** Each write concerns one object. No write prepares ground for another.
12. **Unambiguous members.** `None` has one meaning in *ipv6_addresses* and in `WpsState.method`. In
    `AcsConfig` it means that no password is held; the one case a family cannot see is stated. The keys
    are the MAC, the endpoint identifier, and the name with the address.

## Open points for the maintainer

Accepted as recommended by the maintainer on 2026-12-25.

1. **A host whose entries are partly switched off** (P1). *Recommendation*: two records in the list, a raise
   in the keyed read, and `unblock_host` as the way out.
2. **A window with its own switch, held off inside an entry** (P1). One family documents it. The read
   raises,
   as the README's "Own state" asks. *Recommendation*: accept the raise. A later defaulted field
   `WeeklySchedule.enabled` only adds.
3. **A new USP controller has no access rights** on the one family that has them (P2), because that is the
   device's own default and the record has no field for them. A test that needs a right cannot grant it
   through the contract. *Recommendation*: accept this for 0.14.0. A field needs a second family or a
   decision of its own.
4. **A switch shared by two addresses of one DNS name** (P3), on one family. *Recommendation*: a separate
   entry for the address, and a refusal where the device does not take one.
5. **Two entries of one MAC in a host table** (P5): one family can hold an old entry beside a present one.
   *Recommendation*: one `LanHost` per MAC with the addresses of both, *active* where either is, and the
   name of the active entry. Confirm the case on a device first; until then the driver stays as it is.
6. **`WifiStation` and `WifiBssConfig` report invented values**: `associated_since`, the counters and
   `tx_retries` on the first; `dtim_period`, `mfp` and `captive_portal` on the second. Drivers fill in a
   zero, a default or the time of the read where the device gives none. This is a proposal of its own,
   `wifi-not-reported` (PR #138), and nothing here depends on it. The two meanings of `None` in
   `max_clients` and `vlan_id` wait until after 0.14.0: separating them needs a new form, not a wider
   type.

## Device checks

| Check | Item | Until then |
| --- | --- | --- |
| How the family with one field per week day prints and takes several ranges in one field | P1 | several ranges on one day are refused per value; on a read they raise |
| Whether the agent holds several controllers, on the two families configured through a reset file | P2 | another *endpoint_id* is refused while one is held; the read reports every instance the agent prints |
| Whether the agent starts with no controller, on the same two | P2 | the removal is sent and marked in the driver as not verified |
| Whether two controllers can have one endpoint identifier, on the family with a table | P2 | both are reported, and a change is refused |
| That an override answers the exact name only, on the three families with no wider form | P3 | the documented form is sent and reads `match_subdomains=False`; the driver lists the question |
| Whether two host entries can have one name, on the family with several addresses per entry | P3 | switching off one of two addresses is refused per value |
| Whether the interface the driver uses returns the two passwords, on the family that prints them on request | P4 | a masked or missing password beside a user name reads `UNREADABLE` |
| What a read of the ACS password returns, on the family where it is n.e. | P4 | text reads `CLEAR`; an empty answer beside a user name reads `UNREADABLE` |
| Whether the host table holds every IPv4 address, on the family where that is n.e. | P5 | the one address is reported |
| Whether one MAC can have two entries in the host table, on the family of open point 5 | P5 | see open point 5 |

## Round 2 — response to conditions

| Condition | Resolution | Where |
| --- | --- | --- |
| C1 (P1) | One commit where the family has one. Elsewhere the driver's `lossy:` line states the window and which way it falls. | P1, item 5; Neutrality evidence |
| C2 (P2) | A new controller takes the device's default; without a documented one the add is refused, naming the setting. No field is added. The family that takes access rights documents a default for each: none granted. | P2, item 4 and the docstring of `set_controller`; open point 3 |
| C3 (P2) | Not applied as a refusal; its alternative is taken. The accepted driver rules decide it (`docs/proposals/2026-12-24-driver-rules.md`, P2): "The removal takes the object whole, settings no read reports included. It is refused only where the family cannot remove the object, or where the result would not read back." Its P1, item 3 adds: "That loss is stated by the member and is no ground to refuse." The member now states it. | P2, item 5 and the docstring of `remove_controller` |
| C4 (P3) | Both members carry the failure paragraph. | P3 |
| C5 (P4) | "There is no credential" is gone. Both docstrings state what such a family cannot show and what writing the read back removes. | P4 |
| C6 (P6) | `WpsMethod.UNSTATED` is added, and `None` is left for no session. No member takes a `WpsMethod`. | P6 |
| C7 (P1–P5) | Stated, with the acknowledgement rule, and for P6 too, since it now changes drivers. | Release and migration, *Reference drivers* |

| Note | Resolution | Where |
| --- | --- | --- |
| N1 | One paragraph says why the forms differ. | P5 |
| N2 | The IPv6 neighbour table of that family is documented with address and MAC, so its driver reads it, and the check is dropped. For *match_subdomains*, `False` is what the documented form describes; the text says what was not seen on a device. | P5 and P3, Neutrality evidence; Device checks |
| N3 | The clause is added. | P3, docstring of `DnsHostOverride` |
| N4 | The sentence is added. | P1, docstring of `list_host_blocks` |
| N5 | The sentence says that the driver raises it. | P1, docstring of `WeeklySchedule` |
| N6 | The sentence is added. | P2, docstring of `list_controllers` |
| N7 | RDK-B is added, and RouterOS, which refuses the read. | P6, Neutrality evidence |
| N8 | Declined: a standard model does not show that these two agents hold several controllers. The device check does. | Device checks |

## Outcome

Decided by the maintainer on 2026-12-25, after the refresh review of round 2, which accepted every item
with no condition. Every item is accepted; each row names what binds the `feat:` PR.

| Item | Decision | Date | Binds the `feat:` PR |
| --- | --- | --- | --- |
| P1 | accepted | 2026-12-25 | every reference driver it reaches implemented before merge (Release and migration, *Reference drivers*), an open device check as the last column of "Device checks" says; the refresh review's note N1, folded in this revision |
| P2 | accepted | 2026-12-25 | every reference driver it reaches implemented before merge (Release and migration, *Reference drivers*), an open device check as the last column of "Device checks" says; the refresh review's note N3: the driver's docstring cites the version of the page it relies on for the defaults of a new controller |
| P3 | accepted | 2026-12-25 | every reference driver it reaches implemented before merge (Release and migration, *Reference drivers*), an open device check as the last column of "Device checks" says |
| P4 | accepted | 2026-12-25 | every reference driver it reaches implemented before merge (Release and migration, *Reference drivers*), an open device check as the last column of "Device checks" says |
| P5 | accepted | 2026-12-25 | every reference driver it reaches implemented before merge (Release and migration, *Reference drivers*), an open device check as the last column of "Device checks" says |
| P6 | accepted | 2026-12-25 | every reference driver it reaches implemented before merge (Release and migration, *Reference drivers*); the refresh review's note N2, folded in this revision |

The open points for the maintainer are accepted as recommended.

## Design delta (2026-12-26)

- P1, a host whose entries are partly switched off: the item stands, and `docs/archetypes/README.md`, which said otherwise, now excepts it in two places. "Own state" (while the switches of several items differ, the read raises and a write of the state sets every one) excepts a function whose docstring reports each state in a record of its own, in its list read and in its write. "Which error" (a write over an object its read raises over raises the no-acknowledgement error) names `HostFilter.block_host` as an exception: it is refused per value.

<!-- reviewer: reviewing-change-proposals sha: 477f322dcf4edb9fe87a8baace542b0822fab071 kind: proposal -->
## Review response (testprotocols review team, 2026-12-25)

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept with conditions | yes | Sound set-of-windows design with one normal form; replacing a host's several entries leaves an unblocked window that one family's commit avoids (C1); reference drivers (C7) |
| P2 | accept with conditions | yes | A list keyed by `endpoint_id` is right; the add must not let the driver choose settings the record lacks (C2), and the removal must not lose a credential that the change already refuses to lose (C3); reference drivers (C7) |
| P3 | accept with conditions | yes | Two defaulted fields with two documenting families each; the multi-step change and removal have no failure outcome (C4); reference drivers (C7) |
| P4 | accept with conditions | yes | `Secret | None` follows "Secrets"; the docstring says "no credential" where a family that hides every password cannot tell (C5); reference drivers (C7) |
| P5 | accept with conditions | yes | Every address, and `None` for a family that publishes no IPv6; only notes on the design itself; reference drivers (C7) |
| P6 | accept with conditions | yes | `None` keeps two meanings, and the reason given against a cannot-tell member does not hold (C6) |

### 0. Neutrality

Met. Every vendor, product and data-model name (prplOS, OpenWrt, RDK-B, FRITZ!OS, RouterOS, dnsmasq, icwmp, the `X_CISCO_COM_…` and `X_AVM-DE_…` paths) appears inside a Neutrality evidence block, its *Documents* line or its *Corpus impact* line. Device checks and open points refer to "the family with a table" and similar. `example.com` is a reserved name. There are no organisation, site, address, person or ticket identifiers. The use-case id is maintainer-originated. The PR adds one file under `docs/proposals/`, which matches `KIND=proposal`.

### 1. Recorded decisions

All five reopenings are explicit and argued, with new evidence ("Decisions reopened"): host filtering / M11 (P1), remote management / M35 (P2), the `DnsForwarder` decision / M7 (P3), remote management / M22 (P4) and the host-table decision / M10 (P5). I checked each against `docs/architecture/cpe-gateway-protocol-design.md` §6 and §12, and the quoted decisions match the record. The "not in 0.13.0" claim holds: every record and member named is under `[Unreleased]` in `CHANGELOG.md`, and the changelog already says `AcsConfig` "was never released". P6 changes a docstring and reopens nothing. The `GAPS.md` CPE-gateway pass entry keeps its two secret subjects, as the proposal says.

### 2. Vendor and tool neutrality

The domain's list is recorded and ratified: five families (§1, "Reviewed-family list"; §2 calls them "the five ratified families"). P1, P3, P4 and P5 cover all five, each marked page, driver or n.e. P2 covers the three families that implement the `usp` tier. OpenWrt and RouterOS have no agent, by design §6. P6 names three families, while the reference corpus shows four of the five reaching `WifiOnboarding.get_wps_state` (N7). The design holds against the list. FRITZ!OS's narrow write side is handled by per-value refusals in P1, P2 and P3.

### 3. Placement ladder walked

Met for every item. Rung 1 fails each time for a stated reason: no existing field can carry several windows, a controller list, an override's state or reach, a tagged secret, or several addresses. A driver-only fix would leave the read false or raising. P1 and P5 rightly reject a rung-3 twin field, because one value would live in two places. P3 is rung 3 (`defaulted field`). P1, P2, P4, P5 and P6 edit unreleased records and members in place and name `extend`. That matches the precedent of `docs/proposals/2026-12-18-own-state-per-object.md` (P9, "extend (unreleased protocols, edited in place)"). No deprecation is needed, because nothing is released. No item proposes a new capability.

### 4. Correct home

`testprotocols` for all six. These are records and members that capabilities take and return. No logic moves into the contract: P1's normal form and P4's tagging are driver work, stated in docstrings.

### 5. Overlap with capability protocols

No unseen overlap. P1 keeps the recorded single owner of the block against `firewall`. P3's FRITZ!OS form (an override as a LAN host's name) is the existing shape and is not changed here. P2 stays apart from `Tr069Client`.

### 6. Overlap with operations

None. No `testoperations` module reads `HostBlock`, `UspController`, `DnsHostOverride`, `AcsConfig`, `LanHost` or `WpsState`, or calls `get_controller`, `get_acs`, `list_hosts` or the host-filter members (searched `packages/testoperations`).

### 7. One consumer, and why now

Substitute accepted: neutrality evidence across the ratified list, for capability-protocol records. The timing argument is concrete: the records are unreleased, so the change costs no period before 0.14.0. P2's list form rests on one page. It is accepted because a list states one controller or none truthfully, so no family is worse off.

**Corpus impact** (reference corpus, commit 82152e3; CPE gateway archetype). `HostFilter`, `DnsForwarder`, `HostTable` and `Tr069Client.set_acs`/`get_acs` are each reached by all 5 reference families, and `UspAgent` by the 3 `usp`-tier families.
- P1: 4 of 5 can write several windows. The fifth refuses times its existing profiles do not hold, per value. That is above the core threshold (both trigger families and a majority).
- P3: `enabled=False` on 2 of 5 and `match_subdomains=True` on 2 of 5, each by page, the rest refusing per value. These are fields of a core member's record with fixed values elsewhere, so this is not a new concern.
- P4 and P5: all 5.
- P2: `list_controllers` on 3 of 3. `remove_controller` on 1 of 3 by page, and on the 2 file-configured agents pending the stated device check.

The proposal commits every reference driver to the items before the `feat:` PR merges. C7 adds the acknowledgement rule.

### 8. Every write verifiable

- `HostFilter.block_host` → `get_host_block` / `list_host_blocks`. The normalisation (one form of the times) is stated in the docstring. The multi-entry failure outcome is the existing paragraph. Met, with the window question under Q11.
- `HostFilter.unblock_host` → `list_host_blocks`. Met.
- `UspAgent.set_controller` and `remove_controller` → `list_controllers`, which returns `enabled`. Failure outcomes are stated. Met.
- `DnsForwarder.add_host_override` → `list_host_overrides`, which returns both new fields. The item now makes it a change as well as an add. On the family whose host entry holds several addresses under one switch, switching off one address is several steps (a new entry, then the address taken from the old one). `remove_host_override` now takes every held entry of the key. Neither docstring states a failure outcome: **met with conditions** (C4).
- `Tr069Client.set_acs` → `get_acs`. A password the device does not return is confirmed indirectly by `is_tr069_connected` after the next inform, and the docstring says so. Met.

No member promises the resulting state or asks the driver to read back.

### 9. Precise types

Met. `frozenset[WeeklySchedule]`, `Secret | None`, `tuple[str, ...]` and `tuple[str, ...] | None`, and `bool` switches. Every `None` has its meaning stated (P6 aside: Q12). There is no `Any`, `object`, `dict` or bare tuple record, and no empty-string sentinel. `endpoint_id` and the address texts are open values, so `str` is right.

### 10. Proportionality

`yes` for every item. What a type checker now catches:
- P1: a driver returning one optional window where the record holds a set.
- P2: a caller still calling `get_controller`, and a driver without `remove_controller`/`list_controllers`.
- P4: a driver returning a bare string password, or a test writing one, where a tagged `Secret` is needed.
- P5: a caller comparing `ipv4_address` to one address.

The cost is three new fields, three changed ones, one read replaced and one member added, all unreleased: no period and no transition code. P1's "Empty *days* are a ``ValueError``" is a docstring constraint, not a `__post_init__` (C5, C1; N5). No enum enumerates an open vocabulary.

### 11. Method grain

- `block_host` — **Atomic: finding.** Where a family holds a host's block in several entries (one rule or policy per window), the write replaces or consolidates those entries. Removing them before adding the new ones leaves a window in which the host's traffic passes, a state the paired read never shows. Adding first leaves a window of extra blocking. One family's documented mechanism avoids the window: one staged write and one commit, as the design records for that family's other list writes. The item states no order and no commit (C1). Orthogonal: no other member writes a host block, and the `firewall` single-owner rule stands. Covered: P1 counts 4 of 5.
- `set_controller` / `remove_controller` — no other member writes a controller. The restart of a file-configured agent is the existing documented step, not a window the paired read hides. No finding.
- `add_host_override` / `remove_host_override` — orthogonal. The shared switch on one family is refused rather than disturbed, which is right. No finding.
- `set_acs` — no change of grain.

### 12. Unambiguous members

Method, per item:
- **P1.**
  - (a) The empty set means "at all times", one meaning, and a whole-week cover reads the same. `enabled=False` has one meaning.
  - (d) Two records of one `mac` in the list read follow driver-rules P3 ("the read reports both"). The keyed read raises, and `block_host` over them is refused per value: no picking. `unblock_host` removes every entry under the key, which "Nothing picked" allows for a removal by key.
  - (g) A held entry whose times cannot be stated raises the no-acknowledgement error ("Ambiguous object"; N4).
  - No finding.
- **P2.**
  - (d) `endpoint_id` is the key. Two held entries of one key are both reported, and a write over them is refused, so there is no picking. The controller kept outside the family's table is an entry left out by design, as driver-rules P3 allows (N6).
  - (c), against "Read and write reach" and "Nothing picked": open point 3 says one family requires access rights when a controller is added, and recommends that its driver grant all of them. The same family's add needs a credential the record has no field for. The contract leaves nothing to pick, so a driver choosing these values is a finding (C2).
  - "Undo": `set_controller` rightly refuses a change that would lose a credential no read returns. `remove_controller`, however, "takes the controller whole, settings no read reports included". A test can then remove the operator's controller, and no member can put it back. That is the loss the item itself names as its need (C3).
- **P3.**
  - (a) `enabled` and `match_subdomains` each have one stated meaning. A family without a form refuses per value. (d) The key stays name and address.
  - The one-switch-per-entry case is refused rather than changing the other address's read ("One device list").
  - No finding beyond N3.
- **P4.**
  - (a) `None` is "the device holds no password for this direction", and `UNREADABLE` is "a user name held, password withheld".
  - On a family that returns an empty password whatever it holds, a password held beside an empty user name also reads `None`. The proposal records this as the author's choice, with a sound reason. But the new `AcsConfig` docstring asserts "there is no credential". `set_acs(get_acs())` then writes "no password" and removes the hidden one. "Undo" lets a loss the device imposes stand only when the member states it (C5).
  - (c) `set_acs`'s `None` is never "leave as held". No finding there.
- **P5.**
  - (a) An empty tuple means "the gateway knows none for this host". `None` on `ipv6_addresses` means "the family publishes none for any host". No primary-address field, rightly.
  - No finding. N1 and N2 are notes.
- **P6.**
  - (a) `None` on `WpsState.method` stands for "no session" and for "a session the device reports without its method". The proposal admits as much in its reviewer question 12. Two of its own evidence families produce the second case.
  - It gives two reasons against a cannot-tell member: *session* separates the cases, and "`WpsMethod` is also what a caller would choose from". The second does not hold: no member takes a `WpsMethod`. `trigger_wps_pbc` and `trigger_wps_pin` are separate members, and the enum appears only on `WpsState.method`. "Values carry their meaning" asks for a member of its own for the second situation (C6).

### Conditions
- C1 (P1): `HostFilter.block_host`, where it replaces or consolidates several entries of one host, states how the window is avoided. The new entries and the removal of the old ones go in one commit where the family has one (one staged write and one commit, as the design records for that family's other list writes). On a family that cannot avoid it, a `lossy:` line with its source states the window and which way it falls (unblocked, or extra blocking).
- C2 (P2): `UspAgent.set_controller` never chooses a setting the record has no field for. Where a family's add action requires one (the access rights of open point 3, a credential), the new controller takes the device's own default where there is one. Otherwise the add is refused per value, naming the setting ("Read and write reach", "Nothing picked"). Alternatively, the item adds the field. Resolve open point 3 accordingly: "the driver grants all of them" is not admissible as written.
- C3 (P2): `UspAgent.remove_controller` over a controller that holds settings no read returns (a credential, access rights) is refused per value, naming them, before anything is sent. This follows the order of "Undo" and matches `set_controller`'s refusal of a change that would lose a credential. A controller created through the contract holds no such settings and is removed as proposed. If the item keeps the removal whole instead, it must show that the loss is one the device imposes, and state it on the member.
- C4 (P3): `DnsForwarder.add_host_override` (now an add or a change) and `remove_host_override` (now every held entry of the key) each carry the failure paragraph that `HostFilter` and `set_upstreams` carry. A write rejected at any step raises naming the step, and the driver puts nothing back. The state is then the as-found override list where the family commits atomically, otherwise the steps applied before the rejection.
- C5 (P4): The `AcsConfig` and `Tr069Client.set_acs` docstrings say what a family that returns no password cannot see. A password held beside an empty user name reads `None`, and writing that read back removes it. The sentence "there is no credential" goes, or is limited to families whose read shows the password. The author's choice of `None` over `UNREADABLE` there can stand.
- C6 (P6): Give the second situation a value of its own: `WpsMethod.UNSTATED` for a session the device reports without its method, with `None` only where there is no session. `UNSTATED` is safe while no member takes a `WpsMethod`. Alternatively, replace the caller-choice argument with a reason that holds.
- C7 (P1–P5): Every reference driver implements the item before the `feat:` PR merges (the 5 CPE gateway families for P1 and P3–P5, the 3 `usp`-tier families for P2), with the plugin driver shape. Each acknowledges every call as `docs/archetypes/README.md`, "The reference corpus", requires: it checks the device's immediate response, raises on a rejection, requires a published positive acknowledgement, and reads no state back after a write. An open device check leaves the driver doing what the "Device checks" table's last column says.

### Notes
- N1 (P5): `ipv4_addresses` and `ipv6_addresses` are tuples "in no meaningful order: compare them as sets", while P1 uses a `frozenset` for the same reason. Either form is defensible (`DnsForwarder.get_upstreams` keeps a tuple), but one sentence on why the forms differ would help.
- N2 (P5): Until its device check, RouterOS reads `ipv6_addresses=None`, which the docstring defines as "the family publishes none". That is a value chosen for want of evidence, not a fact about the family ("Nothing derived"). I could not fetch the RouterOS neighbour page to settle it. Resolving the check before the `feat:` PR would avoid a false `None`. The same applies to P3's interim `match_subdomains=False` on the three driver-cited families.
- N3 (P3): `match_subdomains=True` "answers every name below *name*, at any depth". On OpenWrt, a lease or hosts entry for a name below still wins, per the item's own corpus-impact line. A clause such as "unless another entry the device holds answers that name" would keep a test from over-asserting.
- N4 (P1): The `list_host_blocks` docstring could say that a held entry whose times cannot be stated makes the list read raise ("Ambiguous object"), since the author's-choice paragraph reads as though one host never fails the list.
- N5 (P1): In the `WeeklySchedule` docstring, "Empty *days* are a ``ValueError``" could say that the driver raises it, since the record holds no check (precise-types C5).
- N6 (P2): `list_controllers` says "every controller the agent holds", while the family's controller kept outside its table is left out. A clause pointing to the driver's docstring for such controllers (driver-rules P3, the third case) would keep the read honest.
- N7 (P6): Four of the five families reach `WifiOnboarding.get_wps_state`, and the evidence names three. Adding RDK-B's form would complete it. It cannot change this docstring-only decision.
- N8 (P2): The prplOS and RDK-B cells could cite the standard data model's `LocalAgent.Controller.{i}` table, which is multi-instance with an `Enable`. I could not fetch the definition to confirm its unique key, nor the FRITZ!OS USP controller document (404 at its expected address). C2 rests on the proposal's own open point 3.

## Review response (testprotocols review team, 2026-12-25)

Status refresh after the approve-with-conditions review on 477f322; not a round.

| Item | Decision | Proportionate (Q10) | Reason |
| --- | --- | --- | --- |
| P1 | accept | yes | C1 met: one commit where the family has one, a `lossy:` line with its direction elsewhere; C7 met |
| P2 | accept | yes | C2 met: device default, or a refusal naming the setting; C3 met through its alternative, which the accepted driver rules decide; C7 met |
| P3 | accept | yes | C4 met: both members carry the failure paragraph; C7 met |
| P4 | accept | yes | C5 met: "there is no credential" is gone, and both docstrings state the loss; C7 met |
| P5 | accept | yes | No condition of its own; C7 met; carried from 477f322 otherwise |
| P6 | accept | yes | C6 met: `WpsMethod.UNSTATED` on a result-only enum, `None` only while `IDLE`; M24 reopened explicitly |

### 0. Neutrality

Met. The new vendor names are all inside Neutrality evidence blocks: P1's "A change in several entries" paragraph, P2's FRITZ!OS paragraph, P5's RouterOS row and *Documents* line, and P6's table. The new prose elsewhere (P1 item 5, P2 items 4–5, P3's "On the last three", open point 3, the Round 2 response) names no family. Open point 6 cites PR #138 of this repository, which is tracked evidence, not a ticket identifier.

### 1. Recorded decisions

The delta adds one reopening, and it is explicit: `WpsMethod` with two values, the `WifiOnboarding` decision, manifest M24 (`pr-head/docs/proposals/2026-12-25-home-gateway-records.md:750`). This matches `docs/architecture/cpe-gateway-protocol-design.md`, which records "`WpsMethod` (`PUSH_BUTTON`, `PIN`)" and M24. The enum is still unreleased: it appears under `[Unreleased]` in `CHANGELOG.md` and nowhere under 0.13.0. The other reopenings are carried from 477f322.

### 2. Vendor and tool neutrality

P6 now covers all five ratified families. RouterOS refuses the read whole, and RDK-B reports `PUSH_BUTTON`. The other items are carried from 477f322.

### 3. Placement ladder walked

P6 moves from a docstring change to an added member of an unreleased result enum, edited in place under `extend`. This is the rung the prior C6 asked for, and `precise-types-design.md` ("The cannot-tell member", last paragraph) says a cannot-tell member is added as an enum member. The other items are carried from 477f322.

### 4.–6. Home and overlap

Carried from 477f322. No `testoperations` module uses `WpsMethod`.

### 7. One consumer, and why now

Carried from 477f322. *Reference drivers* now names P1 and P3–P6 for all five families and P2 for the three `usp`-tier families. It also states the acknowledgement rule of `docs/archetypes/README.md`, "The reference corpus" (`:736`). P6 has a corpus impact of 4 of 5 families reaching `WifiOnboarding.get_wps_state`, 3 of which change their return value, and RouterOS refuses the read.

### 8. Every write verifiable

- `DnsForwarder.add_host_override` and `remove_host_override`: each now states its failure outcome (`:392-405`). Met.
- `UspAgent.set_controller` and `remove_controller`: the new refusal of an add that needs a setting with no field and no documented default is in the docstring and in the errors table (`:277-279`, `:313`). Met.
- `HostFilter.block_host`: the multi-entry order is stated (`:81-85`). Met.

The other writes are carried from 477f322.

### 9. Precise types

`WpsMethod.UNSTATED` is a closed result-enum member. `None` on `WpsState.method` now has one meaning. Met.

### 10. Proportionality

`yes`. With P6, a type checker now sees a separate value for a session with no stated method. Before, that case shared the idle value. The change costs one enum member and no period. It follows the three rules for a cannot-tell member: it names no state the device reports, only results use it (no member takes a `WpsMethod`, `:677-678`), and it has no companion word field. Rule C5 of precise-types still holds for `WeeklySchedule`, whose docstring now says the driver raises the error (`:94-96`).

### 11. Method grain

`block_host`: the Atomic finding of 477f322 is answered. Where the family commits as one, the new entries and the removal of the old ones go in one commit. Elsewhere, a `lossy:` line states the window with its source and its direction, and the driver takes the order that blocks too much where the family allows a choice (`:81-85`, `:187-190`). No new finding beyond N1.

### 12. Unambiguous members

- **P2.** (c) A new controller takes the device's own default for every setting without a field. Where no default is documented, the add is refused, naming the setting (`:239-241`, `:277-279`). The driver no longer chooses a setting. "Undo" for `remove_controller` is now decided by the accepted driver rules (below, C3). No finding.
- **P3.** `match_subdomains=True` now gives way to another entry that answers the name (`:379-381`). No finding.
- **P4.** `None` is "no password held, as far as the read can show" (`:484`). The one case a family cannot see is stated on `AcsConfig` (`:522-523`), and `set_acs` says the write removes it (`:534-535`). Both docstrings now state the same meaning, so this is no finding.
- **P6.** (a) `None` means only "no session" (`IDLE`). `UNSTATED` is the second situation, on a result-only enum. No finding beyond N2.

### Prior conditions
| Condition | Outcome | Evidence |
| --- | --- | --- |
| C1 | met | `pr-head/docs/proposals/2026-12-25-home-gateway-records.md:81-85` (one commit where the family has one; elsewhere a `lossy:` line with source and direction), `:187-190` (per-family mechanism) |
| C2 | met | `:239-241`, `:277-279` (device default, else refused per value naming the setting), `:313` (errors table), `:333-338` (the family's add with no rights granted), `:785` (open point 3 resolved) |
| C3 | met | `:242-245`, `:292-294`. The item takes the alternative and states the loss on the member. It need not show that the device imposes the loss: the accepted `docs/proposals/2026-12-24-driver-rules.md` (Status `accepted`, P1 item 3 and P2) says a removal "takes the object whole, settings no read reports included". It also says "That loss is stated by the member and is no ground to refuse", and that rule now governs |
| C4 | met | `:392-405` |
| C5 | met | `:484`, `:517-523` ("there is no credential" removed; the loss stated), `:533-536` |
| C6 | met | `:658-664`, `:673-678`, `:750` (reopening of M24) |
| C7 | met | `:736-738`: P1–P6 named, with the acknowledgement rule; open device checks follow the table's last column. The `feat:` PR discharges it |

### Conditions
None.

### Notes
- N1 (P1): Item 5 is headed "Several entries, one change". The neutrality evidence, however, says prplOS "changes one entry in several steps" (`:189`). Item 5's "Elsewhere the change is several steps" already reads as covering this. Naming it there would make clear that the prplOS driver also needs either its commit or a `lossy:` line.
- N2 (P6): FRITZ!OS returns `UNSTATED` beside `WpsSessionState.UNKNOWN` (`:691`). The `WpsState` docstring, however, gives `UNSTATED` only "where the device reports a session". An unrecognised word might stand for idle. Adding "or where *session* is `UNKNOWN`" would make that pairing part of the docstring.
- N3 (P2): The FRITZ!OS claim that every access right defaults to 0 and that the user name and password may be empty (`:335-338`) could not be checked: the published TR-064 USP controller document returns 404 at its current address. The contract is right whichever way the page reads, because without a documented default the add is refused. The driver's docstring should cite the page version it relies on.
