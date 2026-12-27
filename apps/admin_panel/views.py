from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.utils import timezone
from rest_framework import generics, permissions
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAdminUser
from rest_framework.response import Response

from .models import Doctor, TimeSlot, Holiday, Service
from .serializers import DoctorSerializer, TimeSlotSerializer, HolidaySerializer, ServiceSerializer
from apps.patients.models import Appointment
from apps.patients.serializers import AppointmentSerializer
from apps.notifications.services import send_sms, send_email, create_in_app_notification


def staff_required(view_func):
    """Web view: only staff/superuser, otherwise redirect to login. Private via URL only."""
    @login_required(login_url='/login/')
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_staff and not request.user.is_superuser:
            return render(request, '403.html', status=403)
        return view_func(request, *args, **kwargs)
    return _wrapped


@staff_required
def admin_dashboard(request):
    total = Appointment.objects.count()
    pending = Appointment.objects.filter(status='pending').count()
    approved = Appointment.objects.filter(status='approved').count()
    doctors = Doctor.objects.all()[:20]
    appointments = Appointment.objects.select_related('doctor', 'patient__user').order_by('-created_at')[:30]
    # also load SOS and ambulances for unified admin view
    from apps.emergency.models import EmergencyRequest, Ambulance, Driver
    from apps.patients.models import Patient
    from django.contrib.auth.models import User
    sos_qs = EmergencyRequest.objects.select_related('assigned_ambulance__driver__user', 'patient__user').order_by('-created_at')[:20]
    ambulances = Ambulance.objects.select_related('driver__user').all()
    patients = Patient.objects.select_related('user').order_by('-created_at')[:30]
    drivers = Driver.objects.select_related('user','ambulance').all()
    staff_users = User.objects.filter(is_staff=True).order_by('username')[:20]
    services = Service.objects.all()[:20]
    # current patient
    from datetime import date as _date
    today = _date.today()
    current = Appointment.objects.filter(date=today, status='in_progress').select_related('doctor','patient__user','time_slot').first()
    if not current:
        current = Appointment.objects.filter(date=today, status='approved').select_related('doctor','patient__user','time_slot').order_by('time_slot__start_time','created_at').first()
    return render(request, 'admin_dashboard.html', {
        'total': total, 'pending': pending, 'approved': approved,
        'doctors': doctors, 'appointments': appointments,
        'sos_list': sos_qs, 'ambulances': ambulances, 'current_patient': current,
        'patients': patients, 'drivers': drivers, 'staff_users': staff_users, 'services': services,
    })


class IsAdminOrReadOnly(permissions.BasePermission):
    """GET allowed to anyone (patients need it), POST/PUT/DELETE only staff."""
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return bool(request.user and request.user.is_authenticated and request.user.is_staff)


class DoctorListCreate(generics.ListCreateAPIView):
    queryset = Doctor.objects.all().order_by('name')
    serializer_class = DoctorSerializer
    def get_permissions(self):
        if self.request.method == 'GET':
            return [AllowAny()]
        return [IsAdminUser()]


class TimeSlotListCreate(generics.ListCreateAPIView):
    serializer_class = TimeSlotSerializer
    def get_permissions(self):
        if self.request.method == 'GET':
            return [AllowAny()]
        return [IsAdminUser()]

    def get_queryset(self):
        qs = TimeSlot.objects.select_related('doctor').all()
        doctor = self.request.query_params.get('doctor')
        date = self.request.query_params.get('date')
        avail = self.request.query_params.get('available')
        if doctor:
            qs = qs.filter(doctor_id=doctor)
        if date:
            qs = qs.filter(date=date)
        if avail == '1':
            qs = qs.filter(is_booked=False)
        return qs.order_by('date', 'start_time')


@api_view(['GET'])
@permission_classes([IsAdminUser])
def admin_appointments(request):
    qs = Appointment.objects.select_related('doctor', 'patient__user', 'time_slot').order_by('-created_at')
    s = request.query_params.get('status')
    if s:
        qs = qs.filter(status=s)
    return Response(AppointmentSerializer(qs[:200], many=True).data)


