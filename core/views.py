from django.shortcuts import render, redirect
from .models import Complaint


def home(request):
    return render(request, 'core/home.html')


def report_issue(request):

    if request.method == "POST":

        image = request.FILES.get("image")
        description = request.POST.get("description")
        latitude = request.POST.get("latitude")
        longitude = request.POST.get("longitude")

        Complaint.objects.create(
            image=image,
            description=description,
            latitude=latitude,
            longitude=longitude,
            category="Unclassified",
            status="Submitted"
        )

        return redirect("home")

    return render(request, 'core/report.html')