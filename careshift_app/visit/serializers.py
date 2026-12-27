from django.db import transaction
from django.utils import timezone
from rest_framework import serializers
from rest_framework.relations import PrimaryKeyRelatedField

from duty.enums import DutyResultStatusChoices
from duty.models import Duty, DutyResult
from duty.serializers import DutySerializer
from user.enums import UserRoleChoices
from user.serializers import UserSerializer
from visit import constants
from visit.constants import MAX_DUTIES, RESULTS_OPEN_STATUSES
from visit.models import Visit
from visit.utils import change_status, status_after_results


class CreateUpdateVisitSerializer(serializers.ModelSerializer):
    class Meta:
        fields = ("patient", "duties", "start_date_time", "description")
        model = Visit

    def validate_start_date_time(self, value):
        if value < timezone.now():
            raise serializers.ValidationError(constants.ERROR_START_DATETIME)
        return value

    def validate_duties(self, value):
        if len(value) > MAX_DUTIES:
            raise serializers.ValidationError(constants.ERROR_DUTY_COUNT)
        return value

    def validate_patient(self, value):
        if value.role != UserRoleChoices.PATIENT:
            raise serializers.ValidationError(constants.ERROR_PATIENT)
        return value

    def validate(self, attrs):
        if self.instance is not None:
            end_date_time = attrs.get("start_date_time", self.instance.start_date_time)
            duties = attrs.get("duties", self.instance.duties.all())
        else:
            end_date_time = attrs["start_date_time"]
            duties = attrs["duties"]

        for duty in duties:
            end_date_time += duty.duration

        attrs["end_date_time"] = end_date_time
        attrs["caregiver"] = self.context["extra_data"]["user"]

        return attrs

    def create(self, validated_data):
        with transaction.atomic():
            instance = super().create(validated_data)
            number = str(instance.pk).zfill(4)
            instance.number = number
            instance.save()
            return instance

    def update(self, instance, validated_data):
        duties = validated_data.pop("duties", None)

        with transaction.atomic():
            instance = super().update(instance, validated_data)

            if duties is not None:
                instance.duties.set(duties)

        return instance


class VisitSerializer(serializers.ModelSerializer):
    patient = UserSerializer()
    caregiver = UserSerializer()
    duties = DutySerializer(many=True)

    class Meta:
        fields = (
            "id",
            "patient",
            "caregiver",
            "duties",
            "start_date_time",
            "end_date_time",
            "description",
        )
        model = Visit


class VisitStatusSerializer(serializers.ModelSerializer):
    class Meta:
        fields = ("id", "status")
        model = Visit


class EnterDutyResultListSerializer(serializers.ListSerializer):

    def validate(self, data):
        visit = self.context["extra_data"]["visit"]

        duty_ids_from_request = [item["duty_id"].id for item in data]
        duty_ids_from_visit = set(visit.duties.values_list("id", flat=True))

        missing = set(duty_ids_from_request) - duty_ids_from_visit
        if missing:
            raise serializers.ValidationError({"id": constants.DUTIES_NOT_FOUND.format(missing)})

        if len(duty_ids_from_request) != len(set(duty_ids_from_request)):
            raise serializers.ValidationError(constants.DUPLICATE_DUTIES)

        return data

    def create(self, validated_data):
        """Store one active result per duty: update the existing result, create one only if there is none."""
        visit = self.context["extra_data"]["visit"]
        results = []

        for item in validated_data:
            duty, result_status = item["duty_id"], item["status"]
            existing = DutyResult.objects.filter(visit=visit, duty=duty, archived_stamp__isnull=True)

            if existing.update(status=result_status):
                results.append(existing.order_by("id").first())
            else:
                results.append(DutyResult.objects.create(visit=visit, duty=duty, status=result_status))

        return results

    def save(self, **kwargs):
        with transaction.atomic():
            visit = Visit.objects.select_for_update().get(pk=self.context["extra_data"]["visit"].pk)
            if visit.status not in RESULTS_OPEN_STATUSES:
                raise serializers.ValidationError(constants.RESULTS_CLOSED.format(visit.status))
            self.context["extra_data"]["visit"] = visit

            instances = super().save(**kwargs)

            done_duty_ids = visit.duty_results.filter(
                archived_stamp__isnull=True, status=DutyResultStatusChoices.DONE
            ).values_list("duty_id", flat=True)
            duty_ids = visit.duties.values_list("id", flat=True)

            change_status(visit, status_after_results(duty_ids, done_duty_ids))
            visit.save(update_fields=["status", "updated_at"])

            return instances


class EnterDutyResultSerializer(serializers.Serializer):
    duty_id = PrimaryKeyRelatedField(queryset=Duty.objects.all())
    status = serializers.ChoiceField(choices=DutyResultStatusChoices.choices)

    class Meta:
        list_serializer_class = EnterDutyResultListSerializer


class DutyResults(serializers.ModelSerializer):
    duty = DutySerializer()
    status = serializers.CharField()

    class Meta:
        model = DutyResult
        fields = ("id", "duty", "status")
