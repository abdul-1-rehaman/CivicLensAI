from django.shortcuts import render, redirect
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.hashers import make_password, check_password
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.utils import timezone
from datetime import timedelta
import random
import requests
from django.conf import settings
from django.http import JsonResponse

from .models import Complaint, UserProfile, PhoneOTP


def home(request):
    return render(request, 'core/home.html')


@login_required(login_url="login")
def report_issue(request):

    if request.method == "POST":

        # get form data
        image = request.FILES.get("image")
        description = request.POST.get("description")
        latitude = request.POST.get("latitude")
        longitude = request.POST.get("longitude")

        # location check
        if not latitude or not longitude:
            return render(
                request,
                "core/report.html",
                {"error": "Please select your location before submitting the complaint."}
            )

        # acknowledgement ID
        acknowledgement_id = f"CL-2026-{Complaint.objects.count() + 1:06d}"

        # create complaint
        complaint = Complaint.objects.create(
            user=request.user,
            image=image,
            description=description,
            latitude=latitude,
            longitude=longitude,
            category="Unclassified",
            status="Submitted",
            acknowledgement_id=acknowledgement_id
        )

        # show acknowledgement
        return render(
            request,
            "core/acknowledgement.html",
            {"complaint": complaint}
        )

    # GET request → show report page
    return render(request, "core/report.html")

def track_complaint(request):

    acknowledgement_id = request.GET.get("acknowledgement_id")

    if not acknowledgement_id:
        return render(request, "core/track.html")

    try:
        complaint = Complaint.objects.get(
            acknowledgement_id=acknowledgement_id
        )
    except Complaint.DoesNotExist:
        return render(
            request,
            "core/track.html",
            {"error": "Complaint not found. Please check your acknowledgement ID."}
        )

    return render(
        request,
        "core/track.html",
        {"complaint": complaint}
    )

@login_required(login_url="login")
def complaint_detail(request, complaint_id):

    try:
        complaint = Complaint.objects.get(
            id=complaint_id,
            user=request.user
        )

    except Complaint.DoesNotExist:
        return redirect("my_complaints")

    return render(
        request,
        "core/complaint_detail.html",
        {
            "complaint": complaint
        }
    )

@login_required(login_url="login")
def account_settings(request):

    return render(
        request,
        "core/account_settings.html"
    )

def signup(request):

    if request.method == "POST":

        name = request.POST.get("name", "").strip()
        phone = request.POST.get("phone", "").strip()
        password = request.POST.get("password", "")
        confirm_password = request.POST.get("confirm_password", "")
        msg91_token = request.POST.get("msg91_token", "").strip()

        # -----------------------------
        # BASIC VALIDATION
        # -----------------------------

        if not name:
            return render(
                request,
                "core/signup.html",
                {"error": "Please enter your full name."}
            )

        if not phone:
            return render(
                request,
                "core/signup.html",
                {"error": "Please enter your phone number."}
            )

        phone = phone.replace(" ", "").replace("-", "")

        if phone.startswith("+91"):
            phone = phone[3:]

        if not phone.isdigit() or len(phone) != 10:
            return render(
                request,
                "core/signup.html",
                {"error": "Please enter a valid 10-digit phone number."}
            )

        phone = "+91" + phone

        if UserProfile.objects.filter(phone_number=phone).exists():
            return render(
                request,
                "core/signup.html",
                {"error": "This phone number is already registered."}
            )

        if password != confirm_password:
            return render(
                request,
                "core/signup.html",
                {"error": "Passwords do not match."}
            )

        try:
            validate_password(password)
        except ValidationError as e:
            return render(
                request,
                "core/signup.html",
                {"error": e.messages[0]}
            )

        # -----------------------------
        # MSG91 TOKEN CHECK
        # -----------------------------

        if not msg91_token:
            return render(
                request,
                "core/signup.html",
                {
                    "error": "Please verify your phone number before creating the account."
                }
            )

        try:

            response = requests.post(
                "https://control.msg91.com/api/v5/widget/verifyAccessToken",
                data={
                    "authkey": settings.MSG91_AUTH_KEY,
                    "access-token": msg91_token,
                },
                timeout=10
            )

            msg91_data = response.json()

            print(
                "MSG91 change-phone verification:",
                msg91_data
            )

            print("MSG91 STATUS:", response.status_code)
            print("MSG91 RESPONSE:", msg91_data)
            print("NEW PHONE:", new_phone)
            print("CURRENT USER:", request.user.username)

        except requests.RequestException:

            return render(
                request,
                "core/change_phone.html",
                {
                    "error":
                    "Unable to verify your phone number right now. Please try again."
                }
            )

        # -----------------------------
        # CHECK MSG91 RESPONSE
        # -----------------------------

        if response.status_code != 200:
            return render(
                request,
                "core/signup.html",
                {
                    "error": "Phone verification failed. Please request a new OTP."
                }
            )

        # -----------------------------
        # CREATE DJANGO ACCOUNT
        # -----------------------------

        password_hash = make_password(password)

        user = User.objects.create_user(
            username=phone,
            password=None
        )

        user.first_name = name
        user.password = password_hash
        user.save()

        UserProfile.objects.create(
            user=user,
            phone_number=phone,
            phone_verified=True
        )

        return redirect("login")

    return render(request, "core/signup.html")

