from django.conf import settings
from django.db import models
from django.contrib.auth.models import User

class Complaint(models.Model):

    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="complaints"
    )

    image = models.ImageField(
        upload_to="complaints/",
        blank=True,
        null=True
    )

    description = models.TextField()

    latitude = models.FloatField()

    longitude = models.FloatField()

    category = models.CharField(max_length=100)

    department = models.ForeignKey(
    "Department",
    on_delete=models.SET_NULL,
    null=True,
    blank=True,
    related_name="complaints",
)

    status = models.CharField(
    max_length=50,
    choices=[
        ("Submitted", "Submitted"),
        ("Under Review", "Under Review"),
        ("In Progress", "In Progress"),
        ("Resolved", "Resolved"),
    ],
    default="Submitted"
)

    acknowledgement_id = models.CharField(
        max_length=30,
        unique=False,
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.category} - {self.status}"

class UserProfile(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="profile"
    )

    phone_number = models.CharField(
        max_length=15,
        unique=True
    )

    phone_verified = models.BooleanField(
        default=False
    )

    def __str__(self):
        return self.phone_number


class PhoneOTP(models.Model):
    phone_number = models.CharField(
        max_length=15,
        unique=True
    )

    name = models.CharField(
        max_length=150
    )

    username = models.CharField(
    max_length=30,
    null=True,
    blank=True
    )

    password_hash = models.CharField(
        max_length=128
    )

    otp_hash = models.CharField(
        max_length=128
    )

    created_at = models.DateTimeField(
        auto_now=True
    )

    expires_at = models.DateTimeField()

    attempts = models.PositiveIntegerField(
        default=0
    )

    def __str__(self):
        return self.phone_number


class Feedback(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        null=True,
        blank=True
    )
    name = models.CharField(max_length=100)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} - Feedback"


class Department(models.Model):
    name = models.CharField(max_length=100, unique=True)

    description = models.TextField(blank=True)

    # Categories this department is responsible for
    categories = models.JSONField(default=list, blank=True)

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

class Notification(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    complaint = models.ForeignKey(
        "core.Complaint",
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    title = models.CharField(max_length=150)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.title} - {self.user}"
