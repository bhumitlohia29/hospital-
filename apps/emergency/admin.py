from django.contrib import admin
from .models import Driver, Ambulance, EmergencyRequest


@admin.register(Driver)
class DriverAdmin(admin.ModelAdmin):
    list_display = ('user', 'phone', 'license_number', 'shift_status')


@admin.register(Ambulance)
class AmbulanceAdmin(admin.ModelAdmin):
    list_display = ('vehicle_number', 'driver', 'is_available', 'last_location_update')


@admin.register(EmergencyRequest)
class EmergencyRequestAdmin(admin.ModelAdmin):
    list_display = ('id', 'patient_name', 'priority', 'status', 'assigned_ambulance', 'created_at')
    list_filter = ('status', 'priority')