def verify_otp(request):

    phone = request.session.get("otp_phone")

    if not phone:
        return redirect("signup")

    try:
        otp_record = PhoneOTP.objects.get(
            phone_number=phone
        )
    except PhoneOTP.DoesNotExist:
        return redirect("signup")

    if request.method == "POST":

        entered_otp = request.POST.get("otp", "").strip()

        # Maximum 5 attempts
        if otp_record.attempts >= 5:
            return render(
                request,
                "core/verify_otp.html",
                {
                    "error": "Too many incorrect attempts. Please request a new OTP.",
                    "phone": phone,
                }
            )

        # Check expiry
        if timezone.now() > otp_record.expires_at:
            return render(
                request,
                "core/verify_otp.html",
                {
                    "error": "OTP has expired. Please request a new OTP.",
                    "phone": phone,
                }
            )

        # Check OTP
        if not check_password(
            entered_otp,
            otp_record.otp_hash
        ):

            otp_record.attempts += 1
            otp_record.save()

            return render(
                request,
                "core/verify_otp.html",
                {
                    "error": "Invalid OTP. Please try again.",
                    "phone": phone,
                }
            )

        # OTP correct → create account
        user = User.objects.create_user(
            username=phone,
            password=None
        )

        user.first_name = otp_record.name
        user.password = otp_record.password_hash
        user.save()

        # Create profile
        UserProfile.objects.create(
            user=user,
            phone_number=phone,
            phone_verified=True
        )

        # Delete OTP record
        otp_record.delete()

        # Remove session data
        request.session.pop("otp_phone", None)

        return redirect("login")

    return render(
        request,
        "core/verify_otp.html",
        {"phone": phone}
    )

def resend_otp(request):

    if request.method != "POST":
        return redirect("signup")

    phone = request.session.get("otp_phone")

    if not phone:
        return redirect("signup")

    try:
        otp_record = PhoneOTP.objects.get(
            phone_number=phone
        )
    except PhoneOTP.DoesNotExist:
        return redirect("signup")

    # Generate new OTP
    otp = str(random.randint(100000, 999999))

    # Hash new OTP
    otp_hash = make_password(otp)

    # Reset expiry and attempts
    otp_record.otp_hash = otp_hash
    otp_record.expires_at = timezone.now() + timedelta(minutes=5)
    otp_record.attempts = 0
    otp_record.save()

    # DEVELOPMENT ONLY
    print("")
    print("===================================")
    print("       CIVICLENS AI NEW OTP")
    print("===================================")
    print(f"Phone : {phone}")
    print(f"OTP   : {otp}")
    print("Expires in 5 minutes")
    print("===================================")
    print("")

    return redirect("verify_otp")

