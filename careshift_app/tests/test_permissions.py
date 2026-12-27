from types import SimpleNamespace

import pytest
from django.contrib.auth.models import AnonymousUser

from user.enums import UserRoleChoices
from user.models import User
from user.permissions import IsCaregiver, IsPatient


def make_request(user):
    return SimpleNamespace(user=user)


def test_anonymous_is_denied_everywhere():
    request = make_request(AnonymousUser())
    assert not IsCaregiver().has_permission(request, None)
    assert not IsPatient().has_permission(request, None)


def test_missing_user_is_denied():
    request = make_request(None)
    assert not IsCaregiver().has_permission(request, None)
    assert not IsPatient().has_permission(request, None)


@pytest.mark.parametrize("is_staff", [True, False])
def test_patient_role(is_staff):
    request = make_request(User(role=UserRoleChoices.PATIENT, is_staff=is_staff))
    assert IsPatient().has_permission(request, None)
    assert not IsCaregiver().has_permission(request, None)


@pytest.mark.parametrize("is_staff", [True, False])
def test_caregiver_role(is_staff):
    request = make_request(User(role=UserRoleChoices.CAREGIVER, is_staff=is_staff))
    assert IsCaregiver().has_permission(request, None)
    assert not IsPatient().has_permission(request, None)


def test_admin_role_has_no_api_role():
    request = make_request(User(role=UserRoleChoices.ADMIN, is_staff=True, is_superuser=True))
    assert not IsCaregiver().has_permission(request, None)
    assert not IsPatient().has_permission(request, None)


@pytest.mark.parametrize("role", ["", "nurse", None])
def test_unknown_role_is_denied(role):
    request = make_request(User(role=role))
    assert not IsCaregiver().has_permission(request, None)
    assert not IsPatient().has_permission(request, None)
