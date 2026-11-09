from django.contrib import admin
from .models import Complaint, Feedback


@admin.register(Complaint)
class ComplaintAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "category",
        "status",
        "latitude",
        "longitude",
        "created_at",
    )

    list_editable = ("status",)

    list_filter = ("category", "status")

    search_fields = ("description", "category")

@admin.register(Feedback)
class FeedbackAdmin(admin.ModelAdmin):

    list_display = (
        "name",
        "phone_number",
        "message",
        "created_at",
    )

    search_fields = (
        "name",
        "user__profile__phone_number",
        "message",
    )

    ordering = ("-created_at",)

    @admin.display(description="Phone Number")
    def phone_number(self, obj):

        if obj.user and hasattr(obj.user, "profile"):
            return obj.user.profile.phone_number

        return "—"