def user_login(request):

    if request.user.is_authenticated:
        return redirect("home")

    if request.method == "POST":

        phone = request.POST.get("phone", "").strip()
        password = request.POST.get("password", "")

        # Clean phone number
        phone = phone.replace(" ", "").replace("-", "")

        if phone.startswith("+91"):
            phone = phone[3:]

        # Validate phone
        if not phone.isdigit() or len(phone) != 10:
            return render(
                request,
                "core/login.html",
                {
                    "error": "Please enter a valid 10-digit phone number.",
                    "phone": request.POST.get("phone", ""),
                }
            )

        phone = "+91" + phone

        # Find registered phone
        try:
            profile = UserProfile.objects.get(
                phone_number=phone
            )
        except UserProfile.DoesNotExist:
            return render(
                request,
                "core/login.html",
                {
                    "error": "No account found with this phone number.",
                    "phone": request.POST.get("phone", ""),
                }
            )

        # Check phone verification
        if not profile.phone_verified:
            return render(
                request,
                "core/login.html",
                {
                    "error": "Please verify your phone number first.",
                    "phone": request.POST.get("phone", ""),
                }
            )

        # Authenticate user
        user = authenticate(
            request,
            username=profile.user.username,
            password=password
        )

        if user is None:
            return render(
                request,
                "core/login.html",
                {
                    "error": "Incorrect password. Please try again.",
                    "phone": request.POST.get("phone", ""),
                }
            )

        # Login
        login(request, user)

        return redirect("home")

    return render(request, "core/login.html")

def user_logout(request):

    logout(request)

    return redirect("home")

@login_required(login_url="login")
def change_name(request):

    if request.method == "POST":

        new_name = request.POST.get("name", "").strip()

        if not new_name:
            return render(
                request,
                "core/change_name.html",
                {
                    "error": "Please enter your name."
                }
            )

        if len(new_name) < 2:
            return render(
                request,
                "core/change_name.html",
                {
                    "error": "Name must contain at least 2 characters."
                }
            )

        request.user.first_name = new_name
        request.user.save()

        return redirect("home")

    return render(
        request,
        "core/change_name.html"
    )

@login_required(login_url="login")
def change_phone(request):

    if request.method == "POST":

        print("========== CHANGE PHONE POST RECEIVED ==========")

        new_phone = request.POST.get("phone", "").strip()
        msg91_token = request.POST.get("msg91_token", "").strip()

        print("FORM PHONE:", new_phone)
        print("MSG91 TOKEN RECEIVED:", bool(msg91_token))

        # Normalize phone number
        new_phone = (
            new_phone
            .replace(" ", "")
            .replace("-", "")
        )

        if new_phone.startswith("+91"):
            new_phone = new_phone[3:]

        # Validate phone number
        if not new_phone.isdigit() or len(new_phone) != 10:

            return render(
                request,
                "core/change_phone.html",
                {
                    "error": "Please enter a valid 10-digit phone number."
                }
            )

        new_phone = "+91" + new_phone
        print("NORMALIZED NEW PHONE:", new_phone)

        # Check duplicate number
        print("CHECKING WHETHER NUMBER ALREADY EXISTS...")
        if UserProfile.objects.filter(
            phone_number=new_phone
        ).exclude(
            user=request.user
        ).exists():

            return render(
                request,
                "core/change_phone.html",
                {
                    "error": "This phone number is already registered."
                }
            )

        # OTP verification required
        if not msg91_token:

            return render(
                request,
                "core/change_phone.html",
                {
                    "error": "Please verify your new phone number with OTP."
                }
            )
        print("STARTING MSG91 TOKEN VERIFICATION...")

        # Verify MSG91 access token
        try:

            response = requests.post(
                "https://control.msg91.com/api/v5/widget/verifyAccessToken",
                data={
                    "authkey": settings.MSG91_AUTH_KEY,
                    "access-token": msg91_token,
                },
                timeout=10
            )

            msg91_data = response.json()

            print("MSG91 STATUS:", response.status_code)
            print("MSG91 RESPONSE:", msg91_data)

        except requests.RequestException as error:

            print("MSG91 REQUEST ERROR:", error)

            return render(
                request,
                "core/change_phone.html",
                {
                    "error":
                    "Unable to verify your phone number right now. Please try again."
                }
            )

        # MSG91 verification failed
        if response.status_code != 200:

            print("MSG91 TOKEN VERIFICATION FAILED")

            return render(
                request,
                "core/change_phone.html",
                {
                    "error":
                    "Phone verification failed. Please request a new OTP."
                }
            )

        # Get UserProfile directly
        try:

            profile = UserProfile.objects.get(
                user=request.user
            )

        except UserProfile.DoesNotExist:

            return render(
                request,
                "core/change_phone.html",
                {
                    "error":
                    "User profile could not be found."
                }
            )

        print("OLD USERNAME:", request.user.username)
        print("OLD PROFILE PHONE:", profile.phone_number)
        print("NEW PHONE:", new_phone)

        # Update Django login username
        request.user.username = new_phone
        request.user.save(
            update_fields=["username"]
        )

        # Update UserProfile
        profile.phone_number = new_phone
        profile.phone_verified = True
        profile.save(
            update_fields=[
                "phone_number",
                "phone_verified"
            ]
        )

        print("========== PHONE NUMBER UPDATED ==========")
        print("NEW USERNAME:", request.user.username)
        print("NEW PROFILE PHONE:", profile.phone_number)

        return redirect("/?phone_changed=1")

    return render(
        request,
        "core/change_phone.html"
    )

