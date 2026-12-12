from django.contrib import admin

from careshift.constants import BASE_FIELDS
from user.models import User


@admin.register(User)
class DutyAdmin(admin.ModelAdmin):
    list_display = BASE_FIELDS + ("email", "full_name", "role")
