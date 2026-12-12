from types import SimpleNamespace

from django.contrib.auth.models import AnonymousUser

from user.permissions import IsPatient, IsStaff


def make_request(user):
    return SimpleNamespace(user=user)


def test_anonymous_is_denied_everywhere():
    request = make_request(AnonymousUser())
    assert not IsStaff().has_permission(request, None)
    assert not IsPatient().has_permission(request, None)


def test_staff_user():
    request = make_request(SimpleNamespace(is_staff=True))
    assert IsStaff().has_permission(request, None)
    assert not IsPatient().has_permission(request, None)


def test_patient_user():
    request = make_request(SimpleNamespace(is_staff=False))
    assert IsPatient().has_permission(request, None)
    assert not IsStaff().has_permission(request, None)
