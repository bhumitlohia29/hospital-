from django.contrib import admin
from .models import Doctor, TimeSlot, Holiday, Service


@admin.register(Doctor)
class DoctorAdmin(admin.ModelAdmin):
    list_display = ('name', 'specialization', 'experience_years', 'consultation_fee', 'rating', 'is_available')
    list_filter = ('specialization', 'is_available')
    search_fields = ('name', 'specialization')


@admin.register(TimeSlot)
class TimeSlotAdmin(admin.ModelAdmin):
    list_display = ('doctor', 'date', 'start_time', 'end_time', 'is_booked')
    list_filter = ('date', 'is_booked')


admin.site.register(Holiday)
admin.site.register(Service)
