from django.contrib import admin
from .models import Patient, Appointment


@admin.register(Patient)
class PatientAdmin(admin.ModelAdmin):
    list_display = ('user', 'phone', 'age', 'blood_group', 'created_at')
    search_fields = ('user__username', 'phone')


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ('id', 'patient', 'doctor', 'date', 'status', 'created_at')
    list_filter = ('status', 'date')
    search_fields = ('patient__user__username', 'doctor__name')
