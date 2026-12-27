from django.db import models


class Doctor(models.Model):
    name = models.CharField(max_length=100)
    specialization = models.CharField(max_length=100, db_index=True)
    qualifications = models.TextField(blank=True, default='')
    experience_years = models.IntegerField(default=0)
    consultation_fee = models.DecimalField(max_digits=10, decimal_places=2, default=500.00)
    rating = models.DecimalField(max_digits=3, decimal_places=2, default=5.0)
    is_available = models.BooleanField(default=True)
    profile_image = models.ImageField(upload_to='doctors/', null=True, blank=True)

    def __str__(self):
        return f"{self.name} ({self.specialization})"


class TimeSlot(models.Model):
    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE, related_name='slots')
    date = models.DateField(db_index=True)
    start_time = models.TimeField()
    end_time = models.TimeField()
    is_booked = models.BooleanField(default=False)

    class Meta:
        ordering = ['date', 'start_time']
        unique_together = ('doctor', 'date', 'start_time')

    def __str__(self):
        return f"{self.doctor.name} | {self.date} {self.start_time}-{self.end_time}"


class Holiday(models.Model):
    date = models.DateField(unique=True)
    reason = models.CharField(max_length=200, blank=True, default='')

    def __str__(self):
        return f"{self.date} - {self.reason}"


class Service(models.Model):
    """Hospital services (tests, scans, etc.) used by chatbot pricing queries."""
    name = models.CharField(max_length=150, unique=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    description = models.TextField(blank=True, default='')

    def __str__(self):
        return f"{self.name} - ₹{self.price}"
