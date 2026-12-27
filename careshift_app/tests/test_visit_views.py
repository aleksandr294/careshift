from types import SimpleNamespace

import pytest
from django.contrib.auth.models import AnonymousUser
from rest_framework.test import APIRequestFactory, force_authenticate

from user.enums import UserRoleChoices
from user.models import User
from visit.views import VisitViewSet

CAREGIVER_ACTIONS = ("create", "update", "partial_update", "destroy", "enter_duty_results", "cancel")
READ_ACTIONS = ("list", "retrieve", "duty_results")
ALL_ACTIONS = CAREGIVER_ACTIONS + READ_ACTIONS

# HTTP method and detail flag of each action, used to call the real view.
ACTION_ROUTES = {
    "list": ("get", False, {"get": "list"}),
    "create": ("post", False, {"post": "create"}),
    "retrieve": ("get", True, {"get": "retrieve"}),
    "update": ("put", True, {"put": "update"}),
    "partial_update": ("patch", True, {"patch": "partial_update"}),
    "destroy": ("delete", True, {"delete": "destroy"}),
    "enter_duty_results": ("post", True, {"post": "enter_duty_results"}),
    "duty_results": ("get", True, {"get": "duty_results"}),
    "cancel": ("post", True, {"post": "cancel"}),
}


def make_user(role, **extra):
    return User(id=1, email=f"{role}@example.com", role=role, **extra)


PATIENT = make_user(UserRoleChoices.PATIENT)
STAFF_PATIENT = make_user(UserRoleChoices.PATIENT, is_staff=True)
CAREGIVER = make_user(UserRoleChoices.CAREGIVER)
STAFF_CAREGIVER = make_user(UserRoleChoices.CAREGIVER, is_staff=True)
ADMIN = make_user(UserRoleChoices.ADMIN, is_staff=True, is_superuser=True)
UNKNOWN = make_user("nurse", is_staff=True)


def is_allowed(user, action):
    view = VisitViewSet()
    view.action = action
    request = SimpleNamespace(user=user)
    view.request = request
    return all(permission.has_permission(request, view) for permission in view.get_permissions())


@pytest.mark.parametrize("action", CAREGIVER_ACTIONS)
@pytest.mark.parametrize("user", [CAREGIVER, STAFF_CAREGIVER], ids=["caregiver", "staff_caregiver"])
def test_caregiver_may_manage_visits(user, action):
    assert is_allowed(user, action)


@pytest.mark.parametrize("action", CAREGIVER_ACTIONS)
@pytest.mark.parametrize("user", [PATIENT, STAFF_PATIENT], ids=["patient", "staff_patient"])
def test_patient_may_not_manage_visits(user, action):
    assert not is_allowed(user, action)


@pytest.mark.parametrize("action", READ_ACTIONS)
@pytest.mark.parametrize("user", [PATIENT, CAREGIVER], ids=["patient", "caregiver"])
def test_patient_and_caregiver_may_read_visits(user, action):
    assert is_allowed(user, action)


@pytest.mark.parametrize("action", ALL_ACTIONS + ("metadata", None))
@pytest.mark.parametrize("user", [ADMIN, UNKNOWN, AnonymousUser()], ids=["admin", "unknown", "anonymous"])
def test_admin_unknown_and_anonymous_are_denied(user, action):
    assert not is_allowed(user, action)


@pytest.mark.parametrize("action", ALL_ACTIONS)
def test_every_action_has_explicit_permissions(action):
    assert action in VisitViewSet.PERMISSIONS


@pytest.mark.parametrize("action", ALL_ACTIONS)
@pytest.mark.parametrize("user", [ADMIN, UNKNOWN], ids=["admin", "unknown"])
def test_admin_and_unknown_get_403_from_api(user, action):
    method, detail, mapping = ACTION_ROUTES[action]
    request = getattr(APIRequestFactory(), method)("/visits/1/" if detail else "/visits/", {}, format="json")
    force_authenticate(request, user=user)
    kwargs = {"pk": 1} if detail else {}
    response = VisitViewSet.as_view(mapping)(request, **kwargs)
    assert response.status_code == 403


@pytest.mark.parametrize("action", CAREGIVER_ACTIONS)
def test_patient_gets_403_on_caregiver_actions(action):
    method, detail, mapping = ACTION_ROUTES[action]
    request = getattr(APIRequestFactory(), method)("/visits/1/" if detail else "/visits/", {}, format="json")
    force_authenticate(request, user=STAFF_PATIENT)
    kwargs = {"pk": 1} if detail else {}
    response = VisitViewSet.as_view(mapping)(request, **kwargs)
    assert response.status_code == 403


def get_queryset_for(user):
    view = VisitViewSet()
    view.request = SimpleNamespace(user=user)
    return view.get_queryset()


def lookup_filters(queryset):
    return {(child.lhs.target.name, child.rhs) for child in queryset.query.where.children}


@pytest.mark.parametrize("user", [PATIENT, STAFF_PATIENT], ids=["patient", "staff_patient"])
def test_patient_sees_only_own_visits_as_patient(user):
    filters = lookup_filters(get_queryset_for(user))
    assert ("patient", user.pk) in filters
    assert not any(name == "caregiver" for name, _ in filters)


@pytest.mark.parametrize("user", [CAREGIVER, STAFF_CAREGIVER], ids=["caregiver", "staff_caregiver"])
def test_caregiver_sees_only_own_visits_as_caregiver(user):
    filters = lookup_filters(get_queryset_for(user))
    assert ("caregiver", user.pk) in filters
    assert not any(name == "patient" for name, _ in filters)


@pytest.mark.parametrize("user", [ADMIN, UNKNOWN, AnonymousUser()], ids=["admin", "unknown", "anonymous"])
def test_other_users_see_no_visits(user):
    assert get_queryset_for(user).query.is_empty()
