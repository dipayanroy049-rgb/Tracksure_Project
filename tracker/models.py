from django.db import models, transaction
from django.conf import settings
from django.utils import timezone

# 1. Carrier Table
class Carrier(models.Model):
    carrier_name = models.CharField(max_length=100)
    contact_email = models.EmailField(blank=True)
    contact_phone = models.CharField(max_length=15, blank=True)
    website = models.URLField(blank=True)

    def __str__(self):
        return self.carrier_name
    
# 1A. Region Table
class Region(models.Model):
    region_name = models.CharField(
        max_length=100,
        unique=True
    )
    description = models.TextField(blank=True)

    def __str__(self):
        return self.region_name


# 1B. Hub Table
class Hub(models.Model):
    region = models.ForeignKey(
        Region,
        on_delete=models.CASCADE,
        related_name="hubs"
    )
    hub_name = models.CharField(max_length=100)
    hub_code = models.CharField(
        max_length=20,
        unique=True
    )
    address = models.TextField(blank=True)

    class Meta:
        unique_together = ("region", "hub_name")

    def __str__(self):
        return f"{self.hub_name} - {self.region.region_name}"



# 2. Missing Shipment Table
class MissingShipment(models.Model):
    tracking_number = models.CharField(max_length=50, unique=True)

    # Preserve the existing carrier text field
    carrier = models.CharField(max_length=100)

    # Optional link to the Carrier table
    carrier_record = models.ForeignKey(
        Carrier,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="shipments"
    )
    
    # Assign shipment to a particular hub
    assigned_hub = models.ForeignKey(
        Hub,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="shipments"
    )


    customer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="shipments"
    )

    origin = models.CharField(max_length=100, blank=True)
    destination = models.CharField(max_length=100)
    last_scan_date = models.DateField(null=True, blank=True)
    last_location = models.CharField(max_length=150, blank=True)

    full_name = models.CharField(max_length=120)
    email = models.EmailField()
    phone = models.CharField(max_length=20, blank=True)
    role = models.CharField(max_length=50, blank=True)

    issue = models.CharField(max_length=100)
    details = models.TextField(max_length=300)

    current_status = models.CharField(
        max_length=50,
        default="Registered"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.tracking_number} - {self.full_name}"

    class Meta:
        ordering = ["-created_at"]




# 3. Tracking Event Table
class TrackingEvent(models.Model):
    shipment = models.ForeignKey(
        MissingShipment,
        on_delete=models.CASCADE,
        related_name="tracking_events"
    )

    # Administrator who entered this tracking update
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="tracking_updates"
    )

    location = models.CharField(max_length=200)
    description = models.TextField()
    event_date = models.DateTimeField()
    status = models.CharField(max_length=50)


    def __str__(self):
        return f"{self.shipment.tracking_number} - {self.status}"

    def save(self, *args, **kwargs):
        with transaction.atomic():

            # Save the tracking event first
            super().save(*args, **kwargs)

            # Find the latest event for this shipment
            latest_event = self.shipment.tracking_events.order_by(
                "-event_date", "-pk"
            ).first()

            # Update shipment details only if this is the latest event
            if latest_event and latest_event.pk == self.pk:

                shipment = MissingShipment.objects.select_for_update().get(
                    pk=self.shipment_id
                )

                previous_status = shipment.current_status

                shipment.current_status = latest_event.status
                shipment.last_location = latest_event.location
                shipment.last_scan_date = timezone.localtime(
                    latest_event.event_date
                ).date()

                shipment.save(update_fields=[
                    "current_status",
                    "last_location",
                    "last_scan_date",
                    "updated_at"
                ])

                # Record status changes in ShipmentStatusHistory
                if previous_status != latest_event.status:
                    ShipmentStatusHistory.objects.create(
                        shipment=shipment,
                        previous_status=previous_status,
                        new_status=latest_event.status,
                        remarks=latest_event.description
                    )


# 4. Shipment Status History Table
class ShipmentStatusHistory(models.Model):
    shipment = models.ForeignKey(
        MissingShipment,
        on_delete=models.CASCADE,
        related_name="status_history"
    )
    previous_status = models.CharField(max_length=50)
    new_status = models.CharField(max_length=50)
    changed_at = models.DateTimeField(auto_now_add=True)
    remarks = models.TextField(blank=True)

    def __str__(self):
        return self.new_status


# 5. Support Ticket Table
class SupportTicket(models.Model):
    shipment = models.ForeignKey(
        MissingShipment,
        on_delete=models.CASCADE,
        related_name="tickets"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE
    )
    subject = models.CharField(max_length=200)
    description = models.TextField()
    ticket_status = models.CharField(
        max_length=30,
        default="Open"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.subject


# 6. Notification Table
class Notification(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE
    )
    shipment = models.ForeignKey(
        MissingShipment,
        on_delete=models.CASCADE,
        null=True,
        blank=True
    )
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.message[:50]




# 7. User Profile and Administrator Assignment

class UserProfile(models.Model):

    ADMIN_LEVEL_CHOICES = [
        ("customer", "Customer"),
        ("super_admin", "Super Admin"),
        ("regional_admin", "Regional Admin"),
        ("hub_admin", "Hub Operations Admin"),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE
    )

    # Personal contact information
    phone = models.CharField(max_length=15, blank=True)
    address = models.TextField(blank=True)

    # User profile picture
    profile_image = models.ImageField(
        upload_to="profile_images/",
        blank=True,
        null=True
    )

    # Administrator role
    admin_level = models.CharField(
        max_length=20,
        choices=ADMIN_LEVEL_CHOICES,
        default="customer"
    )

    # Administrator region assignment
    assigned_region = models.ForeignKey(
        "Region",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="administrators"
    )

    # Administrator hub assignment
    assigned_hub = models.ForeignKey(
        "Hub",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="administrators"
    )

    def __str__(self):
        return f"{self.user.username} - {self.get_admin_level_display()}"
