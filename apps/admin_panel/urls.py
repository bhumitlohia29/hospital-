from django.urls import path
from .views import DoctorListCreate, TimeSlotListCreate, admin_appointments, approve_appointment, reject_appointment, analytics, staff_list_create, driver_ambulance_manage, export_csv, bulk_slots

urlpatterns = [
    path('admin/doctors/', DoctorListCreate.as_view(), name='doctors'),
    path('admin/slots/', TimeSlotListCreate.as_view(), name='slots'),
    path('admin/slots/bulk/', bulk_slots, name='slots-bulk'),
    path('admin/appointments/', admin_appointments, name='admin-appointments'),
    path('admin/appointments/<int:pk>/approve/', approve_appointment, name='approve'),
    path('admin/appointments/<int:pk>/reject/', reject_appointment, name='reject'),
    path('admin/analytics/', analytics, name='analytics'),
    path('admin/export/', export_csv, name='admin-export'),
    path('admin/staff/', staff_list_create, name='admin-staff'),
    path('admin/fleet/', driver_ambulance_manage, name='admin-fleet'),
]
