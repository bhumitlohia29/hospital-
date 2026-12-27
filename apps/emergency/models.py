from django.db import models
from django.contrib.auth.models import User


class Driver(models.Model):
    SHIFT_CHOICES = [('on_duty', 'On Duty'), ('off_duty', 'Off Duty')]
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='driver_profile')
    phone = models.CharField(max_length=15, unique=True)
    license_number = models.CharField(max_length=50, unique=True)
    rating = models.DecimalField(max_digits=3, decimal_places=2, default=5.0)
    shift_status = models.CharField(max_length=20, choices=SHIFT_CHOICES, default='on_duty')

    def __str__(self):
        return f"{self.user.username} ({self.phone})"


class Ambulance(models.Model):
    driver = models.OneToOneField(Driver, on_delete=models.SET_NULL, null=True, blank=True, related_name='ambulance')
    vehicle_number = models.CharField(max_length=20, unique=True)
    current_lat = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    current_lng = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    is_available = models.BooleanField(default=True)
    last_location_update = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.vehicle_number} ({'Available' if self.is_available else 'Busy'})"


class EmergencyRequest(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('assigned', 'Assigned'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]
    PRIORITY_CHOICES = [('red', 'Critical'), ('yellow', 'Moderate'), ('green', 'Minor')]
    patient = models.ForeignKey('patients.Patient', on_delete=models.SET_NULL, null=True, blank=True, related_name='emergencies')
    patient_name = models.CharField(max_length=100, default='Guest')
    patient_phone = models.CharField(max_length=15, blank=True, default='')
    location_lat = models.DecimalField(max_digits=9, decimal_places=6)
    location_lng = models.DecimalField(max_digits=9, decimal_places=6)
    address = models.TextField(blank=True, default='')
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='red')
    assigned_ambulance = models.ForeignKey(Ambulance, on_delete=models.SET_NULL, null=True, blank=True, related_name='requests')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"SOS {self.id} - {self.patient_name} [{self.status}/{self.priority}]"