def _notify_approval(appointment):
    try:
        msg = (f"Your appointment with Dr. {appointment.doctor.name} on {appointment.date} "
               f"is {appointment.status}.")
        phone = getattr(appointment.patient, 'phone', '')
        if phone:
            send_sms(phone, msg)
        email = getattr(appointment.patient.user, 'email', '')
        if email:
            send_email(email, f"Appointment {appointment.status.title()}",
                       f"<h2>Appointment {appointment.status}</h2><p>Doctor: {appointment.doctor.name}</p>"
                       f"<p>Date: {appointment.date}</p>")
        create_in_app_notification(appointment.patient.user, msg)
        appointment.notification_sent = True
        appointment.save(update_fields=['notification_sent'])
    except Exception:
        pass


@api_view(['PUT'])
@permission_classes([IsAdminUser])
def approve_appointment(request, pk):
    appt = get_object_or_404(Appointment, pk=pk)
    appt.status = 'approved'
    appt.save(update_fields=['status'])
    _notify_approval(appt)
    return Response({'status': 'success', 'appointment': AppointmentSerializer(appt).data})


@api_view(['PUT'])
@permission_classes([IsAdminUser])
def reject_appointment(request, pk):
    appt = get_object_or_404(Appointment, pk=pk)
    appt.status = 'rejected'
    appt.save(update_fields=['status'])
    _notify_approval(appt)
    return Response({'status': 'success', 'appointment': AppointmentSerializer(appt).data})


@api_view(['GET'])
@permission_classes([IsAdminUser])
def analytics(request):
    qs = Appointment.objects.all()
    date_from = request.query_params.get('date_from')
    date_to = request.query_params.get('date_to')
    if date_from:
        qs = qs.filter(date__gte=date_from)
    if date_to:
        qs = qs.filter(date__lte=date_to)
    by_status = list(qs.values('status').annotate(count=Count('id')))
    by_spec = list(qs.values('doctor__specialization').annotate(count=Count('id')))
    # daily trend last 7 days
    from datetime import timedelta, date as ddate
    today = ddate.today()
    trend = []
    for i in range(6, -1, -1):
        day = today - timedelta(days=i)
        trend.append({'date': day.isoformat(), 'count': Appointment.objects.filter(date=day).count()})
    return Response({
        'total_appointments': qs.count(),
        'pending': qs.filter(status='pending').count(),
        'approved': qs.filter(status='approved').count(),
        'completed': qs.filter(status='completed').count(),
        'total_doctors': Doctor.objects.count(),
        'by_status': by_status,
        'by_specialization': by_spec,
        'trend': trend,
        'today': timezone.now().date().isoformat(),
    })


@api_view(['GET'])
@permission_classes([IsAdminUser])
def export_csv(request):
    import csv, io
    from django.http import HttpResponse
    etype = request.query_params.get('type', 'appointments')
    date_from = request.query_params.get('date_from')
    date_to = request.query_params.get('date_to')
    resp = HttpResponse(content_type='text/csv')
    resp['Content-Disposition'] = f'attachment; filename="{etype}.csv"'
    w = csv.writer(resp)
    if etype == 'patients':
        from apps.patients.models import Patient
        w.writerow(['ID','Username','Email','Phone','Age','Blood','Address','Created'])
        qs = Patient.objects.select_related('user').all()
        for p in qs:
            w.writerow([p.id, p.user.username, p.user.email, p.phone, p.age, p.blood_group, p.address, p.created_at.date()])
    elif etype == 'sos':
        from apps.emergency.models import EmergencyRequest
        w.writerow(['ID','Patient','Phone','Priority','Status','Address','Ambulance','Created'])
        qs = EmergencyRequest.objects.select_related('patient__user','assigned_ambulance').all()
        if date_from: qs = qs.filter(created_at__date__gte=date_from)
        if date_to: qs = qs.filter(created_at__date__lte=date_to)
        for r in qs[:1000]:
            w.writerow([r.id, getattr(r.patient.user,'username','') if r.patient else r.patient_name, r.patient_phone, r.priority, r.status, r.address, getattr(r.assigned_ambulance,'vehicle_number',''), r.created_at.isoformat()])
    else:
        w.writerow(['ID','Patient','Phone','Doctor','Specialization','Date','Slot','Status','Reason','Created'])
        qs = Appointment.objects.select_related('patient__user','doctor','time_slot').all()
        if date_from: qs = qs.filter(date__gte=date_from)
        if date_to: qs = qs.filter(date__lte=date_to)
        for a in qs[:2000]:
            slot = f"{a.time_slot.start_time}-{a.time_slot.end_time}" if a.time_slot else ""
            w.writerow([a.id, a.patient.user.username, a.patient.phone, a.doctor.name, a.doctor.specialization, a.date, slot, a.status, a.reason, a.created_at.isoformat()])
    return resp


