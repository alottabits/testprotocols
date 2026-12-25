# Proposal: home-gateway records

| Field | Value |
| --- | --- |
| Date | 2026-12-25 |
| Use case | `home-gateway-records` — maintainer-originated: a test reads, changes and restores a home gateway's host blocks, USP controllers, DNS host overrides and ACS configuration, and reads its hosts, without losing what the device holds, before 0.14.0 |
| Round | 1 |
| Status | `under review` |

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
| P6 | model `WpsState`: what a method of `None` means | no | extend |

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

  *Docstring of `WeeklySchedule`*, **replaced** (unreleased). Today:

  > The days and the daily window a block applies on; an *end* before *start* runs past
  > midnight.

  It becomes:

  > The days and the daily window a block applies on. *days* are the days the window starts on. An
  > *end* before *start* runs past midnight, and an *end* equal to *start* is 24 hours. Empty *days*
  > are a ``ValueError``.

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
  > one, ``enabled=False``, with the times of those switched off.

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
  every other host fail.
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
  4. **An agent that holds one controller only.** Another *endpoint_id* is refused while one is held. The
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
  > A change keeps the settings the record has no field for. Where the family can make the change only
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
  > read reports included, and every held entry with that ``endpoint_id``. The last controller is removed
  > like any other: the list is then empty.
  >
  > A write rejected at any step raises naming the step; the driver puts nothing back. The state is then
  > the as-found controller list where the family commits atomically, otherwise the steps applied before
  > the rejection.

  `UspAgent.list_controllers`, new docstring:

  > Return every controller the agent holds, one switched off with ``enabled=False``; the empty list
  > where it holds none. Two held entries with one ``endpoint_id`` are both reported.

  *Errors*, by the driver rules (P7 there):

  | The case | The error |
  | --- | --- |
  | A *path* on a transport other than WebSocket; an empty *endpoint_id* | `ValueError` |
  | A transport, or `enabled=False`, the family has no form for; a second controller where the family holds one; a change that would lose a credential; two held entries of the key | `NotSupportedError`, naming the value and the way out |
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
  identifier is unique in the table is not stated.

  *Document*: FRITZ!OS TR-064, X_AVM-DE_USPController, version 6. Its MyFRITZ controller has a switch
  of its own and is not in the table; it stays out of the list, and the driver's docstring says so.

  *Corpus impact*: FRITZ!OS holds several, and changes only the switch of a controller that has a user
  name. prplOS and RDK-B hold one until a device check shows more.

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
  > answers every name below *name*, at any depth, and ``False`` where it answers *name* alone. A family
  > that has no form for a value of either field refuses it per value and never reads it.

  *Docstring of `DnsForwarder.add_host_override`.* "Add the host *override*; paired read
  ``list_host_overrides``." is **replaced** (unreleased) by:

  > Add the host *override*, or change the held one with its name and address; paired read
  > ``list_host_overrides``. Both ``enabled`` and ``match_subdomains`` are written. Where the device
  > holds two entries with that name and address, the write is refused per value, naming them:
  > ``remove_host_override`` first is the way out.

  *Docstring of `DnsForwarder.remove_host_override`.* One sentence is **added** at the end:

  > ``enabled`` and ``match_subdomains`` are not part of the key: the removal ignores them, and takes
  > every held entry with that name and address.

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
  | prplOS | page: `Enable` of the host entry | driver | no field on the page: refused |
  | OpenWrt | driver: none, refused | page: `config domain` and `config hostrecord` | page: `list address`, dnsmasq's `--address` "for any host in the given domains" |
  | RDK-B | driver: none, refused | driver | driver: none, refused |
  | FRITZ!OS | driver: none, refused | driver: the LAN host's name | driver: none, refused |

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
  (`docs/archetypes/README.md`, "Secrets"). The order of the fields does not change, and none gets a default.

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
  | `None` | the device holds no password for this direction | no password for this direction, never "leave as held" |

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
  > the password; a mask in its place is no password. Where it holds no user name and returns no
  > password, there is no credential, and the field is ``None``. Each password is judged on its own: a
  > device may return one and not the other. Both are left out of ``repr``.

  *Docstring of `Tr069Client.set_acs`.* The second paragraph is **replaced** (unreleased). Today:

  > The two passwords are required on a write when the ACS authenticates and ``None`` on
  > every read; the written values are confirmed by ``is_tr069_connected`` after the next
  > inform.

  It becomes:

  > Each password is written as given: ``None`` writes that direction without a password, and never
  > means that the held one stays. ``None`` for both the user name and the password removes the
  > credential of that direction. A user name without a password, or a password without a user name, is
  > refused per value where the read could not show it. An ``UNREADABLE`` password is a ``ValueError``
  > naming the field: the caller supplies the password, for example with ``dataclasses.replace``. So the
  > configuration ``get_acs`` returned can be written back where the device returns its passwords.
  > Where it does not, a supplied password is sent whether or not it equals the held one, and is
  > confirmed by ``is_tr069_connected`` after the next inform.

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
  there would make every unauthenticated configuration impossible to write back.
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
  | RouterOS | driver: lease, ARP and neighbour entries, several possible | driver: not read today; n.e. |
  | RDK-B | driver: `IPAddress`; a table of all n.e. | driver: a table `IPv6Address` |
  | FRITZ!OS | page: one `NewIPAddress` per entry | page: no output for one: `None` |

  *Documents*: prplOS `tr181-hosts`, `hosts-definitions.odl`; FRITZ!OS TR-064, Hosts.

  *Corpus impact*: prplOS, OpenWrt and RouterOS return more addresses than today. FRITZ!OS returns `None`
  for IPv6 instead of an empty tuple, and so does RouterOS until its device check.

