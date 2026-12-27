from contextlib import nullcontext
from datetime import timedelta
from types import SimpleNamespace
from unittest import mock

import pytest
from django.utils import timezone
from rest_framework import serializers

from visit import serializers as visit_serializers
from visit.serializers import CreateUpdateVisitSerializer
from visit.views import VisitViewSet


def make_duty(minutes):
    return SimpleNamespace(duration=timedelta(minutes=minutes))


def make_visit(start, duties):
    queryset = mock.MagicMock()
    queryset.__iter__.side_effect = lambda: iter(duties)
    duties_manager = mock.MagicMock()
    duties_manager.all.return_value = queryset
    return SimpleNamespace(start_date_time=start, duties=duties_manager, save=mock.MagicMock())


@pytest.fixture
def no_db():
    with (
        mock.patch.object(visit_serializers.transaction, "atomic", return_value=nullcontext()),
        mock.patch.object(serializers.ModelSerializer, "update", side_effect=lambda instance, data: instance),
    ):
        yield


def test_update_replaces_only_the_link_and_keeps_catalogue(no_db):
    visit = make_visit(timezone.now(), [make_duty(10)])
    new_duties = [make_duty(5), make_duty(15)]

    CreateUpdateVisitSerializer().update(visit, {"duties": new_duties, "description": "new"})

    visit.duties.all.return_value.delete.assert_not_called()
    assert not any(call[0].endswith("delete") for call in visit.duties.mock_calls)
    visit.duties.set.assert_called_once_with(new_duties)


def test_update_returns_instance(no_db):
    visit = make_visit(timezone.now(), [make_duty(10)])

    result = CreateUpdateVisitSerializer().update(visit, {"duties": [make_duty(5)]})

    assert result is visit


def test_partial_update_without_duties_keeps_link(no_db):
    visit = make_visit(timezone.now(), [make_duty(10)])

    result = CreateUpdateVisitSerializer().update(visit, {"description": "only description"})

    assert result is visit
    visit.duties.set.assert_not_called()
    assert not any(call[0].endswith("delete") for call in visit.duties.mock_calls)


def make_partial_serializer(visit):
    return CreateUpdateVisitSerializer(visit, partial=True, context={"extra_data": {"user": "caregiver"}})


def test_partial_validate_description_only_uses_current_values():
    start = timezone.now()
    visit = make_visit(start, [make_duty(10), make_duty(20)])

    attrs = make_partial_serializer(visit).validate({"description": "x"})

    assert attrs["end_date_time"] == start + timedelta(minutes=30)
    assert "duties" not in attrs
    assert "start_date_time" not in attrs


def test_partial_validate_start_only_uses_current_duties():
    visit = make_visit(timezone.now(), [make_duty(10)])
    new_start = timezone.now() + timedelta(days=1)

    attrs = make_partial_serializer(visit).validate({"start_date_time": new_start})

    assert attrs["end_date_time"] == new_start + timedelta(minutes=10)


def test_partial_validate_duties_only_uses_current_start():
    start = timezone.now()
    visit = make_visit(start, [make_duty(10)])

    attrs = make_partial_serializer(visit).validate({"duties": [make_duty(45)]})

    assert attrs["end_date_time"] == start + timedelta(minutes=45)


@pytest.mark.parametrize("action", ["update", "partial_update"])
def test_put_and_patch_use_write_serializer(action):
    view = VisitViewSet()
    view.action = action
    assert view.get_serializer_class() is CreateUpdateVisitSerializer
