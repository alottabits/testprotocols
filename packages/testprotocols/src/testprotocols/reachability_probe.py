"""Reachability probe template — a probe the device holds, scheduled to run or not, and its
verdict.

In scope: an ICMP-echo probe the device configures and holds until it is removed, with its schedule,
keyed by name, and the probe's current verdict. A static route follows a probe through
``StaticRoute.probe``. Out of scope: what starts a probe that waits for a trigger, the general track
object, by which a feature other than a static route follows a probe, and the time a probe's state
last changed (some families print a time, some an elapsed duration). A one-shot reachability check
is ``NetworkProbe``.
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
        not scheduled, as ``probe.enabled`` says, until it is removed. It writes the whole of
        ``probe.schedule``: a setting left at its default is written as the default, also over a
        held value. So ``enabled=False`` with the default schedule takes a held schedule away.
        ``enabled=False`` with a schedule the family cannot hold for a probe not scheduled is
        refused per value, naming the settings; stating the default schedule is the way out. A
        family that cannot hold a probe not scheduled refuses ``enabled=False`` per value. An
        age-out is written also while a static route follows the probe. A write to a held probe
        whose schedule the record cannot state (``list_probes``) raises the no-acknowledgement
        error, naming the probe, and nothing is sent. A write of exactly what the device holds sends
        nothing, and starts no new run. The write is not refused while a static route follows the
        probe. ``source`` is a source address the device holds, in address form only; a family that
        also needs an egress interface derives it from its route to *target*. A ``source`` or
        ``timeout_ms`` left ``None`` on a write reads back as the value the device holds, which may
        be the family's default. A family that numbers its probes keeps the name in the probe's free
        label, and the driver allocates the number. A value the family cannot hold (a per-probe
        timeout, an instance) is refused per value. The caller errors ``ProbeConfig`` states raise
        ``ValueError`` before any request; a well-formed value the family cannot hold is refused per
        value after them. A ``vrf`` that is well-formed but that the device does not hold raises
        ``KeyError``, from the driver's own read before any write; the member does not create it.

        A family that replaces a probe by delete-and-re-create, or stops it to change it, records,
        in a ``lossy:`` line with its source, the window in which a route bound to the probe is
        withdrawn.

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

        A probe held not scheduled is listed, with ``enabled=False``. A probe that waits for its
        start time or its trigger is listed with ``enabled=True`` and its schedule. A schedule
        ``ProbeSchedule`` cannot state makes the read raise the no-acknowledgement error, naming the
        probe (``get_probe`` likewise): a start after a delay, a start at a random moment, an end
        given as a time or as a delay, and any other form of start or end the driver does not
        recognise. It is never read as the nearest value. A delay after the probe or the device
        starts is not a start time: such a probe is listed, and the delay is not reported.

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
        device reports no current result for the probe, whether it has not produced its first one or
        does not run (``ProbeConfig.enabled``, ``ProbeConfig.schedule``). A family whose own verdict
        word covers both reports ``UNREACHABLE`` only where a second documented value of the same
        read shows a result exists, ``NO_RESULT`` where that value shows none, and ``NOT_REACHED``
        where it cannot tell the two apart; never ``UNREACHABLE`` for a probe that may not have run,
        and never ``None`` (it does publish a verdict). A test that needs "the probe ran and failed"
        requires ``UNREACHABLE``.

        For a probe that runs once (``ProbeConfig.interval_s`` is ``None``), the verdict and the
        figures are those of its latest run, and nothing replaces them until the probe is started
        again. The verdict is ``NO_RESULT`` before the first run ends, and also afterwards where
        the device reports no result of it. The driver keeps no result of its own.

        ``rtt_ms`` and ``loss_percent`` are the figures the family prints for the probe; each is
        ``None`` where the family publishes none. ``figures_span`` is the span the figures cover, a
        ``ProbeSpan``. It is set exactly when at least one figure is set, and ``None`` when neither
        is. Both figures of one read cover the same span: where a family prints the two over
        different spans, the driver reports the one whose span it can state and leaves the other
        ``None``.
        """
        ...
