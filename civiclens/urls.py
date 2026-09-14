"""
URL configuration for civiclens project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from core.views import (
    home,
    report_issue,
    track_complaint,
    signup,
    verify_otp,
    resend_otp,
    user_login,
    user_logout,
    change_name,
    change_phone,
    check_phone_available,
    change_password,
    my_complaints,
    complaint_detail,
    account_settings,
    admin_login,
    admin_dashboard,
    admin_update_status,
    admin_complaint_detail,

)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', home, name='home'),
    path('report/', report_issue, name='report_issue'),
    path('track/', track_complaint, name='track_complaint'),
    path('signup/', signup, name='signup'),
    path('verify-otp/', verify_otp, name='verify_otp'),
    path('resend-otp/', resend_otp, name='resend_otp'),
    path('login/', user_login, name='login'),
    path('logout/', user_logout, name='logout'),
    path('change-name/', change_name, name='change_name'),
    path('change-phone/', change_phone, name='change_phone'),
    path(
    'check-phone/',
    check_phone_available,
    name='check_phone_available'),
    path('change-password/', change_password, name='change_password'),
    path(
    'my-complaints/',
    my_complaints,
    name='my_complaints'),
    path(
    'complaint/<int:complaint_id>/',
    complaint_detail,
    name='complaint_detail'),
    path(
    'account-settings/',
    account_settings,
    name='account_settings'),
    path('i18n/', include('django.conf.urls.i18n')),
    path('admin-login/', admin_login, name='admin_login'),
    path('admin-dashboard/', admin_dashboard, name='admin_dashboard'),
    path(
    'admin-update-status/<int:complaint_id>/',
    admin_update_status,
    name='admin_update_status'
    ),
    path(
    'admin-complaint/<int:complaint_id>/',
    admin_complaint_detail,
    name='admin_complaint_detail'
    ),



]

if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT
    )