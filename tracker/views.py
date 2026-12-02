
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import Group
from django.contrib import messages
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.contrib.auth import get_user_model

from .forms import (
    MissingShipmentForm,
    TrackingEventForm,
    UserDetailsForm,
    UserProfileForm,
)

from .models import (
    MissingShipment,
    UserProfile,
    Notification,
)

User = get_user_model()


# --------------------------------------------------
# 1. ROLE CHECKING FUNCTIONS
# --------------------------------------------------

def get_user_profile(user):
    try:
        return user.userprofile
    except UserProfile.DoesNotExist:
        return None


def is_super_admin(user):
    if not user.is_authenticated:
        return False

    profile = get_user_profile(user)

    return (
        user.is_superuser
        or user.groups.filter(name="Admin").exists()
        or (
            profile is not None
            and profile.admin_level == "super_admin"
        )
    )


def is_regional_admin(user):
    if not user.is_authenticated:
        return False

    profile = get_user_profile(user)

    return (
        profile is not None
        and profile.admin_level == "regional_admin"
    )


def is_hub_admin(user):
    if not user.is_authenticated:
        return False

    profile = get_user_profile(user)

    return (
        profile is not None
        and profile.admin_level == "hub_admin"
    )


def is_admin(user):
    # Only Super Admin can manage administrator accounts.
    return is_super_admin(user)


def is_staff_member(user):
    # All three administrator levels have operational access.
    return (
        is_super_admin(user)
        or is_regional_admin(user)
        or is_hub_admin(user)
    )


def get_user_role(user):

    if is_super_admin(user):
        return "Admin"

    if is_regional_admin(user) or is_hub_admin(user):
        return "Staff"

    return "Customer"


# --------------------------------------------------
# 2. SHIPMENT ACCESS CONTROL
# --------------------------------------------------

def get_accessible_shipments(user):
    """
    Super Admin, Regional Admin and Hub Admin:
    Can access all shipment reports.

    All other authenticated users:
    Can access reports linked to their account.
    """

    if not user.is_authenticated:
        return MissingShipment.objects.none()

    if is_staff_member(user):
        return MissingShipment.objects.all()

    # Do not depend on admin_level for customer access.
    # This allows existing customers to see their own reports.
    return MissingShipment.objects.filter(
        customer=user
    )


def staff_required(view_func):
    return user_passes_test(
        is_staff_member,
        login_url="home"
    )(view_func)


# --------------------------------------------------
# 3. USER SIGNUP
# --------------------------------------------------

def signup(request):

    if request.user.is_authenticated:
        return redirect("home")

    form = UserCreationForm(request.POST or None)

    if request.method == "POST" and form.is_valid():

        user = form.save()

        customer_group, _ = Group.objects.get_or_create(
            name="Customer"
        )

        user.groups.add(customer_group)

        UserProfile.objects.get_or_create(
            user=user,
            defaults={
                "phone": "",
                "address": "",
            }
        )

        login(request, user)

        messages.success(
            request,
            "Your TrackSure account has been created."
        )

        return redirect("home")

    return render(
        request,
        "tracker/signup.html",
        {"form": form}
    )


# --------------------------------------------------
# 4. USER LOGOUT
# --------------------------------------------------

def logout_view(request):

    if request.method == "POST":
        logout(request)

    return redirect("login")


# --------------------------------------------------
# 5. HOME / DASHBOARD
# --------------------------------------------------

@login_required
def home(request):

    request.session["visit_count"] = (
        request.session.get("visit_count", 0) + 1
    )

    request.session["last_page"] = "home"

    previous_visit = request.COOKIES.get(
        "tracksure_last_visit"
    )

    role = get_user_role(request.user)

    shipments = get_accessible_shipments(request.user)

    context = {
        "visit_count": request.session["visit_count"],
        "previous_visit": previous_visit,
        "role": role,
        "total_shipments": shipments.count(),
        "recent_shipments": shipments.order_by("-id")[:5],
    }

    response = render(
        request,
        "tracker/index.html",
        context
    )

    response.set_cookie(
        "tracksure_last_visit",
        timezone.localtime().strftime("%d-%m-%Y %H:%M"),
        max_age=30 * 24 * 60 * 60,
        httponly=True,
        samesite="Lax",
    )

    return response


