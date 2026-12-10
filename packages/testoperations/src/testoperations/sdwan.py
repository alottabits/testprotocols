"""SD-WAN failover scenario operations — cross-domain composites.

Receives resolved ``netem`` and ``uplinks`` (in the released form, ``router``) template
instances from the caller. These combine netem impairment injection with the uplinks'
reported role to measure failover convergence behaviour. Operations are assertion-free —
callers interpret the returned measurements against scenario-specific thresholds.

Which uplinks carry traffic is read from ``WanUplinks.get_uplinks`` and
``UplinkStatus.carrying_traffic``, partitioned by ``carrying_uplinks``; the deprecated
``Router.get_active_wan_interface`` names one uplink only.
"""

from __future__ import annotations

import time
import warnings
from dataclasses import dataclass
from typing import overload

from testprotocols.models.impairment import Blackout
from testprotocols.netem_controller import NetemController
from testprotocols.router import Router
from testprotocols.wan_uplinks import WanUplinks

from testoperations._renamed import inject


@dataclass(frozen=True)
class CarryingUplinks:
    """The uplinks of one ``get_uplinks()`` read, partitioned by their reported role.

    Each tuple holds uplink names (``testprotocols.wan_uplinks``) in ``get_uplinks()`` order.
    *carrying*: reported as carrying traffic (``carrying_traffic`` ``True``). *not_carrying*:
    reported as not carrying traffic (``False``). *role_unknown*: ``carrying_traffic`` is
    ``None``, no role known.
    """

    carrying: tuple[str, ...]  # reported as carrying traffic
    not_carrying: tuple[str, ...]  # reported as not carrying traffic
    role_unknown: tuple[str, ...]  # carrying_traffic is None: no role known


def carrying_uplinks(uplinks: WanUplinks) -> CarryingUplinks:
    """Partition one ``uplinks.get_uplinks()`` read by ``UplinkStatus.carrying_traffic``.

    An uplink whose ``carrying_traffic`` is ``None`` is never counted as carrying and never
    as not carrying; it is listed in ``role_unknown``. ``get_uplinks`` takes no choice of the
    caller, and the operation makes none: it partitions one field of one member, each tuple
    in the read's order. The operation asserts nothing. On a family that publishes no role
    every uplink is in ``role_unknown``.

    It replaces ``Router.get_active_wan_interface``: a test reads
    ``carrying_uplinks(device.uplinks).carrying``.
    """
    records = uplinks.get_uplinks()
    return CarryingUplinks(
        carrying=tuple(r.name for r in records if r.carrying_traffic is True),
        not_carrying=tuple(r.name for r in records if r.carrying_traffic is False),
        role_unknown=tuple(r.name for r in records if r.carrying_traffic is None),
    )


_POLL_S = 0.05


