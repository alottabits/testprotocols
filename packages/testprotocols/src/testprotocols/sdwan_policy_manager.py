"""SD-WAN policy manager template.

Defines the abstract contract for SD-WAN path/policy management: generic
policy application, SLA policies, and application-flow visibility.

Firewall-rule administration is **not** here — it moved to the dedicated
``l3_firewall`` / ``l7_firewall`` capabilities (coherent-domain split; see
SPLITS.md). Also not here: moving flows between the overlay and internet
domains (overlay membership carve-outs) — see ``site_to_site_vpn``. Typed
path steering (``set_uplink_selection`` /
``get_uplink_selection`` over ordered ``UplinkSelectionRule``s; performance
classes reuse ``SLAPolicy`` by name) landed 2026-06-12; the default
(primary) uplink pair (``get_default_uplink`` / ``set_default_uplink``)
landed 2026-07-03 — the network-wide "which uplink carries default-routed
traffic" knob, distinct from per-flow steering. The SLA read
(``get_sla_policies``), the scalar-settings snapshot
(``get_uplink_selection_settings``) and the concurrent-overlay-tunnels
write (``set_active_active_vpn``) landed 2026-08-10 — the read and
converge surface for the settings the rule list rides on. ``apply_policy``
remains, deprecated with no successor, as the generic escape hatch for
vendor-shaped policies beyond that surface, and ``remove_policy``, deprecated with it, removes
only an object of the kind ``apply_policy`` writes. Application-match steering grows on
evidence.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols._compat import deprecated
from testprotocols.models.sdwan_appliance import (
    UplinkSelectionRule,
    UplinkSelectionSettings,
)
from testprotocols.models.wan_edge import AppFlow, SLAPolicy


@runtime_checkable
class SdwanPolicyManager(Protocol):
    """Abstract contract for SD-WAN policy management operations."""

    @deprecated(
        "Deprecated, with no successor. Removal not before the first release 6 months "
        "after the release that deprecates it.",
        category=None,
    )
    def apply_policy(  # object: deprecated form kept until removal
        self, policy: dict[str, object]
    ) -> None:
        """Apply a generic SD-WAN policy specified as a dict.

        The typed members of this capability (``configure_sla_policy``,
        ``set_uplink_selection``, ``set_default_uplink``, ``set_active_active_vpn``)
        cover what a policy expresses.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found SD-WAN policy where the family commits atomically, otherwise the steps
        applied before the rejection.

        Deprecated, with no successor. Removal not before the first release 6 months after the
        release that deprecates it.
        """
        ...

    @deprecated(
        "Deprecated, with no successor, as for apply_policy: a rule is removed by writing "
        "set_uplink_selection without it, an SLA policy by remove_sla_policy. Removal not "
        "before the first release 6 months after the release that deprecates it.",
        category=None,
    )
    def remove_policy(self, name: str) -> None:
        """Remove the SD-WAN policy object of the kind ``apply_policy`` writes, by its name.

        No record defines the name, so the member is deprecated rather than given a key.
        During the period this member removes the SD-WAN policy object of the kind
        ``apply_policy`` writes (the driver's docstring names the kind per family, with its
        source) whose name is *name*, where exactly one is held, and refuses per value
        (``NotSupportedError``, naming *name*), nothing sent, where none of that kind or several
        answer. Who created the object plays no part. On a family whose policy object is a kind
        another member of this capability writes (an uplink-selection rule, which
        ``set_uplink_selection`` owns; an SLA policy, which ``configure_sla_policy`` and
        ``remove_sla_policy`` own), the member is refused whole (``NotSupportedError``).

        The member selects nothing by a label (``UplinkSelectionRule.name`` is one) and reaches
        no concern another member writes (``docs/archetypes/README.md``, "Read and write reach"
        and "Nothing picked"). No read reports the objects ``apply_policy`` writes, so the
        member has no paired read, as released.

        Deprecated, with no successor, as for ``apply_policy``: a rule is removed by writing
        ``set_uplink_selection`` without it, an SLA policy by ``remove_sla_policy``. Removal not
        before the first release 6 months after the release that deprecates it.
        """
        ...

    def configure_sla_policy(self, policy: SLAPolicy) -> None:
        """Configure an SLA policy on the SD-WAN device.

        *name* is the key, one policy per name (``SLAPolicy``): the member creates the policy
        ``policy.name`` or updates it in place.

        The record is complete: after the write the policy holds the thresholds and conditions given
        and no others. A field given as ``None``, or ``False`` for *use_remote_status*, takes away
        what the policy held in that field's form. It never means "leave as it is" ("``None`` in a
        request", ``docs/archetypes/README.md``). A family that has no such threshold or condition
        refuses a value per value (``NotSupportedError``), naming the field, and its read reports
        ``None`` or ``False``. A family that cannot hold a policy without a given threshold, or without any,
        refuses ``None`` in the same way. All refusals come before anything is sent. The driver
        never writes a figure in the place of ``None``, neither a large one nor the device's own
        default.

        *unreported_conditions* is no input. The words of the request must be those of the held
        policy, and the conditions then stay as they are. A request that leaves a held word out is
        refused per value, naming the word, since the condition could not be put back;
        ``remove_sla_policy`` is the way out, which takes the policy whole. A word the held policy
        does not carry is refused per value too, and so is any word for a policy the device does not
        hold. A field whose held form is among the words stays ``None`` in the request, as it was
        read, and the condition stays; a value for it is refused per value, naming both. To change
        one threshold and keep the rest, a caller writes the policy it read with that threshold
        replaced (``dataclasses.replace``).

        A probe the device does not hold is a ``KeyError``, naming it. The member creates no probe.
        A name that two held probes answer to is refused per value, naming them, save where the held
        limit names one of them already: that one stays.
        """
        ...

    def remove_sla_policy(self, name: str) -> None:
        """Remove the SLA policy with the given name.

        *name* is the key, one policy per name (``SLAPolicy``); ``KeyError`` where none answers.

        The policy goes whole, its *unreported_conditions* included. These cannot be written back:
        ``configure_sla_policy`` accepts no word that the held policy does not carry.
        """
        ...

    def get_application_flows(
        self,
        since_s: int = 60,
        app_filter: str | None = None,
    ) -> list[AppFlow]:
        """Return application flows observed in the last *since_s* seconds.

        Where the plane publishes no per-flow record, an entry is an aggregate (per
        application, or per application and destination), and a field the plane does not
        publish reads ``""``.
        """
        ...

    def get_default_uplink(self) -> str:
        """Return the name of the network's default (primary) uplink.

        It is the uplink the family designates as primary — e.g. ``"wan1"`` — by the uplink
        name (``testprotocols.wan_uplinks``). It carries all default-routed traffic that no
        uplink-selection rule steers elsewhere only while ``load_balancing_enabled`` is not
        ``True`` (``get_uplink_selection_settings``); with load balancing on, default-routed
        traffic is shared and the primary keeps its designation. ``""`` means no single
        default: the family holds no primary, and a driver never names one by position or by
        inference from a cost or priority. A designation is a setting the family documents as
        the default or primary uplink; a cost, priority, weight or position is not one
        ("Nothing picked"). A family that holds no such setting reads ``""`` (``None`` after
        the period) on every unit, accepts ``set_default_uplink(None)`` as a write that
        changes nothing, and refuses a named uplink (``NotSupportedError``, nothing sent).

        Deprecated: ``""`` as "no single default"; the return type becomes ``str | None``,
        with ``None`` where the family holds no primary, and ``""`` means that until then.
        Removal not before the first release 6 months after the release that deprecates it.
        """
        ...

    def set_default_uplink(self, uplink: str | None) -> None:
        """Set the network's default (primary) uplink, or remove it with ``None``.

        *uplink* is the uplink name (``testprotocols.wan_uplinks``). Changes only which uplink
        the family designates as primary; the ordered uplink-selection rules
        (``set_uplink_selection``) are left untouched. Drivers reject names the product cannot
        express (e.g. an uplink the appliance does not have) rather than approximating.
        ``set_default_uplink(None)`` removes the primary; a family that always holds one refuses
        ``None`` per value (``docs/archetypes/README.md``, "Per-value refusal"). A designation
        is a setting the family documents as the default or primary uplink; a cost, priority,
        weight or position is not one ("Nothing picked"). A family that holds no such setting
        reads ``""`` (``None`` after the period) on every unit, accepts
        ``set_default_uplink(None)`` as a write that changes nothing, and refuses a named
        uplink (``NotSupportedError``, nothing sent). Paired reads: ``get_default_uplink`` and
        ``get_uplink_selection_settings``.

        Where the family's primary-uplink notion is a preference several uplinks can
        share, the other uplinks sharing it are moved below *uplink*, which ends their
        load sharing; the driver states it.
        """
        ...

    def set_uplink_selection(
        self, rules: list[UplinkSelectionRule], *, vrf: str | None = None
    ) -> None:
        """Replace the ordered uplink-selection rule list with *rules*.

        *vrf* names the instance whose rules this call reads or replaces
        (``docs/archetypes/README.md``, "One meaning of ``vrf``"). The rules of other instances are
        not returned, and a write, the empty list included, leaves them as held. A rule the device
        holds once for several instances is returned for each of them, and a write through one
        changes it for all, which the driver's docstring states ("Shared-object scope"). For a list
        the device holds once for all instances, ``None`` is that list; any other value is refused
        per value, saying so.

        The list is the complete steering policy in evaluation order, as the read reports it. The
        write replaces and removes what its read reports, a reported entry the list leaves out
        whole. Where the read raises over an entry, a non-empty list raises the same
        no-acknowledgement error, and nothing is sent; the empty list is sent and removes it. An
        entry that belongs to another function of the same device list is left as held
        (``docs/archetypes/README.md``, "Read and write reach").

        A rule referencing a ``performance_class`` requires the named ``SLAPolicy``
        to be configured (``configure_sla_policy``); products that cannot
        express arbitrary performance thresholds raise unsupported-capability
        for such rules rather than approximating.

        A rule given with *when_no_path_meets* ``None`` holds no such setting after the write: a
        held value is taken away. A family without the setting refuses a value per value
        (``UplinkSelectionRule``).

        On a family whose overlay exclusions are rules of this policy list
        (``SiteToSiteVpn.set_vpn_exclusions``), a rule carrying the exclusion members' mark (the tag
        or name mark the driver writes, which its docstring states) is neither reported nor written,
        and a request whose steering rules' position relative to a held marked exclusion is not
        determined by the request is refused per value, naming the rule
        (``docs/archetypes/README.md``, "Matched by key"; proposal question 12, "One device list").
        Where what the two lists mean fixes the order, the position counts as determined
        (``docs/archetypes/README.md``, "Matched by key"). Where the family's rules cannot carry the
        mark, the member refuses (``NotSupportedError``, naming the rule).

        Requested entries are paired with held ones by the key, ``(scope, match,
        unreported_matches)`` (``UplinkSelectionRule``) (``docs/archetypes/README.md``, "Matched by
        key"; ``docs/proposals/README.md``, question 12, *Identity*), never by position or by a
        label, and no selector is resolved by a pick ("Nothing picked"): two entries of one request
        that share a label are accepted where the family holds the name as a label; where the
        family's device keys the entry by that name (it refuses a second entry of one name), a
        request holding two entries of one name is refused per value (``NotSupportedError``, naming
        the name), nothing sent.

        Where the device holds two entries of one key, the read reports both. A write whose list
        leaves that key out is sent and removes both, the empty list included. A write whose list
        keeps the key is refused per value (``NotSupportedError``), naming the entries, and nothing
        is sent, since the driver cannot tell which of the two to keep; writing the list without
        that key first is the way out. What a cut-off write of the same function left, two entries
        of one key or one object the record cannot state, is completed instead
        (``docs/archetypes/README.md``, "Matched by key"). A request holding two entries of one key
        is a caller error (``ValueError``), naming the key, and nothing is sent.

        A write rejected at any step raises naming the step; the driver puts
        nothing back. The state is then the as-found uplink-selection rule list
        where the family commits atomically, otherwise the steps applied before
        the rejection.
        """
        ...

    def get_uplink_selection(self, *, vrf: str | None = None) -> list[UplinkSelectionRule]:
        """Return the uplink-selection rules in evaluation order.

        *vrf* names the instance whose rules this call reads or replaces
        (``docs/archetypes/README.md``, "One meaning of ``vrf``"). The rules of other instances are
        not returned, and a write, the empty list included, leaves them as held. A rule the device
        holds once for several instances is returned for each of them, and a write through one
        changes it for all, which the driver's docstring states ("Shared-object scope"). For a list
        the device holds once for all instances, ``None`` is that list; any other value is refused
        per value, saying so.

        Every rule is reported but those named below; a match condition the record has no field for
        is named in the rule's ``unreported_matches`` (``UplinkSelectionRule``).
        *when_no_path_meets* is ``None`` where the rule holds no such setting, and on a family
        without one.

        On a family whose overlay exclusions are rules of this policy list
        (``SiteToSiteVpn.get_vpn_exclusions``), a rule carrying the exclusion members' mark (the
        tag or name mark the driver writes, which its docstring states) is not reported: it is
        an exclusion, read through ``SiteToSiteVpn``; a rule without the mark is a steering
        rule. Where the family's rules cannot carry the mark, the member refuses
        (``NotSupportedError``, naming the rule).

        On a family that ``GAPS.md`` (2026-12-26, "rules without the driver's mark that no function
        reports") counts for this member, a rule in a policy container of another name than the
        driver's is reported by no function, for now; the driver's docstring says so and names the
        container.
        """
        ...

    def get_sla_policies(self) -> list[SLAPolicy]:
        """Return the configured SLA policies (performance classes).

        The paired read of ``configure_sla_policy`` / ``remove_sla_policy``:
        the thresholds and conditions the product applies, in the units of
        ``SLAPolicy``, and ``None`` for one the policy does not state; names as
        configured. Policies the product created outside this session are
        included — a caller arranging classes captures this read as its restore
        reference and removes only what it configured.

        A figure the device stores but does not apply reads ``None``. Where the device applies a
        threshold and does not publish the figure, ``None`` would be false: the read raises the
        no-acknowledgement error, naming the policy and the field. ``None`` is read also where the
        family has no such threshold or condition, and for a further condition held in a form its
        field cannot state, which has a word in *unreported_conditions*.

        A family whose classes are fixed, so that both writes are refused whole, refuses this read
        whole too (``NotSupportedError``): ``[]`` would say that no class steers the traffic.
        """
        ...

    def get_uplink_selection_settings(self) -> UplinkSelectionSettings:
        """Return the scalar settings framing the uplink-selection rule list.

        One snapshot of the network-wide knobs — default uplink, load
        balancing, concurrent overlay tunnels — read together so a caller
        converging or restoring them works from a single consistent capture.
        """
        ...

    def set_active_active_vpn(self, enabled: bool) -> None:
        """Enable or disable concurrent overlay tunnels over all active uplinks.

        On products where performance-class steering only evaluates with
        concurrent tunnels enabled, this is the gate a testbed converges
        before arranging classes. Paired read:
        ``get_uplink_selection_settings``; the ordered rule list and the
        default uplink are left untouched.

        Where the family's overlay tunnels are always concurrent, or never, the member
        raises the unsupported-capability error (``NotSupportedError``). Where the family can
        enable concurrent tunnels but has no form that keeps a single tunnel in use,
        ``False`` is refused per value (``docs/archetypes/README.md``, "Per-value refusal").
        """
        ...
