from django.shortcuts import render, redirect

from django.contrib.auth.models import User

from django.contrib.auth import authenticate, login, logout

from django.contrib import messages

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

from .models import UserProfile

from .models import Complaint, UserProfile, PhoneOTP, Feedback, Department, Notification

from django.db.models import Count, Q

from django.db.models.functions import TruncMonth

from .models import Department

from django.contrib import messages

from django.shortcuts import get_object_or_404

from django.views.decorators.http import require_POST







def home(request):
    unread_notifications_count = 0

    if request.user.is_authenticated:
        unread_notifications_count = Notification.objects.filter(
            user=request.user,
            is_read=False,
        ).count()

    return render(
        request,
        'core/home.html',
        {
            'unread_notifications_count': unread_notifications_count,
        }
    )






@login_required(login_url="login")


@login_required(login_url="login")
def report_issue(request):

    category = request.GET.get("category", "")

    if request.method == "POST":

        image = request.FILES.get("image")
        description = request.POST.get("description", "").strip()

        # Check image
        if not image:
            return render(
                request,
                "core/report.html",
                {"error": "Please upload an issue image."}
            )

        # Check description
        if not description:
            return render(
                request,
                "core/report.html",
                {"error": "Please provide a description of the issue."}
            )

        # Check location
        latitude = request.POST.get("latitude")
        longitude = request.POST.get("longitude")

        if not latitude or not longitude:
            return render(
                request,
                "core/report.html",
                {
                    "error": "Please select your location before submitting the complaint."
                }
            )

        # =====================================
        # VERIFY IMAGE USING AI BEFORE SAVING
        # =====================================

        try:
            image_bytes = image.read()
            image.seek(0)

            ai_response = requests.post(
                "http://127.0.0.1:5001/predict",
                files={
                    "image": (
                        image.name,
                        image_bytes,
                        image.content_type
                    )
                },
                timeout=60
            )

            ai_response.raise_for_status()
            ai_result = ai_response.json()

            # Block non-civic images
            if ai_result.get("rejected") is True:
                return render(
                    request,
                    "core/report.html",
                    {
                        "error": (
                            "Complaint rejected: The uploaded image "
                            "does not appear to show a civic issue. "
                            "Please upload a relevant image."
                        ),
                        "selected_category": ""
                    }
                )

            # Only accept a successful civic prediction
            if ai_result.get("success") is not True:
                return render(
                    request,
                    "core/report.html",
                    {
                        "error": (
                            "Unable to verify the image. "
                            "Please upload another image and try again."
                        ),
                        "selected_category": ""
                    }
                )

        except (requests.RequestException, ValueError):
            return render(
                request,
                "core/report.html",
                {
                    "error": (
                        "AI verification is currently unavailable. "
                        "Your complaint has not been submitted. "
                        "Please try again."
                    )
                }
            )

        # =====================================
        # GET USER-SELECTED CATEGORY
        # =====================================

        complaint_category = request.POST.get(
            "category", ""
        ).strip()

        if not complaint_category or complaint_category == "Not_Civic_Issue":
            return render(
                request,
                "core/report.html",
                {
                    "error": "Please select a valid civic issue category.",
                    "selected_category": ""
                }
            )

        # =====================================
        # DEPARTMENT ASSIGNMENT
        # =====================================

        def normalize_category(value):
            return " ".join(
                str(value)
                .casefold()
                .replace("_", " ")
                .replace("&", " and ")
                .split()
            )

        normalized_category = normalize_category(
            complaint_category
        )

        assigned_department = None

        active_departments = Department.objects.filter(
            is_active=True
        ).order_by("name")

        for department in active_departments:
            department_categories = department.categories or []

            if any(
                normalize_category(item) == normalized_category
                for item in department_categories
            ):
                assigned_department = department
                break

        # =====================================
        # CREATE COMPLAINT ONLY AFTER AI CHECK
        # =====================================

        acknowledgement_id = (
            f"CL-2026-{Complaint.objects.count() + 1:06d}"
        )

        complaint = Complaint.objects.create(
            user=request.user,
            image=image,
            description=description,
            latitude=latitude,
            longitude=longitude,
            category=complaint_category,
            department=assigned_department,
            status="Submitted",
            acknowledgement_id=acknowledgement_id
        )

        return render(
            request,
            "core/acknowledgement.html",
            {"complaint": complaint}
        )

    return render(
        request,
        "core/report.html",
        {"selected_category": category}
    )


