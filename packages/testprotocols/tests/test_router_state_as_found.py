"""Router state as found: the records and members that state it.

Proposal: ``docs/proposals/2027-01-01-router-state-as-found.md`` (P1 to P11). The records hold no
code, so the caller errors the docstrings name (``ValueError``) are the driver's to raise.
"""

from __future__ import annotations

import dataclasses
import inspect
import typing
from enum import Enum, StrEnum

import pytest
import testprotocols
import testprotocols.models as models
from testprotocols.aaa_client import NO_ACCOUNTING, AaaClient, NoAccounting
from testprotocols.access_lists import AccessLists
from testprotocols.bgp import Bgp
from testprotocols.device_lifecycle import DeviceLifecycle
from testprotocols.flow_export import FlowExport
from testprotocols.models.device_management import MemoryUtilization
from testprotocols.models.lifecycle import SoftwareImage
from testprotocols.models.networking import Secret, SecretForm
from testprotocols.models.radius import AaaProtocol, AaaServerConfig, ServerById
from testprotocols.models.router import (
    FlowExportConfig,
    FlowExportProtocol,
    PortLinkConfig,
    SnmpAccess,
    SnmpCommunity,
    SourcesCover,
)
from testprotocols.models.sdwan_appliance import BgpPeerStatus, BgpSessionState
from testprotocols.models.switch import ManagementBinding, ManagementService
from testprotocols.operator_login import (
    LOCAL_ACCOUNTS,
    AccountingServer,
    AfterRefusal,
    DevicePassword,
    LocalAccounts,
    LoginSource,
    NoCheck,
    OperatorLogin,
)
from testprotocols.pcap_capture import PcapCapture
from testprotocols.port_link import PortLink


def _doc(obj: object) -> str:
    return " ".join((inspect.getdoc(obj) or "").split())


def _kw_only_default(record: type, name: str) -> tuple[str, object]:
    """The annotation and default of *record*'s field *name*, which is keyword-only."""
    (found,) = [f for f in dataclasses.fields(record) if f.name == name]
    assert found.kw_only is True
    return str(found.type), found.default


def _param(member: object, name: str) -> inspect.Parameter:
    assert callable(member)
    return inspect.signature(member).parameters[name]


_COMMUNITY = SnmpCommunity(Secret(SecretForm.CLEAR, "example"), SnmpAccess.READ_ONLY)
_EXPORT = FlowExportConfig("192.0.2.9", 2055, FlowExportProtocol.IPFIX, ())


# --- the names -------------------------------------------------------------------------


@pytest.mark.parametrize(
    "name",
    ["NO_ACCOUNTING", "AfterRefusal", "DevicePassword", "NoAccounting"],
)
def test_the_new_member_types_are_exported_at_the_top_level(name: str) -> None:
    assert name in testprotocols.__all__
    assert hasattr(testprotocols, name)


@pytest.mark.parametrize("name", ["ServerById", "SourcesCover"])
def test_the_new_record_types_are_exported_by_models(name: str) -> None:
    assert name in models.__all__
    assert hasattr(models, name)


def test_the_new_enums_hold_the_stated_values() -> None:
    assert [(m.name, m.value) for m in SourcesCover] == [
        ("ALL_REQUESTS", "all_requests"),
        ("OWN_ADDRESS_FAMILY", "own_address_family"),
    ]
    assert [(m.name, m.value) for m in LocalAccounts] == [
        ("LOCAL", "local"),
        ("ALSO_AFTER_REFUSAL", "also_after_refusal"),
        ("LOCAL_LOGINS_ONLY", "local_logins_only"),
    ]
    assert [(m.name, m.value) for m in DevicePassword] == [("PRIVILEGED", "privileged")]
    assert [(m.name, m.value) for m in AfterRefusal] == [
        ("ENDS", "ends"),
        ("NEXT_ENTRY", "next_entry"),
    ]
    assert [(m.name, m.value) for m in NoAccounting] == [("NO_ACCOUNTING", "no_accounting")]
    assert issubclass(SourcesCover, StrEnum)


@pytest.mark.parametrize(
    "member",
    [*LocalAccounts, *DevicePassword, *AfterRefusal, *NoAccounting],
    ids=lambda m: str(m),
)
def test_a_member_of_an_order_or_a_request_never_equals_its_text(member: Enum) -> None:
    assert member != member.value


# --- P1 --------------------------------------------------------------------------------


def test_p1_the_community_states_its_view_and_what_its_sources_cover() -> None:
    assert _kw_only_default(SnmpCommunity, "view") == ("str | None", None)
    assert _kw_only_default(SnmpCommunity, "sources_cover") == ("SourcesCover | None", None)
    assert _COMMUNITY == dataclasses.replace(_COMMUNITY, view=None, sources_cover=None)
    assert dataclasses.replace(_COMMUNITY, view="system") != _COMMUNITY


