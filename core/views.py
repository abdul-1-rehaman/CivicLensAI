from django.shortcuts import render


def home(request):
    return render(request, 'core/home.html')


def report_issue(request):
    return render(request, 'core/report.html')
