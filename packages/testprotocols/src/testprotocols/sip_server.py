"""Voice / SipServer template.

Defines the abstract contract for SIP server operations including user
management, call tracking and SIP message verification.
"""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable

from testprotocols._compat import deprecated
from testprotocols.models.voice import (
    MwiStatus,
    OfflineMessage,
    RtpStats,
)


@runtime_checkable
class SipServer(Protocol):
    """Abstract contract for SIP server operations."""

    # ------------------------------------------------------------------
    # Abstract properties
    # ------------------------------------------------------------------

    @property
    def name(self) -> str:
        """Human-readable name of this SIP server instance."""
        ...

    @property
    def ipv4_addr(self) -> str | None:
        """IPv4 address of the SIP server, or None if not configured."""
        ...

    @property
    def ipv6_addr(self) -> str | None:
        """IPv6 address of the SIP server, or None if not configured."""
        ...

    @property
    def aor_domain(self) -> str:
        """The host part callers should embed in SIP AORs targeting this
        server (``sip:user@<aor_domain>``). May be an FQDN, an IPv4 literal,
        or an IPv6 bracketed literal — the driver decides which form matches
        its testbed's address-resolution context."""
        ...

    # ------------------------------------------------------------------
    # Abstract methods
    # ------------------------------------------------------------------

    def start(self) -> None:
        """Start the SIP server process."""
        ...

    def stop(self) -> None:
        """Stop the SIP server process."""
        ...

    def restart(self) -> None:
        """Restart the SIP server process."""
        ...

    def get_status(self) -> str:
        """Return a string describing the current SIP server status."""
        ...

    def get_online_users(self) -> str:
        """Return a string listing currently registered/online SIP users."""
        ...

    def add_user(self, user: str, password: str | None = None) -> None:
        """Add a SIP *user* account, optionally with a *password*."""
        ...

    def remove_endpoint(self, endpoint: str) -> None:
        """Remove a SIP user account: this member removes the user account *endpoint*, a name
        ``add_user`` took, and raises ``KeyError`` where none answers. A user account and a
        device registration are two namespaces, removed by two members, each meaning one
        transition (``docs/proposals/README.md``, question 12, *Identity* and *One meaning*);
        a device registration is removed by ``remove_registration``.

        During the period *endpoint* keeps its released reading, a user or a device: it removes
        the user where a user of that name is held and no registration answers to it; where
        only a registration answers, it removes the registration and the driver warns
        (``DeprecationWarning``, attributed to the caller's line), and on a family that refuses
        ``remove_registration`` it is refused per value instead (``NotSupportedError``, naming
        the absence of a registration removal there); where both answer, it is refused per
        value, naming both. Nothing in ``testprotocols`` warns. After the period *endpoint*
        names a user only. No syntactic rule makes the two value spaces disjoint: ``add_user``
        admits a name in the ``user@domain`` form, which is also how an address of record is
        written.

        The removal of a user account is confirmed by a registration attempt of the removed
        user, which the server refuses.

        Deprecated: *endpoint* as an address of record; use ``remove_registration``. At removal
        *endpoint* names a user only. Removal not before the first release 6 months after the
        release that deprecates it.
        """
        ...

    def remove_registration(self, aor: str) -> None:
        """Remove a device registration: this member removes the registration of the device
        under the address of record *aor*: every contact registered for that address of
        record, the account left in place; one contact of several is not a selector this
        member has. It raises ``KeyError`` where none answers. *aor* is written
        ``user@domain``, without the ``sip:`` scheme, the domain as ``aor_domain`` gives it.

        A family that holds no administrative removal of an inbound registration refuses the
        member (``NotSupportedError``, citing its source): on the recorded voice families the
        proxy/registrar implements it and the PBX refuses it. ``get_online_users`` confirms
        the removal, on both.
        """
        ...

    def allocate_number(self, number: str | None = None) -> str:
        """Allocate a DID *number* on the server and return the allocated number."""
        ...

    def get_expire_timer(self) -> int:
        """Return the current SIP registration expire timer value (seconds)."""
        ...

    def set_expire_timer(self, to_timer: int = 60) -> None:
        """Set the SIP registration expire timer to *to_timer* seconds."""
        ...

    def get_active_calls(self) -> int:
        """Return the exact number of currently active dialogs on the server.

        Implementations MUST use a dialog-module backed query (e.g. kamailio
        ``kamcmd dlg.stats_active``). The pre-v0.2.0 "best-effort heuristic"
        based on counting registered contacts is no longer acceptable;
        a driver paired with a v1.3.0+ sipcenter image has access to real
        dialog state and must use it.
        """
        ...

    @deprecated(
        "Deprecated: use read_rtp_relay_stats. Removal not before the first release 6 "
        "months after the release that deprecates it.",
        category=None,
    )
    def get_rtpengine_stats(self) -> dict[str, Any]:  # type: ignore[explicit-any]  # released signature kept until removal
        """Return the fields of ``read_rtp_relay_stats()`` (keys ``engaged``, ``sessions``).

        Deprecated: use :meth:`read_rtp_relay_stats`. Removal not before the first release 6 months
        after the release that deprecates it.
        """
        ...

    def read_rtp_relay_stats(self) -> RtpStats:
        """Return the media relay's statistics: whether it is engaged on any call and
        how many sessions it holds."""
        ...

    def verify_sip_message(  # type: ignore[explicit-any]  # released signature kept until removal
        self,
        message_type: str,
        since: Any = None,
        timeout: int = 5,
    ) -> bool:
        """Verify that a SIP message of *message_type* was received.

        Implementations MUST consult an authoritative log channel: the log the
        SIP server itself writes, or a testbed log that collects it. A probe of
        a service journal that the server's host does not run is not such a
        channel.

        Parameters
        ----------
        message_type:
            The SIP method (``INVITE``, ``MESSAGE``, ``NOTIFY``, an extension method), a
            response code as text such as ``"486"``, or a log marker, matched as the word the
            log carries. An ``int`` response code
            is announced, not yet accepted: it joins the annotation in a later
            release, once implementers have widened their own parameter.
        since:
            Optional point in time; only messages after it are considered, and
            ``None`` considers the whole log. A ``datetime`` is the contract value. The
            released annotation (``Any``) is kept.

            Deprecated: the annotation ``Any``; it narrows to ``datetime | None``. Removal not
            before the first release 6 months after the release that deprecates it.
        timeout:
            Seconds to wait for the expected message.
        """
        ...

    # ------------------------------------------------------------------
    # Voicemail (v0.2.0+)
    # ------------------------------------------------------------------

    def get_voicemail_count(self, user: str) -> int:
        """Return the number of unheard voicemail messages waiting for *user*.

        Returns 0 if the user exists but has no messages. Raises when *user*
        has no mailbox provisioned on the server.
        """
        ...

    def clear_voicemail(self, user: str) -> None:
        """Delete all voicemail messages (heard and unheard) for *user*."""
        ...

    # ------------------------------------------------------------------
    # MWI — Message Waiting Indication (v0.2.0+)
    # ------------------------------------------------------------------

    @deprecated(
        "Deprecated: use read_mwi_status. Removal not before the first release 6 "
        "months after the release that deprecates it.",
        category=None,
    )
    def get_mwi_status(self, user: str) -> dict[str, Any]:  # type: ignore[explicit-any]  # released signature kept until removal
        """Return the fields of ``read_mwi_status(user)`` (keys ``waiting``, ``new``,
        ``old``).

        Deprecated: use :meth:`read_mwi_status`. Removal not before the first release 6 months after
        the release that deprecates it.
        """
        ...

    def read_mwi_status(self, user: str) -> MwiStatus:
        """Return the current MWI status for *user*: the waiting flag and the counts
        of new (unheard) and old (heard but retained) messages."""
        ...

    def set_mwi_status(self, user: str, waiting: bool) -> None:
        """Set the MWI waiting flag for *user*.

        Implementers should emit a ``message-summary`` NOTIFY to any
        subscribed UA so the phone's indicator updates immediately.
        """
        ...

    # ------------------------------------------------------------------
    # Presence (v0.2.0+)
    # ------------------------------------------------------------------

    def get_user_presence(self, user: str) -> str:
        """Return the current presence status string for *user*.

        Typical values: ``"online"``, ``"busy"``, ``"away"``, ``"offline"``.
        Implementations may return provider-specific extensions.
        """
        ...

    def subscribe_to_user(self, watcher: str, watched: str) -> None:
        """Create a presence subscription from *watcher* to *watched*."""
        ...

    def notify_presence(self, user: str, status: str) -> None:
        """Publish presence *status* for *user* to all current subscribers.

        *status* is the provider's own word (typically ``online``, ``busy``, ``away``,
        ``offline``), published as given.
        """
        ...

    # ------------------------------------------------------------------
    # Offline SIP MESSAGE (v0.2.0+)
    # ------------------------------------------------------------------

    def send_offline_message(self, from_user: str, to_user: str, body: str) -> bool:
        """Store a SIP MESSAGE from *from_user* to the offline *to_user*.

        Returns True if the message was stored for later delivery. The
        message is expected to flush on the next successful REGISTER from
        *to_user*.
        """
        ...

    @deprecated(
        "Deprecated: use read_offline_messages. Removal not before the first release "
        "6 months after the release that deprecates it.",
        category=None,
    )
    def get_offline_messages(self, user: str) -> list[dict[str, Any]]:  # type: ignore[explicit-any]  # released signature kept until removal
        """Return the entries as dicts (keys ``from``, ``body``, ``timestamp``): the fields of
        each ``read_offline_messages(user)`` record (``timestamp`` as
        ``"YYYY-MM-DD HH:MM:SS"``, space-separated) or, unchanged, the text the driver
        read from its store.

        Deprecated: use :meth:`read_offline_messages`. Removal not before the first release 6 months
        after the release that deprecates it.
        """
        ...

    def read_offline_messages(self, user: str) -> list[OfflineMessage]:
        """Return the pending offline messages addressed to *user*: each has the
        sender URI, the body and when it was stored."""
        ...

    def clear_offline_messages(self, user: str) -> None:
        """Delete all pending offline messages addressed to *user*."""
        ...