def test_p1_no_list_is_not_called_any_source() -> None:
    doc = _doc(SnmpCommunity)
    assert (
        "*allowed_sources* are the CIDRs of both address families that may use the community. "
        "``()``: the device holds no list for it."
    ) in doc
    assert "any source" not in doc
    assert "No write changes or creates a group, since others can use it." in doc
    assert "a request from an address family without a source is refused" in doc
    assert "they say nothing of its requests" in doc


# --- P2 --------------------------------------------------------------------------------


def test_p2_the_login_source_takes_every_kind() -> None:
    assert set(typing.get_args(LoginSource)) == {
        str,
        ServerById,
        LocalAccounts,
        DevicePassword,
        AaaProtocol,
        NoCheck,
    }
    assert LOCAL_ACCOUNTS is LocalAccounts.LOCAL


def test_p2_the_docstrings_say_in_which_order_each_source_stands() -> None:
    local = _doc(LocalAccounts)
    assert "Only in a login order, and not as its first entry (``ValueError``)." in local
    assert "As the first or only entry they are always ``LOCAL``." in local
    assert "in a login order it is a ``ValueError``, as nobody has logged in yet" in local
    password = _doc(DevicePassword)
    assert "in a command-authorization order it is a ``ValueError``" in password
    assert "The contract does not read or write the password." in password


def test_p2_what_a_refusal_does_has_a_read_of_its_own() -> None:
    signature = inspect.signature(OperatorLogin.get_login_after_refusal)
    assert list(signature.parameters) == ["self"]
    assert signature.return_annotation == "AfterRefusal"
    doc = _doc(OperatorLogin.get_login_after_refusal)
    assert "except local accounts that the order states as ``ALSO_AFTER_REFUSAL``" in doc
    assert "Where the family's pages do not say, ``NotSupportedError``." in doc
    setter = _doc(OperatorLogin.set_login_order)
    assert (
        "a later entry is tried when the earlier ones cannot be reached; "
        "``get_login_after_refusal`` says whether also after a server's refusal"
    ) in setter
    assert "only when the earlier ones" not in setter


def test_p2_no_kind_of_account_or_password_is_an_accounting_server() -> None:
    doc = _doc(OperatorLogin.set_accounting)
    assert (
        "A ``LocalAccounts``, a ``DevicePassword`` and ``NO_CHECK`` are no accounting servers"
    ) in doc


# --- P3 --------------------------------------------------------------------------------


def test_p3_a_server_named_by_its_identifier_is_never_a_name() -> None:
    held: object = ServerById("x")
    assert held != "x"
    assert held == ServerById(server_id="x")
    assert len({ServerById("x"), ServerById("x"), "x"}) == 2
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(held, "server_id", "y")  # the attribute is read-only to the checkers


def test_p3_the_orders_take_and_give_it() -> None:
    getter = inspect.signature(AaaClient.get_server_order)
    assert getter.return_annotation == "list[str | ServerById] | None"
    assert _param(AaaClient.set_server_order, "names").annotation == "list[str | ServerById]"
    assert set(typing.get_args(AccountingServer)) == {str, ServerById, AaaProtocol}


def test_p3_no_order_raises_over_a_server_without_a_name() -> None:
    for member in (AaaClient.get_server_order, AaaClient.set_server_order):
        doc = _doc(member)
        assert "without a name" not in doc
        assert "carry one name" not in doc
    login = _doc(OperatorLogin)
    assert (
        "A server without a name, and each of two held servers that carry one name, is stated "
        "as a ``ServerById``."
    ) in login
    assert "cannot be stated by names" not in login
    assert "one the device does not hold raises ``KeyError``" in _doc(ServerById)
    assert "A caller never writes one into this record" in _doc(AaaServerConfig)


# --- P4 --------------------------------------------------------------------------------


def test_p4_a_management_binding_names_a_range_of_lines() -> None:
    assert _kw_only_default(ManagementBinding, "line") == ("str | None", None)
    assert ManagementBinding(ManagementService.SSH) == ManagementBinding(
        ManagementService.SSH, line=None
    )
    assert ManagementBinding(line="0 4") != ManagementBinding()
    doc = _doc(ManagementBinding)
    assert "raises, naming the lines; a write with ``None`` writes every line" in doc
    assert "A *line* the device does not hold raises ``KeyError``." in doc


def test_p4_the_slot_members_leave_differing_lines_to_the_binding() -> None:
    assert "``ManagementBinding(line=X)``" in _doc(AccessLists.get_bound_list)
    doc = _doc(AccessLists.set_bound_list)
    assert "Lines of remote logins that hold different lists are no such slot" in doc
    assert "a write without ``ManagementBinding.line`` writes every line" in doc


