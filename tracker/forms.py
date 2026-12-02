
from django import forms
from django.contrib.auth import get_user_model

from .models import (
    MissingShipment,
    TrackingEvent,
    UserProfile,
)


User = get_user_model()


# --------------------------------------------------
# 1. MISSING SHIPMENT FORM
# --------------------------------------------------

class MissingShipmentForm(forms.ModelForm):

    class Meta:
        model = MissingShipment

        fields = [
            "tracking_number",
            "carrier",
            "origin",
            "destination",
            "last_scan_date",
            "last_location",
            "full_name",
            "email",
            "phone",
            "issue",
            "details",
        ]

        widgets = {
            "last_scan_date": forms.DateInput(
                attrs={"type": "date"}
            ),

            "details": forms.Textarea(
                attrs={
                    "rows": 4,
                    "placeholder": "Describe the shipment issue..."
                }
            ),
        }


# --------------------------------------------------
# 2. TRACKING EVENT FORM
# --------------------------------------------------

class TrackingEventForm(forms.ModelForm):

    class Meta:
        model = TrackingEvent

        fields = [
            "location",
            "description",
            "event_date",
            "status",
        ]

        widgets = {
            "location": forms.TextInput(
                attrs={
                    "placeholder": "Enter current shipment location"
                }
            ),

            "description": forms.Textarea(
                attrs={
                    "rows": 3,
                    "placeholder": "Describe the tracking update..."
                }
            ),

            "event_date": forms.DateTimeInput(
                attrs={
                    "type": "datetime-local"
                },
                format="%Y-%m-%dT%H:%M"
            ),

            "status": forms.Select(
                choices=[
                    ("Registered", "Registered"),
                    ("Picked Up", "Picked Up"),
                    ("In Transit", "In Transit"),
                    ("Out for Delivery", "Out for Delivery"),
                    ("Delivered", "Delivered"),
                    ("Missing", "Missing"),
                    ("Delayed", "Delayed"),
                ]
            ),
        }

        input_formats = [
            "%Y-%m-%dT%H:%M"
        ]


# --------------------------------------------------
# 3. USER DETAILS FORM
# Allows users to edit their personal information.
# --------------------------------------------------

class UserDetailsForm(forms.ModelForm):

    class Meta:
        model = User
        fields = [
            "first_name",
            "last_name",
            "email",
        ]



# --------------------------------------------------
# 4. USER PROFILE FORM
# Supports phone, address and profile picture.
# --------------------------------------------------

from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator


class UserProfileForm(forms.ModelForm):

    remove_profile_image = forms.BooleanField(
        required=False,
        label="Remove current profile picture"
    )

    class Meta:
        model = UserProfile

        fields = [
            "phone",
            "address",
            "profile_image",
        ]

        widgets = {
            "phone": forms.TextInput(attrs={
                "placeholder": "Enter your phone number"
            }),

            "address": forms.Textarea(attrs={
                "rows": 3,
                "placeholder": "Enter your address"
            }),

            "profile_image": forms.ClearableFileInput(attrs={
                "accept": "image/jpeg,image/png,image/webp"
            }),
        }

    def clean_profile_image(self):

        image = self.cleaned_data.get("profile_image")

        if image and hasattr(image, "size"):

            if image.size > 5 * 1024 * 1024:
                raise ValidationError(
                    "Image size must not exceed 5 MB."
                )

            extension_validator = FileExtensionValidator(
                allowed_extensions=["jpg", "jpeg", "png", "webp"]
            )

            extension_validator(image)

        return image
