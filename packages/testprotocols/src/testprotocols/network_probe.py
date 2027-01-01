"""Network reachability probe template.

Defines the abstract contract for L3/L4 reachability checks initiated from
a host toward an external target. Distinct from ``HttpClient`` (which is
app-layer): a ``NetworkProbe`` verifies whether the SYN/ACK handshake
completes, not whether an HTTP responder is configured at the far end.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class NetworkProbe(Protocol):
    """Abstract contract for L3/L4 reachability probes."""

    def tcp_can_connect(self, host: str, port: int, timeout: int = 5) -> bool:
        """Attempt a TCP connection to *host*:*port* and return reachability.

        Returns ``True`` if the three-way handshake completes within *timeout* seconds, ``False``
        otherwise (connection refused, no route, filtered, timed out). The driver sends no data of
        its own on the connection. Where the family has no command for it, a probe may be configured
        for its duration; the driver then takes a number or name nothing holds and removes the probe
        whatever ends the call. Where the command is a client of an application, the far end sees a
        client connect.

        A host name the device cannot resolve raises, as ``icmp_can_reach`` states.
        """
        ...

    def icmp_can_reach(
        self,
        host: str,
        count: int = 1,
        timeout: int = 5,
        *,
        size: int | None = None,
        source: str | None = None,
        vrf: str | None = None,
        dont_fragment: bool = False,
    ) -> bool:
        """Attempt an ICMP echo to *host* and return reachability.

        Returns ``True`` if at least one of *count* echo requests is answered
        within *timeout* seconds, ``False`` otherwise (no route, filtered,
        timed out). Read-only — echo requests have no side effect on the
        destination.

        *host* is an address or a host name. A name the device cannot resolve is not an unreachable
        host, since no echo was sent: the call raises the rejection error, naming *host*, and never
        returns ``False``. A driver tells the two apart by what the device reports, never by the
        absence of replies. A family whose output does not show the difference refuses a host name
        per value and takes addresses only.

        *size* is the length of the IP packet in bytes, header included.
        A *size* too small to hold the IP and ICMP echo headers (below 28
        for IPv4) is a caller error (``ValueError``).
        ``size`` has one meaning: a driver converts it to the form its plane
        takes, and marks the conversion ``inferred:`` where the vendor does
        not state the plane's size semantics. A family whose reference states
        the size two ways refuses ``size`` until its meaning is verified on a
        device.

        *source* is a source address the device holds, in address form only;
        it never selects the egress interface. A test that wants an interface
        as the source passes that interface's address from
        ``RoutedInterfaces.get_interface``.

        *vrf* is the routing instance the echo is sent in, in the vocabulary of ``RouteEntry.vrf``;
        ``None`` is the instance the driver works in by default, which its docstring names; it has
        no other name here (``docs/archetypes/README.md``, "One meaning of ``vrf``"). A ``vrf`` that
        is well-formed but that the device does not hold raises ``KeyError``, from the driver's own
        read before any request.

        *dont_fragment* forbids fragmentation of the echo requests.

        ``None`` leaves each to the family's default. A family refuses per
        value what it cannot set, with ``NotSupportedError``: a ``size`` it
        cannot convert exactly, a non-``None`` ``vrf`` where it has no
        instance option, ``dont_fragment=True`` where it has no such option.
        """
        ...

    def udp_can_reach(self, host: str, port: int, timeout: int = 5) -> bool:
        """Attempt a UDP exchange with *host*:*port* and return reachability.

        UDP is connectionless and has no handshake, so a dropped datagram is
        indistinguishable from a delivered one at the sender unless the far end
        replies. This probe therefore reports reachability based on a **reply**
        from a UDP responder at the target within *timeout* seconds — callers
        that need a definitive verdict must ensure a responder is present. A
        missing reply (no responder, no route, or filtered) is ``False``.

        Where the family has no command for it, a probe may be configured for its duration; the
        driver then takes a number or name nothing holds and removes the probe whatever ends the
        call. Where the command is a client of an application, the far end sees a client connect.

        A host name the device cannot resolve raises, as ``icmp_can_reach`` states.
        """
        ...