# --- P5 --------------------------------------------------------------------------------


def test_p5_negotiation_off_stands_alone() -> None:
    config = PortLinkConfig(auto_negotiate=False)
    assert (config.speeds_mbps, config.duplex) == (frozenset(), None)
    doc = _doc(PortLinkConfig)
    assert "the one speed it sets (two or more are a ``ValueError``)" in doc
    assert "an empty set or ``None`` means that it sets none" in doc
    assert "are required" not in doc
    assert "states what its values mean with negotiation on and off" in _doc(PortLink.set_port_link)


# --- P6 --------------------------------------------------------------------------------


def test_p6_a_neighbour_the_report_leaves_out_has_no_invented_number() -> None:
    (found,) = [f for f in dataclasses.fields(BgpPeerStatus) if f.name == "remote_as"]
    assert found.type == "int | None"
    assert found.default is dataclasses.MISSING
    left_out = BgpPeerStatus("192.0.2.1", None, BgpSessionState.UNKNOWN)
    assert [
        f.name for f in dataclasses.fields(left_out) if getattr(left_out, f.name) is not None
    ] == ["peer_ip", "state"]


def test_p6_the_texts_say_what_its_entry_holds() -> None:
    doc = _doc(BgpPeerStatus)
    assert "``None`` where its report gives none" in doc
    assert "the family does not publish it, or the report leaves the neighbour out" in doc
    assert (
        "is listed with its *peer_ip*, ``state`` ``UNKNOWN`` and ``None`` in every other field"
    ) in _doc(Bgp.get_bgp_neighbors)
    assert "or its report leaves the configured neighbour out" in _doc(BgpSessionState)


# --- P7 --------------------------------------------------------------------------------


def test_p7_the_export_names_its_source_as_an_interface() -> None:
    assert _kw_only_default(FlowExportConfig, "source_interface") == ("str | None", None)
    assert dataclasses.replace(_EXPORT, source_interface=None) == _EXPORT
    assert "refuses both together" in _doc(FlowExportConfig)
    getter = _doc(FlowExport.get_flow_export)
    assert "A source held in another form" not in getter
    assert "A source held in a form neither field states raises, naming it." in getter
    assert "*source*, *source_interface* or *sampling_rate* ``None``" in _doc(
        FlowExport.set_flow_export
    )


# --- P8 --------------------------------------------------------------------------------


def test_p8_an_update_takes_the_accounting_port_away() -> None:
    assert NO_ACCOUNTING is NoAccounting.NO_ACCOUNTING
    port = _param(AaaClient.update_server, "acct_port")
    assert port.annotation == "int | NoAccounting | None"
    assert port.default is None
    assert port.kind is inspect.Parameter.KEYWORD_ONLY
    assert _param(AaaClient.add_server, "acct_port").annotation == "int | None"
    doc = _doc(AaaClient.update_server)
    assert "*acct_port* ``NO_ACCOUNTING`` takes the accounting port of the entry away" in doc
    assert "the ``ValueError`` of an *acct_port* there is for a number" in doc


# --- P9 --------------------------------------------------------------------------------


def test_p9_a_capture_takes_a_duration() -> None:
    duration = _param(PcapCapture.start_capture, "duration_s")
    assert duration.annotation == "int | None"
    assert duration.default is None
    assert duration.kind is inspect.Parameter.KEYWORD_ONLY
    doc = _doc(PcapCapture.start_capture)
    assert "Below 1 is a ``ValueError``." in doc
    assert "the driver never ends the capture in the device's place" in doc
    assert (
        "``stop_capture`` is accepted after the capture has ended by itself and gives the same file"
    ) in doc


# --- P10 -------------------------------------------------------------------------------


@pytest.mark.parametrize("name", ["shared_bytes", "cache_bytes", "available_bytes"])
def test_p10_each_optional_memory_figure_stands_alone(name: str) -> None:
    figures = {"shared_bytes": None, "cache_bytes": None, "available_bytes": None, name: 7}
    record = MemoryUtilization(100, 60, 40, **figures)
    assert getattr(record, name) == 7
    assert [f.name for f in dataclasses.fields(record) if getattr(record, f.name) is None] == [
        other for other in figures if other != name
    ]


def test_p10_an_estimate_is_never_the_free_figure() -> None:
    doc = _doc(MemoryUtilization)
    assert "are each ``None`` where the device prints no such figure" in doc
    assert "is *available_bytes* and never *free_bytes*" in doc
    assert "together or not at all" not in doc


# --- P11 -------------------------------------------------------------------------------