@overload
def measure_failover_convergence(  # the released form
    netem_controller: NetemController, router: Router, impaired_wan: str, timeout_ms: int = 3000
) -> float: ...
@overload
def measure_failover_convergence(  # new: the role read, with a deadline
    netem_controller: NetemController,
    *,
    impaired_wan: str,
    uplinks: WanUplinks,
    deadline_ms: int,
    timeout_ms: int = 3000,
) -> float: ...
def measure_failover_convergence(
    netem_controller: NetemController,
    router: Router | None = None,
    impaired_wan: str | None = None,
    timeout_ms: int = 3000,
    *,
    uplinks: WanUplinks | None = None,
    deadline_ms: int | None = None,
) -> float:
    """Inject a blackout of *timeout_ms* on *netem_controller* and measure how long the
    device takes to move traffic off *impaired_wan*, in milliseconds.

    The blackout is ``inject_event(Blackout(), timeout_ms)``; a driver without
    ``inject_event`` gets the released ``inject_transient("blackout", timeout_ms)``.

    *The new form* (``impaired_wan=``, ``uplinks=`` and ``deadline_ms=`` by keyword, no
    *router*) waits until *impaired_wan* is in ``not_carrying`` and another uplink is in
    ``carrying`` (``carrying_uplinks(uplinks)``), and returns the milliseconds from the
    injection to the first read that shows it. An uplink in ``role_unknown`` never ends the
    wait. *deadline_ms* bounds the wait: when it passes first, the operation raises
    ``TimeoutError`` naming *impaired_wan*, *deadline_ms* and the last ``CarryingUplinks`` it
    read; a read that returns after the deadline does not end the wait. The elapsed time and
    the deadline count from the injection call's return, as released.
    ``NetemController.inject_event`` returns at once and schedules the blackout's restore
    itself, so the operation leaves nothing to undo on any exit, the expiry and an exception
    from a read included, and it does not wait for the blackout to end before it raises. A
    controller with only the deprecated ``inject_transient``, whose docstring states no
    return timing, may return only after the blackout ends; the wait then starts after the
    restore. On a family that publishes no role every uplink is in ``role_unknown``, so the
    wait reaches its deadline.

    *The released form* (``netem_controller, router, impaired_wan, timeout_ms``) reads the
    deprecated ``Router.get_active_wan_interface`` and takes its period behaviour: it raises
    the member's ``NotSupportedError`` where several uplinks carry traffic or the family
    publishes no role, and a ``None`` read, "no uplink carries traffic", ends its wait as
    released, so that form measures to the first read in which *impaired_wan* is not the one
    carrying uplink. Its wait is unbounded, as released.

    The call is checked at run time to be one of the two forms: the released form with
    *router* and *impaired_wan* and neither *uplinks* nor *deadline_ms*, or the new form
    with *impaired_wan*, *uplinks* and *deadline_ms* and no *router* (``ValueError``
    otherwise, before the injection).

    Deprecated: the released form, with *router*; pass ``impaired_wan=``, ``uplinks=`` and
    ``deadline_ms=`` by keyword and drop *router*. A call in the released form warns
    (``DeprecationWarning``, at the caller's line). The new-form call is unchanged at the
    removal of ``Router.get_active_wan_interface``, when the released form goes. Removal not
    before the first release 6 months after the release that deprecates it.
    """
    released = router is not None and uplinks is None and deadline_ms is None
    new = router is None and uplinks is not None and deadline_ms is not None
    if impaired_wan is None or not (released or new):
        raise ValueError(
            "measure_failover_convergence: pass either (netem_controller, router, "
            "impaired_wan) or (netem_controller, *, impaired_wan=, uplinks=, deadline_ms=); "
            f"got router={router!r}, impaired_wan={impaired_wan!r}, uplinks={uplinks!r}, "
            f"deadline_ms={deadline_ms!r}"
        )
    if router is not None:
        warnings.warn(
            "measure_failover_convergence(router) is deprecated; pass impaired_wan=, uplinks= "
            "and deadline_ms= by keyword and drop router",
            DeprecationWarning,
            stacklevel=2,
        )
    inject(netem_controller, Blackout(), timeout_ms, {})

    start = time.monotonic()
    if router is not None:
        while True:
            active = router.get_active_wan_interface()  # type: ignore[deprecated]  # the released form reads the deprecated member for its period
            if active != impaired_wan:
                break
            time.sleep(_POLL_S)
        return (time.monotonic() - start) * 1000.0

    assert uplinks is not None and deadline_ms is not None  # the new form, checked above
    while True:
        last = carrying_uplinks(uplinks)
        elapsed_ms = (time.monotonic() - start) * 1000.0
        if elapsed_ms > deadline_ms:
            break
        if impaired_wan in last.not_carrying and any(
            name != impaired_wan for name in last.carrying
        ):
            return elapsed_ms
        if elapsed_ms >= deadline_ms:
            break
        # never a sleep shorter than 1 ms, so the clock always moves on toward the deadline
        time.sleep(max(min(_POLL_S, (deadline_ms - elapsed_ms) / 1000.0), 0.001))
    raise TimeoutError(
        f"measure_failover_convergence: {impaired_wan!r} not moved off within "
        f"deadline_ms={deadline_ms}; last read {last!r}"
    )
