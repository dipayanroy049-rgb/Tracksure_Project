
from django.contrib import admin
from .models import MissingShipment, TrackingEvent

admin.site.register(MissingShipment)
admin.site.register(TrackingEvent)