### P6 — model `WpsState`: what a method of `None` means

- **Item**: P6, model (`WpsState`), docstring only.
- **Need**: the docstring says that *method* is `None` while the session is idle. Two families give a
  session state without the method, for a running or an ended session. A test that follows the docstring
  takes such a session for an idle one.
- **Proposed design**: no field changes.

  *Docstring of `WpsState`*, **replaced** (unreleased). Today:

  > A BSS's WPS session: its *session* state and the *method* it was opened with (``None``
  > while ``IDLE``).

  It becomes:

  > A BSS's WPS session: its *session* state and the *method* it was opened with. *method* is ``None``
  > where there is no session (*session* is ``IDLE``), and where the device does not state the method of
  > the session it reports; *session* tells the two apart.
- **Mechanism**: `extend`
  A docstring correction. An `UNKNOWN` member of `WpsMethod` is not needed: *session* already separates the
  two cases, and `WpsMethod` is also what a caller would choose from.
- **Placement**: promote — `testprotocols.models.wifi`.
- **Affected**: no driver changes.
- **Neutrality evidence**: prplOS publishes `PairingInProgress`, "Indicates whether WPS pairing is busy",
  with no method (page: `pwhm`, `wld_accesspoint.odl`). OpenWrt's driver reports the last result of an ended
  session without its method (driver). FRITZ!OS's driver reports `UNKNOWN` without a method (driver).

## Out of scope

- **The PPPoE password** (`PppoeCredentials.password`) belongs to the proposal on the WAN mode.
- **The Wi-Fi passphrase** as a tagged secret. `GAPS.md` records it.
- **A state per window of a host block.** See open point 2.
- **The credentials, access rights and topics of a USP controller**, and the connection state of the agent
  (`GAPS.md` records the latter).
- **DNS entries that match by a pattern or answer with another record type.**
- **The Wi-Fi records.** See open points 6 and 7.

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
- `DnsHostOverride(name, address)` asks for *name* alone. A caller who relied on names below it states
  `match_subdomains=True`.

*For driver authors*, the changelog entries of the new records and members state the shapes above. The work:

- `HostFilter`: join the entries of a host, report the times in the one form, and remove every entry.
- `UspAgent`: implement `remove_controller` and `list_controllers`; stop deleting other controllers.
- `DnsForwarder`: fill both fields on a read; refuse per value what the family cannot hold.
- `Tr069Client`: tag both passwords; refuse `UNREADABLE`; stop taking `None` as "leave as held".
- `HostTable`: return every address; return `None` for IPv6 where the family publishes none.

*Reference drivers.* All five implement P1 and P3 to P5, and the three of the `usp` tier P2, before the
`feat:` PR merges. Where a device check below is open, the driver does what its last column says.

## Decisions reopened

All are in `docs/architecture/cpe-gateway-protocol-design.md`, which gets a dated note.

