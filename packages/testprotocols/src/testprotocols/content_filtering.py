"""Content-filtering template — URL / category blocking for a managed appliance.

Defines the abstract contract for an SD-WAN appliance's web content filter:
blocking by normalized content category and an action per URL pattern.

Categories are the normalized ``ContentCategory`` taxonomy owned by commons; the
driver maps each to its product's category id. A URL pattern is held as the
appliance holds its text, with its action (``WebAction``) and, where the family
holds it per pattern, its match (``UrlMatch``); the list states how its patterns
match (``UrlMatchKind``).

In scope: the blocked-category set and the URL patterns with their actions; the
released allow / block URL-pattern lists, deprecated.

Out of scope: application-aware (L7) rules (see ``l7_firewall``), L3 5-tuple
filtering (see ``l3_firewall``), an action per content category, and named URL
lists as objects of their own.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol, runtime_checkable

from testprotocols._compat import deprecated
from testprotocols.models.sdwan_appliance import (
    ContentCategory,
    UrlPattern,
    UrlPatternList,
    UrlRules,
)


@runtime_checkable
class ContentFiltering(Protocol):
    """Abstract contract for an appliance's web content filter.

    The category members (``set_blocked_categories``, ``get_blocked_categories``) and the URL
    members reach disjoint entries: a category member reads and writes the family's predefined
    categories through ``ContentCategory``, a URL member its patterns. Where one object of the
    device holds both, each pair writes only its own entries and leaves the other's as held
    (``docs/archetypes/README.md``, "Read and write reach"). Between them, evaluation follows
    the precedence each ``WebAction`` states over a category action.
    """

    def set_blocked_categories(self, categories: list[ContentCategory]) -> None:
        """Replace the set of blocked content categories with *categories*.

        The write replaces and removes what its read reports, a reported entry the list leaves out
        whole. Where the read raises over an entry, a non-empty list raises the same
        no-acknowledgement error, and nothing is sent; the empty list is sent and removes it. An
        entry that belongs to another function of the same device list is left as held
        (``docs/archetypes/README.md``, "Read and write reach").

        A write rejected at any step raises naming the step; the driver puts
        nothing back. The state is then the as-found set of blocked categories
        where the family commits atomically, otherwise the steps applied before
        the rejection.
        """
        ...

    def get_blocked_categories(self) -> list[ContentCategory]:
        """Return the blocked content categories ``ContentCategory`` has a word for.

        The read covers only those: a blocked category of the family that no member of
        ``ContentCategory`` maps to is not reported, the driver's docstring states so, and a write
        leaves it as held. Where one member stands for several of the family's categories and only
        part of them is blocked, the read raises, naming the member and the categories
        (``docs/archetypes/README.md``, "Ambiguous object"): neither "blocked" nor "not blocked"
        would be true.
        """
        ...

    def get_url_patterns(self) -> UrlPatternList:
        """Return the URL patterns this member manages, in evaluation order, each with its
        action, and how they match (``UrlPatternList``).

        *The match.* Where the family holds the match per pattern, the list reads
        ``PER_PATTERN`` and the read fills each pattern's ``match``; where a pattern's match
        follows from its text (a pattern with a wildcard token matches as a wildcard, a plain one
        as an exact host), the list reads ``PER_PATTERN`` and the read fills each ``match`` from
        the text; where a setting of the list decides how one type of pattern matches
        (subdomains included or not), the read reports the match the setting gives. Where the
        family fixes one match for every pattern, ``match`` is ``None`` and ``match_kind`` names
        the fixed match, or ``UNSTATED`` where the family's documentation does not say how a
        pattern matches. The driver never picks a match (``docs/archetypes/README.md``,
        "Nothing picked").

        *Order.* The list is in evaluation order; a family that evaluates by action precedence
        reports the patterns in that precedence (``UrlPatternList``). Where the device holds two
        entries of one key (``UrlPattern``), the read reports both. The member manages the lists it
        owns; where a list it does not own is evaluated before or among its own patterns, so that
        the reported order would not be the order the device evaluates, the read raises the
        no-acknowledgement error, naming the list, and so does a write of a non-empty list
        (``docs/archetypes/README.md``, "Which error"; ``docs/proposals/README.md``, question 12,
        *One device list*).

        *Entries the record cannot state.* A pattern under an action ``WebAction`` does not name and
        a pattern held with a match ``UrlMatch`` does not name make the read raise the
        no-acknowledgement error, naming the entry (``docs/archetypes/README.md``, "Which error"):
        no entry is left out. A pattern held in a list this member does not own makes it raise the
        same way, naming the list and the entry, so that the read does not look complete when it is
        not (question 12, *Visibility*).

        *Ambiguous entries.* The read raises, naming the entry (``docs/archetypes/README.md``,
        "Ambiguous object"), on a pattern under an action word the driver does not recognise; on
        an entry that has no ``WebAction`` value, such as an exemption whose scope is wider than
        the category filter, or whose scope the read cannot state; and, on a family whose
        documentation does not state whether its allow list overrides a category block, on a
        held allow entry.

        *One device list with the firewall.* On a family whose URL patterns are rules of the
        outbound firewall rule list that ``L3Firewall`` and ``L7Firewall`` also write, the three
        members write one device list. This member owns its rules by a name mark the driver writes,
        which the driver's docstring states ("Read and write reach", ownership by a mark the driver
        writes): a rule without the URL members' mark is a firewall rule, which this member does not
        report, and a rule carrying the URL members' mark is not reported by the firewall members.
        Where the family's rule names cannot carry the mark (a name the device does not keep), the
        read refuses (``NotSupportedError``, naming the rule). Where the device holds two rules of
        one marked name, it raises the no-acknowledgement error, naming them.
        """
        ...

    def set_url_patterns(self, patterns: Sequence[UrlPattern]) -> None:
        """Replace the URL patterns this member manages with *patterns*, in evaluation order.

        It takes the read's tuple (``get_url_patterns().patterns``): ``set(get())`` sends no write.
        The write replaces and removes what its read reports, a reported entry the list leaves out
        whole. Where the read raises over an entry, a non-empty list raises the same
        no-acknowledgement error, and nothing is sent; the empty list is sent and removes it. An
        entry that belongs to another function of the same device list is left as held
        (``docs/archetypes/README.md``, "Read and write reach"). Where one object of the device also
        holds the categories, the write leaves the category members' entries as held. Every refusal
        below is raised before any write.

        *Actions.* An action the family does not hold is refused per value
        (``NotSupportedError``); a family whose documentation does not state whether its allow
        list overrides a category block refuses ``ALLOW`` per value. Where the family's own allow
        entry hands the URL on to the category filter, and an exemption entry carries the scope
        of inspections it skips, ``ALLOW`` is written as the exemption narrowed to the category
        filter only: a wider exemption would switch off scanning no read shows
        (``docs/archetypes/README.md``, "Reads back").

        *The match.* Where the family holds the match per pattern, a request whose pattern has
        ``match`` ``None`` is refused per value (``NotSupportedError``, asking for the match), as
        is a ``UrlMatch`` the family does not hold. Where the family fixes the match, a request
        whose pattern names a ``match`` is refused per value, since the family fixes it. Where a
        pattern's match follows from its text, a request whose ``match`` disagrees with its text
        is refused per value. Where a setting of the list decides how one type of pattern
        matches, a request that would need the setting changed is refused per value: the member
        does not write it. The driver never picks a match ("Nothing picked").

        *The key.* Requested patterns are paired with held ones by the key (``UrlPattern``;
        ``docs/archetypes/README.md``, "Matched by key"), never resolved by a pick. Where the device
        holds two entries of one key, the read reports both. A write whose list leaves that key out
        is sent and removes both, the empty list included. A write whose list keeps the key is
        refused per value (``NotSupportedError``), naming the entries, and nothing is sent, since
        the driver cannot tell which of the two to keep; writing the list without that key first is
        the way out. What a cut-off write of the same function left, two entries of one key or one
        object the record cannot state, is completed instead (``docs/archetypes/README.md``,
        "Matched by key"). A request holding two entries of one key is a caller error
        (``ValueError``), naming the key, and nothing is sent.

        *Order.* On a family that evaluates by action precedence rather than by a held order, a
        request whose actions are in another precedence is refused per value, so that no write is
        reordered silently; patterns of one action are compared as a set. Where a list this member
        does not own is evaluated before or among its own patterns, a non-empty list raises the same
        no-acknowledgement error as the read, naming that list, and nothing is sent; the empty list
        is sent and leaves that list as held.

        *One device list with the firewall.* On a family whose URL patterns are rules of the
        outbound firewall rule list that ``L3Firewall`` and ``L7Firewall`` also write, this member
        writes only the rules carrying the URL members' mark (``get_url_patterns``) and leaves the
        firewall rules alone; a write whose patterns' position relative to the firewall rules is not
        determined by the request is refused per value, naming the rule ("Matched by key";
        ``docs/proposals/README.md``, question 12, *One device list*). Where what the two lists mean
        fixes the order, the position counts as determined (``docs/archetypes/README.md``, "Matched
        by key"). Where a firewall rule blocks the same traffic as a ``BLOCK`` pattern, whether the
        sender gets an answer is not promised. Where the family's rule names cannot carry the mark,
        the write refuses (``NotSupportedError``, naming the rule); where the device holds two rules
        of one marked name, it raises the error the read raises, and nothing is sent.

        A write rejected at any step raises naming the step; the driver puts nothing back. The
        state is then the as-found URL patterns where the family commits atomically, otherwise
        the steps applied before the rejection.
        """
        ...

    @deprecated(
        "Deprecated: use set_url_patterns. Removal not before the first release 6 months "
        "after the release that deprecates it.",
        category=None,
    )
    def set_url_rules(self, allowed: list[str], blocked: list[str]) -> None:
        """Replace the explicit allow / block URL-pattern lists.

        The write replaces and removes what its read reports, a reported entry the list leaves out
        whole. Where the read raises over an entry, a non-empty list raises the same
        no-acknowledgement error, and nothing is sent; the empty list is sent and removes it. An
        entry that belongs to another function of the same device list is left as held
        (``docs/archetypes/README.md``, "Read and write reach").

        *allowed* takes precedence over both *blocked* and category blocks. A category block is
        not "a block" in that sentence: an allowed pattern is ``ALLOW``, which holds against it
        by its meaning.

        During the period this member acts on the ``ALLOW`` and ``BLOCK`` patterns only: it
        replaces them and leaves the patterns under other actions alone. On a family that
        evaluates in order, the allowed patterns are written before the blocked ones. On a
        family whose own allow entry hands the URL on to the category filter, the allowed
        patterns are written, and read, as the exemption narrowed to the category filter,
        ``ALLOW``. On a family where the strictest action applies among the patterns a URL
        matches, the member accepts a request where no blocked pattern can match a URL an
        allowed pattern matches, and refuses it per value (``NotSupportedError``, naming the two
        patterns) where one can, or where the driver cannot show that the two are disjoint; the
        test is conservative, and the driver's docstring states it. On a family whose
        documentation does not state that its allow list overrides a category block, the
        member keeps its released behaviour. The released record holds no match: on a family
        that holds the match per pattern, an existing pattern keeps its match, and a new one
        takes the match the family documents as its default, or is refused per value where it
        documents none ("Reads back"; "Read and write reach").

        A write rejected at any step raises naming the step; the driver puts
        nothing back. The state is then the as-found URL rules where the family
        commits atomically, otherwise the steps applied before the rejection.

        Deprecated: use ``set_url_patterns``. Removal not before the first release 6 months
        after the release that deprecates it.
        """
        ...

    @deprecated(
        "Deprecated: use read_url_rules. Removal not before the first release 6 "
        "months after the release that deprecates it.",
        category=None,
    )
    def get_url_rules(self) -> tuple[list[str], list[str]]:
        """Return the ``(allowed, blocked)`` URL-pattern lists, the fields of
        ``read_url_rules()`` as lists.

        During the period it follows ``read_url_rules``, its error included.

        Deprecated: use :meth:`read_url_rules`. Removal not before the first release 6 months after
        the release that deprecates it.
        """
        ...

    @deprecated(
        "Deprecated: use get_url_patterns. Removal not before the first release 6 months "
        "after the release that deprecates it.",
        category=None,
    )
    def read_url_rules(self) -> UrlRules:
        """Return the explicit allow / block URL-pattern lists.

        During the period it reports the ``ALLOW`` and ``BLOCK`` patterns, and raises the
        no-acknowledgement error, naming the pattern, where one text is held with two matches: the
        device holds something this record cannot state (``docs/archetypes/README.md``, "Which
        error").

        Deprecated: use ``get_url_patterns``. Removal not before the first release 6 months
        after the release that deprecates it.
        """
        ...