@login_required(login_url="login")
@require_POST
def predict_complaint_category(request):

    image = request.FILES.get("image")

    if not image:
        return JsonResponse({
            "success": False,
            "error": "Please upload an image."
        }, status=400)

    try:
        response = requests.post(
            "http://127.0.0.1:5001/predict",
            files={
                "image": (
                    image.name,
                    image.file,
                    image.content_type
                )
            },
            timeout=60
        )

        response.raise_for_status()
        return JsonResponse(response.json())

    except requests.RequestException as error:
        return JsonResponse({
            "success": False,
            "error": "AI service is unavailable. Please try again."
        }, status=503)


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

def edit_complaint(request, complaint_id):



    try:

        complaint = Complaint.objects.get(

            id=complaint_id,

            user=request.user

        )

    except Complaint.DoesNotExist:

        return redirect("my_complaints")



    if request.method == "POST":



        complaint.category = request.POST.get("category", "").strip()

        complaint.description = request.POST.get("description", "").strip()



        latitude = request.POST.get("latitude", "").strip()

        longitude = request.POST.get("longitude", "").strip()



        if latitude:

            complaint.latitude = latitude



        if longitude:

            complaint.longitude = longitude



        if request.FILES.get("image"):

            complaint.image = request.FILES.get("image")



        complaint.save()



        messages.success(request, "Complaint updated successfully!")



        return redirect("complaint_detail", complaint_id=complaint.id)



    return render(

        request,

        "core/edit_complaint.html",

        {

            "complaint": complaint

        }

    )





@login_required(login_url="login")

