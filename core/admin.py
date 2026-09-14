from django.contrib import admin
from .models import Complaint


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