@api_view(['POST'])
@permission_classes([IsAdminUser])
def bulk_slots(request):
    doctor_id = request.data.get('doctor')
    date = request.data.get('date')
    start = request.data.get('start_time', '09:00')
    end = request.data.get('end_time', '17:00')
    mins = int(request.data.get('duration', 30))
    if not doctor_id or not date:
        return Response({'error':'doctor and date required'}, status=400)
    try:
        from datetime import datetime as dt, timedelta
        doc = Doctor.objects.get(pk=doctor_id)
        s = dt.strptime(f"{date} {start}", "%Y-%m-%d %H:%M")
        e = dt.strptime(f"{date} {end}", "%Y-%m-%d %H:%M")
        created = 0
        cur = s
        while cur + timedelta(minutes=mins) <= e:
            nxt = cur + timedelta(minutes=mins)
            TimeSlot.objects.get_or_create(doctor=doc, date=date, start_time=cur.time(), end_time=nxt.time(), defaults={'is_booked':False})
            created += 1
            cur = nxt
        return Response({'created': created, 'doctor': doc.name, 'date': date})
    except Exception as ex:
        return Response({'error': str(ex)}, status=400)


@api_view(['GET', 'POST'])
@permission_classes([IsAdminUser])
def staff_list_create(request):
    from django.contrib.auth.models import User
    if request.method == 'GET':
        qs = User.objects.filter(is_staff=True).values('id','username','email','is_superuser','is_active')
        return Response(list(qs))
    username = request.data.get('username')
    password = request.data.get('password')
    email = request.data.get('email','')
    if not username or not password:
        return Response({'error': 'username/password required'}, status=400)
    if User.objects.filter(username=username).exists():
        return Response({'error': 'username exists'}, status=400)
    u = User.objects.create_user(username=username, password=password, email=email)
    u.is_staff = True
    u.save()
    return Response({'id': u.id, 'username': u.username, 'email': u.email})


@api_view(['GET', 'POST'])
@permission_classes([IsAdminUser])
def driver_ambulance_manage(request):
    from apps.emergency.models import Driver, Ambulance
    from django.contrib.auth.models import User
    if request.method == 'GET':
        drivers = list(Driver.objects.select_related('user').values('id','user__username','phone','license_number','rating','shift_status'))
        ambs = list(Ambulance.objects.select_related('driver__user').values('id','vehicle_number','driver__user__username','current_lat','current_lng','is_available'))
        return Response({'drivers': drivers, 'ambulances': ambs})
    # POST create ambulance+driver
    dtype = request.data.get('type','driver')
    if dtype == 'driver':
        username = request.data.get('username')
        phone = request.data.get('phone')
        license_no = request.data.get('license_number')
        if not username or not phone or not license_no:
            return Response({'error':'username/phone/license required'}, status=400)
        if User.objects.filter(username=username).exists():
            return Response({'error':'user exists'}, status=400)
        u = User.objects.create_user(username=username, password=request.data.get('password','driver123'))
        d = Driver.objects.create(user=u, phone=phone, license_number=license_no, rating=request.data.get('rating',5.0))
        return Response({'driver_id': d.id, 'username': username})
    else:
        vehicle = request.data.get('vehicle_number')
        driver_id = request.data.get('driver_id')
        if not vehicle:
            return Response({'error':'vehicle_number required'}, status=400)
        from apps.emergency.models import Driver
        driver = Driver.objects.filter(id=driver_id).first() if driver_id else None
        amb = Ambulance.objects.create(vehicle_number=vehicle, driver=driver, is_available=True)
        return Response({'ambulance_id': amb.id, 'vehicle': vehicle})
