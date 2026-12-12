from django.contrib import admin

from careshift.constants import BASE_FIELDS
from duty.models import Duty, DutyResult


@admin.register(Duty)
class DutyAdmin(admin.ModelAdmin):
    list_display = BASE_FIELDS + ("name", "duration")


@admin.register(DutyResult)
class DutyResultAdmin(admin.ModelAdmin):
    list_display = BASE_FIELDS + ("visit", "duty", "status")
    search_fields = ("visit",)
    list_filter = ("duty", "status")