@login_required(login_url="login")
def check_phone_available(request):

    if request.method != "POST":
        return JsonResponse(
            {"available": False},
            status=405
        )

    phone = request.POST.get("phone", "").strip()

    phone = (
        phone
        .replace(" ", "")
        .replace("-", "")
    )

    if phone.startswith("+91"):
        phone = phone[3:]

    if not phone.isdigit() or len(phone) != 10:
        return JsonResponse({
            "available": False,
            "error": "Please enter a valid 10-digit mobile number."
        })

    phone = "+91" + phone

    exists = UserProfile.objects.filter(
        phone_number=phone
    ).exclude(
        user=request.user
    ).exists()

    if exists:
        return JsonResponse({
            "available": False,
            "error": "This phone number is already registered."
        })

    return JsonResponse({
        "available": True
    })

@login_required(login_url="login")
def change_password(request):

    if request.method == "POST":

        current_password = request.POST.get("current_password", "")
        new_password = request.POST.get("new_password", "")
        confirm_password = request.POST.get("confirm_password", "")

        # Check current password
        if not request.user.check_password(current_password):
            return render(
                request,
                "core/change_password.html",
                {"error": "Current password is incorrect."}
            )

        # Check new password confirmation
        if new_password != confirm_password:
            return render(
                request,
                "core/change_password.html",
                {"error": "New passwords do not match."}
            )

        # Prevent same password
        if current_password == new_password:
            return render(
                request,
                "core/change_password.html",
                {"error": "New password must be different from your current password."}
            )

        # Minimum length
        if len(new_password) < 8:
            return render(
                request,
                "core/change_password.html",
                {"error": "Password must contain at least 8 characters."}
            )

        request.user.set_password(new_password)
        request.user.save()

        return redirect("/login/?password_changed=1")

    return render(
        request,
        "core/change_password.html"
    )

@login_required(login_url="login")
def my_complaints(request):

    complaints = Complaint.objects.filter(
        user=request.user
    ).order_by("-created_at")

    return render(
        request,
        "core/my_complaints.html",
        {
            "complaints": complaints
        }
    )

def admin_login(request):

    if request.method == "POST":

        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None and user.is_staff:

            login(request, user)

            return redirect("admin_dashboard")

        return render(
            request,
            "core/login.html",
            {
                "error": "Invalid admin username or password."
            }
        )

    return redirect("login")

@login_required(login_url="login")
def admin_dashboard(request):

    if not request.user.is_staff:
        return redirect("home")

    complaints = Complaint.objects.all().order_by("-created_at")
    submitted_count = complaints.filter(status="Submitted").count()
    in_progress_count = complaints.filter(status="In Progress").count()
    resolved_count = complaints.filter(status="Resolved").count()

    return render(
        request,
        "core/admin_dashboard.html",
        {
            "complaints": complaints,
            "submitted_count": submitted_count,
            "in_progress_count": in_progress_count,
            "resolved_count": resolved_count,
        }
    )

@login_required(login_url="login")
def admin_complaint_detail(request, complaint_id):

    if not request.user.is_staff:
        return redirect("home")

    try:
        complaint = Complaint.objects.get(id=complaint_id)
    except Complaint.DoesNotExist:
        return redirect("admin_dashboard")

    return render(
        request,
        "core/admin_complaint_detail.html",
        {
            "complaint": complaint
        }
    )

@login_required(login_url="login")
def admin_update_status(request, complaint_id):

    if not request.user.is_staff:
        return redirect("home")

    if request.method == "POST":

        complaint = Complaint.objects.get(
            id=complaint_id
        )

        new_status = request.POST.get("status")

        valid_statuses = [
            "Submitted",
            "Under Review",
            "In Progress",
            "Resolved",
        ]

        if new_status in valid_statuses:

            complaint.status = new_status
            complaint.save()

    return redirect("admin_dashboard")