| Decision | Where recorded | Item | Why it is replaced |
| --- | --- | --- | --- |
| A host block has one schedule | "Host filtering"; manifest M11 | P1 | Every family can hold several windows for one host, and one such host fails the whole list |
| The agent has one controller, with a write and no removal | "Remote management"; manifest M35 | P2 | One family documents a table. The single read hid entries and the write deleted them |
| A host override is a name and an address | the `DnsForwarder` decision; manifest M7 | P3 | Two families document each of the two settings |
| The ACS passwords are `None` on every read, because "no column returns a stored secret" | "Remote management"; manifest M22 | P4 | One family's own page shows them as plain options, another prints them on request |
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
   addresses, one meaning per element.
10. **Proportionality.** Three new fields, three changed ones, one read replaced and one member added. No
    runtime code in `testprotocols`.
11. **Method grain.** Each write concerns one object. No write prepares ground for another.
12. **Unambiguous members.** `None` has one meaning in `AcsConfig` and in *ipv6_addresses*. In
    `WpsState.method` it has two, and *session* tells them apart. The keys are the MAC, the endpoint
    identifier, and the name with the address.

## Open points for the maintainer

1. **A host whose entries are partly switched off** (P1). *Recommendation*: two records in the list, a raise
   in the keyed read, and `unblock_host` as the way out.
2. **A window with its own switch, held off inside an entry** (P1). One family documents it. The read raises,
   as the README's "Own state" asks. *Recommendation*: accept the raise. A later defaulted field
   `WeeklySchedule.enabled` only adds.
3. **The rights a new USP controller gets** (P2). One family requires them when a controller is added, and
   its driver grants all of them. *Recommendation*: keep that, state it in the driver's docstring, and add no
   field on the evidence of one family.
4. **A switch shared by two addresses of one DNS name** (P3), on one family. *Recommendation*: a separate
   entry for the address, and a refusal where the device does not take one.
5. **Two entries of one MAC in a host table** (P5): one family can hold an old entry beside a present one.
   *Recommendation*: one `LanHost` per MAC with the addresses of both, *active* where either is, and the name
   of the active entry. Confirm the case on a device first; until then the driver stays as it is.
6. **`WifiStation` reports invented values.** `associated_since`, the byte and packet counters and
   `tx_retries` are plain numbers, and four drivers fill in a zero or the time of the read where the device
   gives none. The record is released. The no-period exception (`docs/architecture/precise-types-design.md`)
   looks met: a family has no value to report, and no form of the field can be kept. *Recommendation*: cheap
   enough to take before 0.14.0. Widen the fields to `T | None` in a small proposal of its own, which
   proves both conditions per field. It is not added here, because it changes released fields.
7. **`WifiBssConfig` does the same** for `dtim_period`, `mfp` and `captive_portal`. *Recommendation*: take the
   three in that same proposal. Leave the two meanings of `None` in `max_clients` and `vlan_id` until after
   0.14.0: separating them needs a new form, not a wider type.

## Device checks

| Check | Item | Until then |
| --- | --- | --- |
| How the family with one field per week day prints and takes several ranges in one field | P1 | several ranges on one day are refused per value; on a read they raise |
| Whether the agent holds several controllers, on the two families configured through a reset file | P2 | another *endpoint_id* is refused while one is held; the read reports every instance the agent prints |
| Whether the agent starts with no controller, on the same two | P2 | the removal is sent and marked in the driver as not verified |
| Whether two controllers can have one endpoint identifier, on the family with a table | P2 | both are reported, and a change is refused |
| That an override answers the exact name only, on the three families cited from the driver | P3 | reads `match_subdomains=False`, marked in the driver as not verified |
| Whether two host entries can have one name, on the family with several addresses per entry | P3 | switching off one of two addresses is refused per value |
| Whether the interface the driver uses returns the two passwords, on the family that prints them on request | P4 | a masked or missing password beside a user name reads `UNREADABLE` |
| What a read of the ACS password returns, on the family where it is n.e. | P4 | text reads `CLEAR`; an empty answer beside a user name reads `UNREADABLE` |
| Whether the host table holds every IPv4 address, on the family where that is n.e. | P5 | the one address is reported |
| Whether an IPv6 neighbour entry gives the host's MAC, on the family whose driver reads none | P5 | *ipv6_addresses* is `None` |
| Whether one MAC can have two entries in the host table, on the family of open point 5 | P5 | see open point 5 |
