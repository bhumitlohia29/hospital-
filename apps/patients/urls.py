from django.urls import path
from .views import RegisterView, AppointmentListCreate, AppointmentUpdate, current_patient_api, patient_profile_api, pay_appointment

urlpatterns = [
    path('auth/register/', RegisterView.as_view(), name='register'),
    path('patient/appointments/', AppointmentListCreate.as_view(), name='patient-appointments'),
    path('patient/appointments/<int:pk>/', AppointmentUpdate.as_view(), name='patient-appointment-update'),
    path('patient/appointments/<int:pk>/pay/', pay_appointment, name='pay-appointment'),
    path('patient/current/', current_patient_api, name='patient-current'),
    path('patient/profile/', patient_profile_api, name='patient-profile-api'),
]
