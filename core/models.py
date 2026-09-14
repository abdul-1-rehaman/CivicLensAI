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