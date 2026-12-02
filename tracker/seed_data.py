
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db import transaction
from django.utils import timezone

from tracker.models import (
    Carrier,
    MissingShipment,
    TrackingEvent,
    ShipmentStatusHistory,
    SupportTicket,
    Notification,
    UserProfile,
)


User = get_user_model()


@transaction.atomic
def seed_tracksure():

    print("\nStarting TrackSure sample-data insertion...")

    # ---------------------------------------------
    # 1. CREATE USER GROUPS
    # ---------------------------------------------

    admin_group, _ = Group.objects.get_or_create(name="Admin")
    staff_group, _ = Group.objects.get_or_create(name="Staff")
    customer_group, _ = Group.objects.get_or_create(name="Customer")

    # ---------------------------------------------
    # 2. CREATE DEMO USERS
    # ---------------------------------------------

    def create_demo_user(username, email, password, group, is_staff=False):

        user, created = User.objects.get_or_create(
            username=username,
            defaults={
                "email": email,
                "is_staff": is_staff,
                "is_active": True,
            }
        )

        if created:
            user.set_password(password)
            user.save()

        user.groups.add(group)

        if is_staff and not user.is_staff:
            user.is_staff = True
            user.save(update_fields=["is_staff"])

        UserProfile.objects.get_or_create(
            user=user,
            defaults={
                "phone": "9000000000",
                "address": "TrackSure Demo Address",
            }
        )

        return user

    admin = create_demo_user(
        "admin",
        "admin@tracksure.demo",
        "722101",
        admin_group,
        is_staff=True,
    )

    staff = create_demo_user(
        "tracksure_staff",
        "staff@tracksure.demo",
        "TrackSure@Staff2026",
        staff_group,
    )

    customers = []

    for number in range(1, 5):
        customer = create_demo_user(
            f"tracksure_customer{number}",
            f"customer{number}@tracksure.demo",
            "TrackSure@Customer2026",
            customer_group,
        )
        customers.append(customer)

    # ---------------------------------------------
    # 3. CREATE CARRIERS
    # ---------------------------------------------

    carrier_details = [
        ("Blue Dart", "support@bluedart.com", "18002001234",
         "https://www.bluedart.com"),

        ("Delhivery", "support@delhivery.com", "1246719500",
         "https://www.delhivery.com"),

        ("DTDC", "support@dtdc.com", "9606911811",
         "https://www.dtdc.com"),

        ("India Post", "support@indiapost.gov.in", "18002666868",
         "https://www.indiapost.gov.in"),

        ("Ecom Express", "support@ecomexpress.in", "8376888888",
         "https://www.ecomexpress.in"),
    ]

    carriers = {}

    for name, email, phone, website in carrier_details:

        carrier, _ = Carrier.objects.get_or_create(
            carrier_name=name,
            defaults={
                "contact_email": email,
                "contact_phone": phone,
                "website": website,
            }
        )

        carriers[name] = carrier

    # ---------------------------------------------
    # 4. CREATE 20 SHIPMENTS
    # ---------------------------------------------

    shipment_locations = [
        ("Kolkata", "Bengaluru"),
        ("Delhi", "Mumbai"),
        ("Chennai", "Hyderabad"),
        ("Pune", "Kolkata"),
        ("Jaipur", "Bengaluru"),
        ("Lucknow", "Chennai"),
        ("Mumbai", "Delhi"),
        ("Bengaluru", "Kochi"),
        ("Hyderabad", "Pune"),
        ("Kolkata", "Guwahati"),
        ("Ahmedabad", "Mumbai"),
        ("Chandigarh", "Delhi"),
        ("Bhopal", "Jaipur"),
        ("Patna", "Kolkata"),
        ("Surat", "Bengaluru"),
        ("Nagpur", "Hyderabad"),
        ("Kochi", "Chennai"),
        ("Indore", "Pune"),
        ("Noida", "Lucknow"),
        ("Mysuru", "Bengaluru"),
    ]

    carrier_names = list(carriers.keys())

    final_statuses = [
        "Delivered",
        "In Transit",
        "Out for Delivery",
        "Delayed",
        "Delivered",
        "Missing",
        "In Transit",
        "Delivered",
        "Delayed",
        "Out for Delivery",
        "Delivered",
        "In Transit",
        "Missing",
        "Delivered",
        "Delayed",
        "In Transit",
        "Delivered",
        "Out for Delivery",
        "In Transit",
        "Delivered",
    ]

    now = timezone.now()
    created_shipments = 0
    created_events = 0
    created_tickets = 0
    created_notifications = 0

    for index, (origin, destination) in enumerate(shipment_locations):

        tracking_number = f"TS{100002 + index}"

        customer = customers[index % len(customers)]
        carrier_name = carrier_names[index % len(carrier_names)]
        carrier = carriers[carrier_name]

        shipment, shipment_created = MissingShipment.objects.get_or_create(
            tracking_number=tracking_number,
            defaults={
                "carrier": carrier_name,
                "carrier_record": carrier,
                "customer": customer,
                "origin": origin,
                "destination": destination,
                "full_name": customer.get_username(),
                "email": customer.email,
                "phone": "9000000000",
                "role": "Customer",
                "issue": "Shipment tracking request",
                "details": (
                    f"Sample shipment from {origin} "
                    f"to {destination}."
                ),
                "current_status": "Registered",
            }
        )

        if shipment_created:
            created_shipments += 1

        # -----------------------------------------
        # 5. CREATE TRACKING EVENTS
        # -----------------------------------------

        if not shipment.tracking_events.exists():

            events = [
                (
                    "Registered",
                    origin,
                    "Shipment registered successfully.",
                    3,
                ),
                (
                    "Picked Up",
                    origin,
                    "Shipment picked up by the courier.",
                    2,
                ),
                (
                    "In Transit",
                    "Transit Hub",
                    "Shipment is moving through the courier network.",
                    1,
                ),
                (
                    final_statuses[index],
                    destination if final_statuses[index] == "Delivered"
                    else "Regional Hub",
                    (
                        "Shipment delivered successfully."
                        if final_statuses[index] == "Delivered"
                        else f"Latest shipment status: {final_statuses[index]}."
                    ),
                    0,
                ),
            ]

            for status, location, description, days_ago in events:

                TrackingEvent.objects.create(
                    shipment=shipment,
                    location=location,
                    description=description,
                    event_date=now - timedelta(days=days_ago),
                    status=status,
                )

                created_events += 1

        # -----------------------------------------
        # 6. CREATE SUPPORT TICKETS
        # -----------------------------------------

        if index % 4 == 0:

            ticket, ticket_created = SupportTicket.objects.get_or_create(
                shipment=shipment,
                user=customer,
                subject=f"Tracking assistance - {tracking_number}",
                defaults={
                    "description": (
                        f"Please provide an update for shipment "
                        f"{tracking_number}."
                    ),
                    "ticket_status": "Open",
                }
            )

            if ticket_created:
                created_tickets += 1

        # -----------------------------------------
        # 7. CREATE NOTIFICATIONS
        # -----------------------------------------

        notification, notification_created = (
            Notification.objects.get_or_create(
                user=customer,
                shipment=shipment,
                message=(
                    f"Your shipment {tracking_number} "
                    f"has the latest status: {shipment.current_status}."
                ),
                defaults={
                    "is_read": False,
                }
            )
        )

        if notification_created:
            created_notifications += 1

    # ---------------------------------------------
    # 8. FINAL COUNTS
    # ---------------------------------------------

    print("\n========== TRACKSURE DATA SUMMARY ==========")

    print("User groups:", Group.objects.filter(
        name__in=["Admin", "Staff", "Customer"]
    ).count())

    print("Demo users:", User.objects.filter(
        username__startswith="tracksure_"
    ).count())

    print("Carriers:", Carrier.objects.count())
    print("Shipments:", MissingShipment.objects.count())
    print("Tracking events:", TrackingEvent.objects.count())
    print("Status histories:", ShipmentStatusHistory.objects.count())
    print("Support tickets:", SupportTicket.objects.count())
    print("Notifications:", Notification.objects.count())
    print("User profiles:", UserProfile.objects.count())

    print("\nNew shipments created:", created_shipments)
    print("New tracking events created:", created_events)
    print("New support tickets created:", created_tickets)
    print("New notifications created:", created_notifications)

    print("\nTrackSure sample-data insertion completed!")


seed_tracksure()
