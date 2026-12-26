"""Reachability probe template — a probe the device holds, scheduled to run or not, and its
verdict.

In scope: an ICMP-echo probe the device configures and holds until it is removed, scheduled to run
or not, keyed by name, and the probe's current verdict. A static route follows a probe
through ``StaticRoute.probe``. Out of scope: the general track object, by which a feature other than
a static route follows a probe, and the time a probe's state last changed (some families print
a time, some an elapsed duration). A one-shot reachability check is ``NetworkProbe``.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from testprotocols.models.router import ProbeConfig, ProbeState


@runtime_checkable
class ReachabilityProbe(Protocol):
    """Abstract contract for configured reachability probes."""

    def set_probe(self, probe: ProbeConfig) -> None:
        """Create or replace a probe.

        The member creates or replaces the probe ``probe.name`` and schedules it to run, or holds it
        not scheduled, as ``probe.enabled`` says, until it is removed. It sets no start time or
        trigger, lifetime, single run or age-out. A family that cannot hold a probe not scheduled
        refuses ``enabled=False`` per value. A write to a held probe whose schedule holds a start
        time or a trigger other than "now" raises the no-acknowledgement error the read raises over
        it, naming the probe, and nothing is sent. The write is not refused while a static route
        follows the probe. ``source`` is a source address the device holds, in address form only; a
        family that also needs an egress interface derives it from its route to *target*. A field
        left ``None`` on a write reads back as the value the device holds, which may be the family's
        default. A family that numbers its probes keeps the name in the probe's free label, and the
        driver allocates the number. A value the family cannot hold (a per-probe timeout, an
        instance) is refused per value. The caller errors ``ProbeConfig`` states raise
        ``ValueError`` before any request; a well-formed value the family cannot hold is refused per
        value after them. A ``vrf`` that is well-formed but that the device does not hold raises
        ``KeyError``, from the driver's own read before any write; the member does not create it.

        A family that replaces a probe by delete-and-re-create records, in a ``lossy:`` line with
        its source, the window in which a route bound to the probe is withdrawn.

        A write rejected at any step raises naming the step; the driver puts nothing back. The state
        is then the as-found probe where the family commits atomically, otherwise the steps applied
        before the rejection.
        """
        ...

    def get_probe(self, name: str) -> ProbeConfig:
        """Return the probe *name*. Raises ``KeyError`` for an unknown name."""
        ...

    def list_probes(self) -> list[ProbeConfig]:
        """Return every probe the device holds but those named below; ``[]`` = none.

        Reports ICMP-echo probes only.

        A probe held not scheduled to run is listed, with ``enabled=False``. A probe whose
        schedule holds a start time or a trigger other than "now" cannot be stated by
        ``enabled``: the read raises naming it (``get_probe`` likewise), whether or not the time
        has passed or the trigger has fired. A delay after the probe or the device starts is not a
        start time: such a probe is listed, and the delay is not reported. A delay the schedule
        holds as its start, in place of "now", is one: the read raises.

        On a family that ``GAPS.md`` (2026-12-26, "objects that a read leaves out on some families")
        counts for this member, a probe that another owner holds, or that lacks the driver's tag, is
        left out of this read, for now; the driver's docstring says so.
        """
        ...

    def remove_probe(self, name: str) -> None:
        """Remove the probe *name*. Raises ``KeyError`` for an unknown name.

        The removal takes the object whole, settings no read reports included. It is refused only
        where the family cannot remove the object, or where the result would not read back. A static
        route that follows the probe (``StaticRoute.probe``) does not block it: what the device then
        does is its reaction, and a rejection is reported as one.
        """
        ...

    def get_probe_state(self, name: str) -> ProbeState:
        """Return the probe *name*'s current result. Raises ``KeyError`` for an unknown name.

        ``verdict`` is the plane's own current verdict for the probe
        (``ProbeVerdict.NO_RESULT`` while the device reports no result, where the family's read
        shows that; see ``ProbeVerdict.NOT_REACHED``). ``None`` has one meaning: the family
        publishes no verdict of its own for this probe; the driver never derives one (not from
        loss, a threshold or any other field). A family that prints figures but no verdict returns
        them with ``verdict=None``, so a test that needs a verdict fails at once instead of
        waiting. The number of lost echoes before it flips is the family's and is not set by this
        member; a test waits for the verdict, which is a ``testoperations`` concern.

        ``UNREACHABLE`` means the probe ran and found the target unreachable; ``NO_RESULT``: the
        device reports no current result for the probe, whether it has not produced its first one
        or does not run (``ProbeConfig.enabled``). A family whose own verdict word covers both
        reports ``UNREACHABLE`` only where a second documented value of the same read shows a result
        exists, ``NO_RESULT`` where that value shows none, and ``NOT_REACHED`` where it cannot tell
        the two apart; never ``UNREACHABLE`` for a probe that may not have run, and never ``None``
        (it does publish a verdict). A test that needs "the probe ran and failed" requires
        ``UNREACHABLE``.

        ``rtt_ms`` and ``loss_percent`` are the figures the family prints for the probe; each is
        ``None`` where the family publishes none. ``figures_span`` is the span the figures cover, a
        ``ProbeSpan``. It is set exactly when at least one figure is set, and ``None`` when neither
        is. Both figures of one read cover the same span: where a family prints the two over
        different spans, the driver reports the one whose span it can state and leaves the other
        ``None``.
        """
        ...