# --------------------------------------------------
# 6. SHIPMENT TRACKING
# --------------------------------------------------

@login_required
def report(request):

    tracking_number = request.GET.get(
        "tracking_number", ""
    ).strip()

    shipment = None
    tracking_events = []
    error = None

    if tracking_number:

        shipments = get_accessible_shipments(request.user)

        shipment = shipments.filter(
            tracking_number__iexact=tracking_number
        ).first()

        if shipment:
            tracking_events = shipment.tracking_events.order_by(
                "event_date"
            )
        else:
            error = "No shipment found with this tracking number."

    return render(
        request,
        "tracker/report.html",
        {
            "tracking_number": tracking_number,
            "shipment": shipment,
            "tracking_events": tracking_events,
            "error": error,
        }
    )


# --------------------------------------------------
# 7. REGISTER / CLAIM MISSING SHIPMENT
# --------------------------------------------------

@login_required
def claim(request):

    form = MissingShipmentForm(request.POST or None)

    if request.method == "POST" and form.is_valid():

        shipment = form.save(commit=False)

        # Always associate the report with the logged-in user.
        shipment.customer = request.user
        shipment.role = get_user_role(request.user)

        shipment.save()

        Notification.objects.create(
            user=request.user,
            shipment=shipment,
            message=(
                f"Your shipment {shipment.tracking_number} "
                "has been registered successfully."
            )
        )

        messages.success(
            request,
            "Your shipment has been registered successfully."
        )

        if is_staff_member(request.user):
            return redirect("shipment_list")

        return redirect("my_reports")

    return render(
        request,
        "tracker/claim.html",
        {
            "form": form,
            "role": get_user_role(request.user),
        }
    )


# --------------------------------------------------
# 8. VIEW ALL REPORTS — ALL ADMIN LEVELS
# --------------------------------------------------

@login_required
@staff_required
def shipment_list(request):

    shipments = MissingShipment.objects.all().order_by("-id")

    return render(
        request,
        "tracker/shipment_list.html",
        {
            "shipments": shipments,
            "role": get_user_role(request.user),
            "can_delete": is_super_admin(request.user),
        }
    )


# --------------------------------------------------
# 9. MY REPORTED SHIPMENTS — CUSTOMERS
# --------------------------------------------------

@login_required
def my_reports(request):

    if is_staff_member(request.user):
        return redirect("shipment_list")

    shipments = MissingShipment.objects.filter(
        customer=request.user
    ).order_by("-id")

    return render(
        request,
        "tracker/my_reports.html",
        {
            "shipments": shipments,
            "role": get_user_role(request.user),
            "can_delete": False,
        }
    )


# --------------------------------------------------
# 10. SHIPMENT DETAILS
# --------------------------------------------------

@login_required
def shipment_detail(request, pk):

    shipment = get_object_or_404(
        get_accessible_shipments(request.user),
        pk=pk
    )

    return render(
        request,
        "tracker/shipment_detail.html",
        {
            "shipment": shipment,
            "role": get_user_role(request.user),
        }
    )


# --------------------------------------------------
# 11. UPDATE SHIPMENT
# --------------------------------------------------

@login_required
@staff_required
def shipment_update(request, pk):

    shipment = get_object_or_404(
        MissingShipment.objects.all(),
        pk=pk
    )

    form = MissingShipmentForm(
        request.POST or None,
        instance=shipment
    )

    if request.method == "POST" and form.is_valid():

        form.save()

        messages.success(
            request,
            "Shipment information updated successfully."
        )

        return redirect(
            "shipment_detail",
            pk=shipment.pk
        )

    return render(
        request,
        "tracker/shipment_update.html",
        {
            "form": form,
            "shipment": shipment,
            "role": get_user_role(request.user),
        }
    )


# --------------------------------------------------
# 12. DELETE SHIPMENT — SUPER ADMIN ONLY
# --------------------------------------------------