@pytest.mark.parametrize("name", ["activate_image", "rollback_image"])
def test_p11_the_caller_asks_for_the_restart(name: str) -> None:
    restart = _param(getattr(DeviceLifecycle, name), "restart")
    assert restart.annotation == "bool"
    assert restart.default is False
    assert restart.kind is inspect.Parameter.KEYWORD_ONLY


def test_p11_a_commit_is_a_member_of_its_own() -> None:
    signature = inspect.signature(DeviceLifecycle.commit_image)
    assert list(signature.parameters) == ["self"]
    assert signature.return_annotation == "None"
    doc = _doc(DeviceLifecycle.commit_image)
    assert "With nothing to commit, nothing is sent." in doc
    assert "raises ``NotSupportedError``. ``finalize_boot`` does not commit." in doc
    assert "this member never commits (``commit_image``)" in _doc(DeviceLifecycle.activate_image)
    assert "The member never commits." in _doc(DeviceLifecycle.upgrade_firmware)


def test_p11_a_family_without_staged_images_refuses_five_members() -> None:
    doc = _doc(DeviceLifecycle)
    assert (
        "from all five staged members: ``list_images``, ``stage_image``, ``activate_image``, "
        "``rollback_image`` and ``commit_image``"
    ) in doc
    assert "``rollback_image`` and ``commit_image``" in _doc(DeviceLifecycle.list_images)


def test_p11_the_baseline_is_of_any_restart_a_member_caused() -> None:
    caused = "the most recent restart a member of this protocol caused"
    boot = _doc(DeviceLifecycle.wait_for_boot)
    assert f"unambiguously postdates {caused}" in boot
    assert "A restart no member caused" in boot
    assert f"since {caused}" in _doc(DeviceLifecycle.verify_booting)
    assert "records the baseline only where the device's answer announces the restart" in _doc(
        DeviceLifecycle.rollback_image
    )


def test_p11_the_way_back_and_the_list_state_the_commit() -> None:
    assert (
        "``activate_image`` with *restart*, and ``commit_image`` where ``list_images`` shows the "
        "same"
    ) in _doc(DeviceLifecycle.upgrade_firmware)
    assert "it is ``next_boot`` only after ``commit_image``" in _doc(DeviceLifecycle.list_images)
    assert "that is the committed image, while *running* is the activated one" in _doc(
        SoftwareImage
    )
    assert _doc(DeviceLifecycle.finalize_boot) == (
        "Finalize the boot sequence and return True if the device is ready."
    )


# --- the review of the records ---------------------------------------------------------


@pytest.mark.parametrize(
    ("member", "sentence"),
    [
        (
            AccessLists.get_bound_list,
            "On a family that binds a list to each range of remote-login lines, "
            "``ManagementBinding(line=X)`` names the slot of those lines and needs no *service*; "
            "without a *line* the call is for all of them, as ``ManagementBinding`` states.",
        ),
        (
            AccessLists.get_bound_list,
            "Lines that hold different lists are no such slot (``set_bound_list``).",
        ),
        (
            AccessLists.set_acl,
            "naming ``ManagementBinding()`` (with the same *line*, where one was given)",
        ),
        (
            ManagementBinding,
            "A read with ``None`` where the lines hold different lists, or some hold one and "
            "others none, raises, naming the lines;",
        ),
        (
            AccessLists.get_acl,
            "Of remote-login lines, a missing list is an open part only where no line of the "
            "binding holds one; where some hold one and others none, the read raises "
            "(``ManagementBinding``).",
        ),
        (
            ServerById,
            "For a server of the other protocol, or of another instance, it follows the same "
            "rules as a name.",
        ),
        (
            ServerById,
            "one the device does not hold raises ``KeyError`` first, on every family",
        ),
        (
            AaaClient.set_server_order,
            "so *names* does not hold it. A ``ServerById`` of a server with *held_in* is refused "
            "per value, naming it.",
        ),
        (
            OperatorLogin,
            "Where the order names protocols and never servers, one of a held server is refused "
            "per value, as a name is.",
        ),
        (
            AaaClient.update_server,
            "The accounting port of an entry without one is not changed, and so that of a TACACS+ "
            "entry never is: the ``ValueError`` of an *acct_port* there is for a number. The other "
            "arguments of the call are written as always.",
        ),
        (
            DeviceLifecycle.factory_reset,
            "The member records the baseline that ``wait_for_boot`` and ``verify_booting`` compare "
            "with, as ``reset`` does.",
        ),
        (
            DeviceLifecycle.upgrade_firmware,
            "The member records the baseline that ``wait_for_boot`` and ``verify_booting`` compare "
            "with, as ``reset`` does.",
        ),
    ],
)
def test_the_review_of_the_records(member: object, sentence: str) -> None:
    assert sentence in _doc(member)