def delete_complaint(request, complaint_id):



    try:

        complaint = Complaint.objects.get(

            id=complaint_id,

            user=request.user

        )

    except Complaint.DoesNotExist:

        return redirect("my_complaints")



    if request.method == "POST":

        complaint.delete()



        messages.success(request, "Complaint deleted successfully!")



        return redirect("my_complaints")



    return redirect(

        "complaint_detail",

        complaint_id=complaint.id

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

        username = request.POST.get("username", "").strip()

        email = request.POST.get("email", "").strip().lower()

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


        # -----------------------------
        # USERNAME VALIDATION
        # -----------------------------

        if not username:
            return render(
                request,
                "core/signup.html",
                {
                    "error": "Please choose a username."
                }
            )

        username = username.lower()

        if len(username) < 3:
            return render(
                request,
                "core/signup.html",
                {
                    "error": "Username must contain at least 3 characters."
                }
            )

        if len(username) > 30:
            return render(
                request,
                "core/signup.html",
                {
                    "error": "Username cannot contain more than 30 characters."
                }
            )

        if not username.replace("_", "").replace(".", "").isalnum():
            return render(
                request,
                "core/signup.html",
                {
                    "error": "Username can contain only letters, numbers, underscores and dots."
                }
            )



        if User.objects.filter(username__iexact=username).exists():
            return render(
                request,
                "core/signup.html",
                {
                    "error": "Username already taken. Please choose another username."
                }
            )

        # EMAIL VALIDATION
        if not email:
            return render(
                request,
                "core/signup.html",
                {"error": "Please enter your email address."}
            )

        from django.core.validators import validate_email

        try:
            validate_email(email)
        except ValidationError:
            return render(
                request,
                "core/signup.html",
                {"error": "Please enter a valid email address."}
            )

        if User.objects.filter(email__iexact=email).exists():
            return render(
                request,
                "core/signup.html",
                {"error": "This email address is already registered."}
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


        print("SIGNUP PHONE CHECK:", phone)
        print("PROFILE COUNT:", UserProfile.objects.filter(phone_number=phone).count())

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

            print("CURRENT USER:", request.user.username)



        except requests.RequestException as error:

            print("MSG91 REQUEST ERROR:", error)



            return render(

                request,

                "core/signup.html",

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



       # CREATE DJANGO ACCOUNT

        # ----------------------------



        password_hash = make_password(password)



        user = User.objects.create_user(

            username=username,

            password=None

        )



        user.first_name = name

        user.email = email

        user.password = password_hash

        user.save()



        UserProfile.objects.create(
            user=user,
            phone_number=phone,
            phone_verified=True
            )

        # Automatically log in the newly created user
        login(request, user)

        return redirect("home")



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

        messages.success(request, "Login successful!")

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



        return redirect("/?name_changed=1")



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



            msg91_data = response.json()



            print("MSG91 FORGOT PASSWORD STATUS:", response.status_code)

            print("MSG91 FORGOT PASSWORD RESPONSE:", msg91_data)



            if (

                response.status_code != 200

                or msg91_data.get("hasError") is True

                or msg91_data.get("status") == "fail"

                or msg91_data.get("type") == "error"

            ):

                return render(

                    request,

                    "core/forgot_password.html",

                    {

                        "error": "Phone verification failed. Please request a new OTP.",

                        "phone": phone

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





        # Get current user profile

    try:

        profile = UserProfile.objects.get(

            user=request.user

        )

    except UserProfile.DoesNotExist:

        return render(

            request,

            "core/change_phone.html",

            {

                "error": "User profile could not be found."

            }

        )



    print("========== CHANGE PHONE GET ==========")

    print("USER FIRST NAME:", request.user.first_name)

    print("USER USERNAME:", request.user.username)

    print("PROFILE PHONE:", profile.phone_number)



    return render(

        request,

        "core/change_phone.html",

        {

            "current_phone": profile.phone_number

        }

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



    # Check whether the number is already registered

    exists = UserProfile.objects.filter(

        phone_number=phone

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



        return redirect("/?password_changed=1")



    return render(

        request,

        "core/change_password.html"

    )




def forgot_password(request):
    def resolve_profile(identifier):
        identifier = identifier.strip()

        # Try to identify a phone number first.
        normalized_phone = (
            identifier
            .replace(" ", "")
            .replace("-", "")
            .replace("(", "")
            .replace(")", "")
        )

        if normalized_phone.startswith("+91"):
            normalized_phone = normalized_phone[3:]
        elif normalized_phone.startswith("91") and len(normalized_phone) == 12:
            normalized_phone = normalized_phone[2:]

        if normalized_phone.isdigit() and len(normalized_phone) == 10:
            phone = "+91" + normalized_phone
            return UserProfile.objects.filter(
                phone_number=phone
            ).select_related("user").first()

        # Otherwise, treat it as a username.
        user = User.objects.filter(
            username__iexact=identifier
        ).first()

        if not user:
            return None

        return UserProfile.objects.filter(
            user=user
        ).select_related("user").first()

    if request.method == "POST":
        identifier = request.POST.get(
            "identifier",
            request.POST.get("phone", "")
        ).strip()

        msg91_token = request.POST.get("msg91_token", "").strip()
        new_password = request.POST.get("new_password", "")
        confirm_password = request.POST.get("confirm_password", "")

        # Validate the identifier before sending an OTP.
        if not identifier:
            if request.POST.get("check_identifier") == "1":
                return JsonResponse({
                    "success": False,
                    "error": "Enter your username or registered mobile number."
                })

            return render(
                request,
                "core/forgot_password.html",
                {"error": "Enter your username or registered mobile number."}
            )

        profile = resolve_profile(identifier)

        # Frontend calls this before sending the OTP.
        if request.POST.get("check_identifier") == "1":
            if not profile or not profile.phone_number:
                return JsonResponse({
                    "success": False,
                    "error": "No account was found. Check your username or registered mobile number."
                })

            return JsonResponse({
                "success": True,
                "phone": profile.phone_number
            })

        if not profile or not profile.phone_number:
            return render(
                request,
                "core/forgot_password.html",
                {
                    "error": "No account was found. Check your username or registered mobile number.",
                    "identifier": identifier
                }
            )

        # OTP verification is required.
        if not msg91_token:
            return render(
                request,
                "core/forgot_password.html",
                {
                    "error": "Please verify your phone number with OTP.",
                    "identifier": identifier
                }
            )

        # Verify the MSG91 access token.
        try:
            response = requests.post(
                "https://control.msg91.com/api/v5/widget/verifyAccessToken",
                json={
                    "authkey": settings.MSG91_AUTH_KEY,
                    "access-token": msg91_token,
                },
                headers={
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                },
                timeout=10
            )

            msg91_data = response.json()

            print("MSG91 FORGOT PASSWORD STATUS:", response.status_code)
            print("MSG91 FORGOT PASSWORD RESPONSE:", msg91_data)

        except (requests.RequestException, ValueError) as error:
            print("MSG91 FORGOT PASSWORD ERROR:", error)

            return render(
                request,
                "core/forgot_password.html",
                {
                    "error": "Unable to verify your phone number right now. Please try again.",
                    "identifier": identifier
                }
            )

        if (
            response.status_code != 200
            or msg91_data.get("hasError") is True
            or str(msg91_data.get("status", "")).lower() == "fail"
            or str(msg91_data.get("type", "")).lower() == "error"
        ):
            return render(
                request,
                "core/forgot_password.html",
                {
                    "error": "Phone verification failed. Please request a new OTP.",
                    "identifier": identifier
                }
            )

        if not new_password or not confirm_password:
            return render(
                request,
                "core/forgot_password.html",
                {
                    "error": "Please enter and confirm your new password.",
                    "identifier": identifier
                }
            )

        if new_password != confirm_password:
            return render(
                request,
                "core/forgot_password.html",
                {
                    "error": "Passwords do not match.",
                    "identifier": identifier
                }
            )

        if len(new_password) < 8:
            return render(
                request,
                "core/forgot_password.html",
                {
                    "error": "Password must contain at least 8 characters.",
                    "identifier": identifier
                }
            )

        user = profile.user

        if user.check_password(new_password):
            return render(
                request,
                "core/forgot_password.html",
                {
                    "error": "New password must be different from your current password.",
                    "identifier": identifier
                }
            )

        user.set_password(new_password)
        user.save(update_fields=["password"])

        return redirect("login")

    return render(request, "core/forgot_password.html")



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
    map_complaints = complaints.exclude(
        latitude__isnull=True
    ).exclude(
        longitude__isnull=True
    )

    map_complaint_data = [
        {
            "id": complaint.id,
            "acknowledgement_id": complaint.acknowledgement_id,
            "category": complaint.category,
            "status": complaint.status,
            "department": (
                complaint.department.name
                if complaint.department else "Unassigned"
            ),
            "latitude": complaint.latitude,
            "longitude": complaint.longitude,
        }
        for complaint in map_complaints.select_related("department")
    ]
    departments = Department.objects.filter(is_active=True).order_by("name")
    feedbacks = Feedback.objects.all().order_by("-created_at")

    total_complaints = complaints.count()
    feedback_count = feedbacks.count()

    submitted_count = complaints.filter(status="Submitted").count()
    under_review_count = complaints.filter(status="Under Review").count()
    in_progress_count = complaints.filter(status="In Progress").count()
    resolved_count = complaints.filter(status="Resolved").count()

    resolution_rate = (
        round((resolved_count / total_complaints) * 100, 1)
        if total_complaints else 0
    )

    category_stats = list(
        complaints.values("category")
        .annotate(total=Count("id"))
        .order_by("-total")
    )

    monthly_stats = list(
        complaints.annotate(month=TruncMonth("created_at"))
        .values("month")
        .annotate(total=Count("id"))
        .order_by("month")
    )

    department_stats = list(
    Department.objects.annotate(
        total=Count("complaints"),
        resolved=Count(
            "complaints",
            filter=Q(complaints__status="Resolved"),
        ),
    ).order_by("-total", "name")
    )

    department_chart_data = [
    {
        "name": department.name,
        "total": department.total,
        "resolved": department.resolved,
    }
    for department in department_stats
    ]

    return render(
        request,
        "core/admin_dashboard.html",
        {
            "complaints": complaints,
            "departments": departments,
            "feedbacks": feedbacks,
            "feedback_count": feedback_count,
            "submitted_count": submitted_count,
            "under_review_count": under_review_count,
            "in_progress_count": in_progress_count,
            "resolved_count": resolved_count,
            "total_complaints": total_complaints,
            "resolution_rate": resolution_rate,
            "category_stats": category_stats,
            "monthly_stats": monthly_stats,
            "department_stats": department_stats,
            "department_chart_data": department_chart_data,
            "map_complaint_data": map_complaint_data,
        },
    )




@login_required(login_url="login")

def admin_complaint_detail(request, complaint_id):



    if not request.user.is_staff:

        return redirect("home")



    try:

        complaint = Complaint.objects.get(id=complaint_id)

    except Complaint.DoesNotExist:

        return redirect("admin_dashboard")



    # Get citizen profile

    citizen_profile = None



    if complaint.user:

        citizen_profile = UserProfile.objects.filter(

            user=complaint.user

        ).first()



    return render(

        request,

        "core/admin_complaint_detail.html",

        {

            "complaint": complaint,

            "citizen_profile": citizen_profile,

        }

    )
    




@login_required(login_url="login")
def admin_update_status(request, complaint_id):
    if not request.user.is_staff:
        return redirect("home")

    if request.method == "POST":
        complaint = get_object_or_404(Complaint, id=complaint_id)

        new_status = request.POST.get("status", "").strip()

        valid_statuses = [
            "Submitted",
            "Under Review",
            "In Progress",
            "Resolved",
        ]

        if new_status in valid_statuses and new_status != complaint.status:
            old_status = complaint.status
            complaint.status = new_status
            complaint.save(update_fields=["status"])

            if complaint.user:
                Notification.objects.create(
                    user=complaint.user,
                    complaint=complaint,
                    title="Complaint Status Updated",
                    message=(
                        f"Your complaint {complaint.acknowledgement_id or '#' + str(complaint.id)} "
                        f"has changed from {old_status} to {new_status}."
                    ),
                )

    return redirect("admin_dashboard")



@login_required(login_url="login")
def admin_live_map(request):
    if not request.user.is_staff:
        return redirect("home")

    complaints = Complaint.objects.select_related(
        "department"
    ).all().order_by("-created_at")

    map_complaint_data = [
        {
            "id": complaint.id,
            "acknowledgement_id": complaint.acknowledgement_id,
            "category": complaint.category,
            "description": complaint.description,
            "status": complaint.status,
            "department": (
                complaint.department.name
                if complaint.department else "Unassigned"
            ),
            "latitude": complaint.latitude,
            "longitude": complaint.longitude,
        }
        for complaint in complaints
    ]

    return render(
        request,
        "core/admin_live_map.html",
        {"map_complaint_data": map_complaint_data},
    )



@login_required(login_url="login")

def submit_feedback(request):



    if request.method == "POST":



        name = request.POST.get("name", "").strip()

        message = request.POST.get("message", "").strip()



        if name and message:



            Feedback.objects.create(

                user=request.user,

                name=name,

                message=message

            )



            messages.success(

                request,

                "Feedback submitted successfully!"

            )



        return redirect("home")



    return redirect("home")



@login_required(login_url="login")

def delete_feedback(request, feedback_id):



    if not request.user.is_staff:

        return redirect("home")



    if request.method == "POST":



        try:

            feedback = Feedback.objects.get(id=feedback_id)

            feedback.delete()



        except Feedback.DoesNotExist:

            pass



    return redirect("admin_dashboard")



@login_required(login_url="login")
def admin_departments(request):
    if not request.user.is_staff:
        return redirect("home")

    if request.method == "POST":
        action = request.POST.get("action", "save")

        if action == "toggle":
            department_id = request.POST.get("department_id")
            department = get_object_or_404(
                Department,
                id=department_id
            )
            department.is_active = not department.is_active
            department.save(update_fields=["is_active"])
            messages.success(
                request,
                f"{department.name} status updated."
            )
            return redirect("admin_departments")

        if action == "save":
            department_id = request.POST.get("department_id", "").strip()
            name = request.POST.get("name", "").strip()
            description = request.POST.get("description", "").strip()
            categories_text = request.POST.get("categories", "").strip()

            categories = list(dict.fromkeys(
                category.strip()
                for category in categories_text.split(",")
                if category.strip()
            ))

            if not name:
                messages.error(request, "Department name is required.")
            elif Department.objects.filter(name__iexact=name).exclude(
                id=department_id if department_id.isdigit() else None
            ).exists():
                messages.error(request, "A department with this name already exists.")
            else:
                if department_id:
                    department = get_object_or_404(
                        Department,
                        id=department_id
                    )
                else:
                    department = Department()

                department.name = name
                department.description = description
                department.categories = categories
                department.save()

                messages.success(
                    request,
                    f"{department.name} saved successfully."
                )
                return redirect("admin_departments")

    departments = Department.objects.all().order_by("name")
    editing_department = None
    edit_id = request.GET.get("edit")

    if edit_id:
        editing_department = get_object_or_404(
            Department,
            id=edit_id
        )

    return render(
        request,
        "core/admin_departments.html",
        {
            "departments": departments,
            "editing_department": editing_department,
        }
    )


@login_required(login_url="login")
def admin_assign_department(request, complaint_id):
    if not request.user.is_staff:
        return redirect("home")

    if request.method == "POST":
        complaint = get_object_or_404(
            Complaint,
            id=complaint_id
        )

        department_id = request.POST.get(
            "department_id", ""
        ).strip()

        if not department_id:
            complaint.department = None
            complaint.save(update_fields=["department"])
        else:
            department = get_object_or_404(
                Department,
                id=department_id,
                is_active=True
            )
            complaint.department = department
            complaint.save(update_fields=["department"])

    return redirect("/admin-dashboard/#complaints")


@login_required(login_url="login")
def admin_citizens(request):
    if not request.user.is_staff:
        return redirect("home")

    from django.contrib.auth import get_user_model
    from django.db.models import Count

    User = get_user_model()

    citizens = (
        User.objects
        .filter(is_staff=False, is_superuser=False)
        .annotate(complaint_count=Count("complaints"))
        .order_by("-date_joined")
    )

    return render(
        request,
        "core/admin_citizens.html",
        {
            "citizens": citizens,
            "citizen_count": citizens.count(),
        }
    )


@login_required(login_url="login")
def admin_citizen_complaints(request, user_id):
    if not request.user.is_staff:
        return redirect("home")

    from django.contrib.auth import get_user_model

    User = get_user_model()

    citizen = get_object_or_404(
        User,
        id=user_id,
        is_staff=False,
        is_superuser=False,
    )

    complaints = (
        Complaint.objects
        .filter(user=citizen)
        .select_related("department")
        .order_by("-created_at")
    )

    return render(
        request,
        "core/admin_citizen_complaints.html",
        {
            "citizen": citizen,
            "complaints": complaints,
            "complaint_count": complaints.count(),
        },
    )


@login_required(login_url="login")
def citizen_notifications(request):
    notifications = Notification.objects.filter(
        user=request.user
    ).select_related("complaint")

    unread_count = notifications.filter(is_read=False).count()

    if request.method == "POST":
        notification_id = request.POST.get("notification_id")

        if notification_id:
            notifications.filter(
                id=notification_id,
                is_read=False
            ).update(is_read=True)

        return redirect("citizen_notifications")

    return render(
        request,
        "core/citizen_notifications.html",
        {
            "notifications": notifications,
            "unread_count": unread_count,
        },
    )
