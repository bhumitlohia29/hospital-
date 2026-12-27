from django.urls import path
from .views import (
    EmergencyRequestListCreate, assign_ambulance, ambulance_location,
    driver_assignments, update_assignment_status, update_driver_location,
)

urlpatterns = [
    path('emergency/request/', EmergencyRequestListCreate.as_view(), name='emergency-create'),
    path('emergency/requests/', EmergencyRequestListCreate.as_view(), name='emergency-list'),
    path('patient/sos/', EmergencyRequestListCreate.as_view(), name='patient-sos'),
    path('emergency/requests/<int:pk>/assign/', assign_ambulance, name='assign'),
    path('emergency/ambulance/<int:pk>/location/', ambulance_location, name='amb-location'),
    path('driver/assignments/', driver_assignments, name='driver-assignments'),
    path('driver/assignments/<int:pk>/status/', update_assignment_status, name='driver-status'),
    path('driver/location/', update_driver_location, name='driver-location'),
]