@never_cache
@login_required
def shipment_delete(request, pk):

    if not is_super_admin(request.user):

        messages.error(
            request,
            "Access Denied! You do not have permission to delete this report."
        )

        if is_staff_member(request.user):
            return redirect("shipment_list")

        return redirect("my_reports")

    shipment = MissingShipment.objects.filter(
        pk=pk
    ).first()

    if shipment is None:

        messages.error(
            request,
            "The requested shipment report could not be found."
        )

        return redirect("shipment_list")

    if request.method == "POST":

        shipment.delete()

        messages.success(
            request,
            "Shipment deleted successfully."
        )

        return redirect("shipment_list")

    return render(
        request,
        "tracker/shipment_confirm_delete.html",
        {
            "shipment": shipment,
            "role": get_user_role(request.user),
        }
    )



# --------------------------------------------------
# 13. MY PROFILE
# --------------------------------------------------

@login_required
def profile(request):

    user_profile, created = UserProfile.objects.get_or_create(
        user=request.user,
        defaults={
            "phone": "",
            "address": "",
        }
    )

    if request.method == "POST":

        user_form = UserDetailsForm(
            request.POST,
            instance=request.user
        )

        profile_form = UserProfileForm(
            request.POST,
            request.FILES,
            instance=user_profile
        )

        if user_form.is_valid() and profile_form.is_valid():

            user_form.save()

            old_image_name = (
                user_profile.profile_image.name
                if user_profile.profile_image
                else None
            )

            remove_image = profile_form.cleaned_data.get(
                "remove_profile_image"
            )

            if remove_image:

                if old_image_name:
                    user_profile.profile_image.storage.delete(
                        old_image_name
                    )

                user_profile.profile_image = None

                profile_form.save(commit=False)
                user_profile.phone = profile_form.cleaned_data["phone"]
                user_profile.address = profile_form.cleaned_data["address"]
                user_profile.save()

            else:

                profile_form.save()

                new_image_name = (
                    user_profile.profile_image.name
                    if user_profile.profile_image
                    else None
                )

                # Delete the previous file when a new image replaces it.
                if (
                    old_image_name
                    and new_image_name
                    and old_image_name != new_image_name
                ):
                    user_profile.profile_image.storage.delete(
                        old_image_name
                    )

            messages.success(
                request,
                "Your profile has been updated successfully."
            )

            return redirect("profile")

    else:

        user_form = UserDetailsForm(
            instance=request.user
        )

        profile_form = UserProfileForm(
            instance=user_profile
        )

    context = {
        "profile_user": request.user,
        "user_profile": user_profile,
        "role": get_user_role(request.user),
        "user_form": user_form,
        "profile_form": profile_form,
    }

    return render(
        request,
        "tracker/profile.html",
        context
    )


# --------------------------------------------------
# 14. ADMIN USER MANAGEMENT
# --------------------------------------------------

@login_required
@user_passes_test(is_admin, login_url="home")
def user_list(request):

    users = list(
        User.objects.prefetch_related("groups").order_by("-date_joined")
    )

    profiles = {
        profile.user_id: profile
        for profile in UserProfile.objects.filter(
            user_id__in=[user.pk for user in users]
        )
    }

    user_rows = []

    for user in users:
        user_rows.append({
            "user": user,
            "role": get_user_role(user),
            "profile": profiles.get(user.pk),
        })

    return render(
        request,
        "tracker/user_list.html",
        {"user_rows": user_rows}
    )


# --------------------------------------------------
# 15. ADMIN VIEW USER DETAILS
# --------------------------------------------------

@login_required
@user_passes_test(is_admin, login_url="home")
def user_detail(request, pk):

    selected_user = get_object_or_404(
        User,
        pk=pk
    )

    user_profile, created = UserProfile.objects.get_or_create(
        user=selected_user,
        defaults={
            "phone": "",
            "address": "",
        }
    )

    context = {
        "selected_user": selected_user,
        "user_profile": user_profile,
        "role": get_user_role(selected_user),
    }

    return render(
        request,
        "tracker/user_detail.html",
        context
    )
