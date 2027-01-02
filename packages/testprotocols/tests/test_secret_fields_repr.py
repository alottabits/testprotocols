"""Secret fields are left out of ``repr`` (maintainer decision 2026-12-05).

A record that carries a community string or a password on a write must not print it: the
field is declared ``field(repr=False)``. Equality, hashing, field order, defaults and positional
construction are unchanged.
"""

from __future__ import annotations

import dataclasses

from testprotocols.models.cpe_gateway import HeldPppoeCredentials, PppoeCredentials
from testprotocols.models.networking import Secret, SecretForm
from testprotocols.models.router import SnmpAccess, SnmpCommunity
from testprotocols.models.tr069 import AcsClientSwitchKind, AcsConfig

SECRET = "s3cret-value"
OTHER = "other-secret"
CLEAR_SECRET = Secret(SecretForm.CLEAR, SECRET)
CLEAR_OTHER = Secret(SecretForm.CLEAR, OTHER)


def _field(cls: type, name: str) -> dataclasses.Field[object]:
    return next(f for f in dataclasses.fields(cls) if f.name == name)


def _acs(password: Secret | None, cr_password: Secret | None) -> AcsConfig:
    # Positional construction, in the declared field order.
    return AcsConfig(
        AcsClientSwitchKind.ON,
        "https://acs.example.com",
        "cpe",
        password,
        True,
        300,
        "acs",
        cr_password,
    )


def test_secret_fields_are_declared_repr_false() -> None:
    for cls, name in (
        (SnmpCommunity, "name"),
        (PppoeCredentials, "password"),
        (HeldPppoeCredentials, "password"),
        (AcsConfig, "password"),
        (AcsConfig, "connection_request_password"),
    ):
        f = _field(cls, name)
        assert f.repr is False, (cls.__name__, name)
        assert f.compare is True and f.hash is None, (cls.__name__, name)
        assert f.default is dataclasses.MISSING, (cls.__name__, name)
        assert f.default_factory is dataclasses.MISSING, (cls.__name__, name)


def test_field_order_unchanged() -> None:
    assert [f.name for f in dataclasses.fields(SnmpCommunity)] == [
        "name",
        "access",
        "allowed_sources",
        "enabled",
        "view",
        "sources_cover",
    ]
    for credentials in (PppoeCredentials, HeldPppoeCredentials):
        assert [f.name for f in dataclasses.fields(credentials)] == [
            "username",
            "password",
            "service_name",
        ]
    assert [f.name for f in dataclasses.fields(AcsConfig)] == [
        "enabled",
        "url",
        "username",
        "password",
        "periodic_inform_enabled",
        "periodic_inform_interval_s",
        "connection_request_username",
        "connection_request_password",
    ]


def test_snmp_community_repr_equality_hash() -> None:
    a = SnmpCommunity(CLEAR_SECRET, SnmpAccess.READ_ONLY)
    b = SnmpCommunity(CLEAR_OTHER, SnmpAccess.READ_ONLY)
    assert SECRET not in repr(a) and "access=" in repr(a)
    assert a != b
    assert a == SnmpCommunity(CLEAR_SECRET, SnmpAccess.READ_ONLY, ())
    assert hash(a) == hash(SnmpCommunity(CLEAR_SECRET, SnmpAccess.READ_ONLY))
    assert a.name == CLEAR_SECRET


def test_pppoe_credentials_repr_equality_hash() -> None:
    a = PppoeCredentials("user", CLEAR_SECRET)
    b = PppoeCredentials("user", CLEAR_OTHER)
    assert SECRET not in repr(a) and "username='user'" in repr(a)
    assert a != b
    assert a == PppoeCredentials("user", CLEAR_SECRET, None)
    assert hash(a) == hash(PppoeCredentials("user", CLEAR_SECRET))
    assert a.password == CLEAR_SECRET


def test_held_pppoe_credentials_repr_equality_hash() -> None:
    a = HeldPppoeCredentials("user", CLEAR_SECRET, service_name=None)
    assert SECRET not in repr(a) and "username='user'" in repr(a)
    assert a != HeldPppoeCredentials("user", CLEAR_OTHER, service_name=None)
    assert a == HeldPppoeCredentials("user", CLEAR_SECRET, service_name=None)
    assert hash(a) == hash(HeldPppoeCredentials("user", CLEAR_SECRET, service_name=None))
    assert a.password == CLEAR_SECRET


def test_acs_config_repr_equality_hash() -> None:
    a = _acs(CLEAR_SECRET, CLEAR_OTHER)
    assert SECRET not in repr(a) and OTHER not in repr(a)
    assert "connection_request_username='acs'" in repr(a)
    assert a != _acs(CLEAR_OTHER, CLEAR_OTHER)
    assert a != _acs(CLEAR_SECRET, CLEAR_SECRET)
    assert a == _acs(CLEAR_SECRET, CLEAR_OTHER)
    assert hash(a) == hash(_acs(CLEAR_SECRET, CLEAR_OTHER))
    assert (a.password, a.connection_request_password) == (CLEAR_SECRET, CLEAR_OTHER)
