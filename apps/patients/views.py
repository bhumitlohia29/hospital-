from django.shortcuts import render, get_object_or_404
from django.contrib.auth.models import User
from django.db.models import Count
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.exceptions import ValidationError

from .models import Patient, Appointment
from .serializers import PatientSerializer, AppointmentSerializer
from apps.admin_panel.models import Doctor, TimeSlot


# ---------- Web pages (mobile-first) ----------
def home(request):
    doctors = Doctor.objects.filter(is_available=True)[:20]
    return render(request, 'patient_dashboard.html', {'doctors': doctors})


def landing(request):
    doctors = Doctor.objects.filter(is_available=True)[:12]
    return render(request, 'landing.html', {'doctors': doctors})


def patient_landing(request):
    doctors = Doctor.objects.filter(is_available=True)[:12]
    from apps.admin_panel.models import Service
    services = Service.objects.all()[:8]
    return render(request, 'patient_landing.html', {'doctors': doctors, 'services': services})


def emergency_landing(request):
    doctors = Doctor.objects.filter(is_available=True)[:6]
    from apps.emergency.models import Ambulance
    ambulances = Ambulance.objects.select_related('driver__user').all()[:6]
    return render(request, 'emergency_landing.html', {'doctors': doctors, 'ambulances': ambulances})


def patient_dashboard(request):
    doctors = Doctor.objects.filter(is_available=True)[:20]
    is_staff = request.user.is_authenticated and request.user.is_staff
    # Appointments: staff sees all, patient sees own only
    if is_staff:
        appointments = Appointment.objects.select_related('doctor', 'time_slot').order_by('-created_at')[:20]
        from datetime import date as _date
        today = _date.today()
        current = Appointment.objects.filter(date=today, status='in_progress').select_related('doctor','patient__user','time_slot').first()
        if not current:
            current = Appointment.objects.filter(date=today, status='approved').select_related('doctor','patient__user','time_slot').order_by('time_slot__start_time','created_at').first()
        next_appt = Appointment.objects.filter(date=today, status__in=['pending','approved']).exclude(pk=getattr(current,'pk',0)).select_related('doctor','patient__user','time_slot').order_by('created_at').first()
    else:
        # non-staff: only own appointments if logged in with patient profile
        if request.user.is_authenticated and hasattr(request.user, 'patient_profile'):
            appointments = Appointment.objects.filter(patient=request.user.patient_profile).select_related('doctor','time_slot').order_by('-created_at')[:20]
        else:
            appointments = Appointment.objects.none()
        current = None
        next_appt = None
    return render(request, 'patient_dashboard.html', {'appointments': appointments, 'doctors': doctors, 'current_patient': current, 'next_patient': next_appt})


def profile_page(request):
    if not request.user.is_authenticated:
        from django.shortcuts import redirect
        return redirect('/login/?next=/profile/')
    return render(request, 'profile.html')


def invoice_page(request, pk):
    appt = get_object_or_404(Appointment.objects.select_related('doctor','patient__user','time_slot'), pk=pk)
    # only owner or staff
    if request.user.is_authenticated and not request.user.is_staff and hasattr(request.user,'patient_profile'):
        if appt.patient_id != request.user.patient_profile.id:
            return render(request, '403.html', status=403)
    elif not request.user.is_authenticated:
        from django.shortcuts import redirect
        return redirect(f'/login/?next=/invoice/{pk}/')
    fee = appt.doctor.consultation_fee if appt.doctor else 500
    return render(request, 'invoice.html', {'appt': appt, 'fee': fee})


# ---------- APIs ----------
def _validate_phone(phone):
    import re
    return bool(re.match(r'^[6-9]\d{9}$', phone))

def _validate_email(email):
    import re
    return bool(re.match(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', email))

class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        username = request.data.get('username')
        password = request.data.get('password')
        phone = request.data.get('phone')
        email = request.data.get('email', '')
        if not all([username, password, phone]):
            return Response({'error': 'username, password, phone required'}, status=400)
        if not _validate_phone(phone):
            return Response({'error': 'Phone must be 10 digits starting with 6-9'}, status=400)
        if not _validate_email(email):
            return Response({'error': 'Invalid email format'}, status=400)
        if User.objects.filter(username=username).exists():
            return Response({'error': 'username exists'}, status=400)
        if User.objects.filter(email=email).exists():
            return Response({'error': 'email exists'}, status=400)
        user = User.objects.create_user(username=username, password=password, email=email)
        patient = Patient.objects.create(
            user=user, phone=phone,
            age=max(1, min(150, request.data.get('age', 0))),
            blood_group=request.data.get('blood_group', ''),
            address=request.data.get('address', ''),
        )
        return Response(PatientSerializer(patient).data, status=201)


class AppointmentListCreate(generics.ListCreateAPIView):
    serializer_class = AppointmentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = Appointment.objects.select_related('doctor', 'patient__user', 'time_slot').all()
        if self.request.user.is_authenticated and hasattr(self.request.user, 'patient_profile'):
            # Authenticated patients see own; staff sees all via ?all=1
            if self.request.query_params.get('all') != '1' or not self.request.user.is_staff:
                return qs.filter(patient=self.request.user.patient_profile)
        patient_id = self.request.query_params.get('patient')
        if patient_id:
            qs = qs.filter(patient_id=patient_id)
        return qs.order_by('-created_at')

    def perform_create(self, serializer):
        from django.db.models import F
        patient = getattr(self.request.user, 'patient_profile', None)
        if not patient:
            patient = Patient.objects.create(user=self.request.user, phone='9999999999', age=30)
        slot = serializer.validated_data.get('time_slot')
        if slot:
            slot = TimeSlot.objects.select_for_update().get(pk=slot.pk)
            if slot.is_booked:
                raise ValidationError({'time_slot': 'This time slot is already booked. Please choose another.'})
            # holiday double-check
            try:
                from apps.admin_panel.models import Holiday
                if Holiday.objects.filter(date=serializer.validated_data.get('date')).exists():
                    raise ValidationError({'date': 'Holiday — booking closed.'})
            except ValidationError:
                raise
            except: pass
            serializer.save(patient=patient, time_slot=slot)
            slot.is_booked = True
            slot.save(update_fields=['is_booked'])
        else:
            serializer.save(patient=patient)


class AppointmentUpdate(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request, pk):
        appt = get_object_or_404(Appointment, pk=pk)
        # Patients can only update their own; staff can update any
        is_staff = request.user.is_authenticated and request.user.is_staff
        patient_id = getattr(request.user, 'patient_profile', None)
        if not is_staff and patient_id and appt.patient_id != patient_id:
            return Response({'error': 'Not your appointment'}, status=403)
        action = request.data.get('action', '')
        if action == 'cancel':
            appt.status = 'cancelled'
        elif action == 'reschedule':
            appt.date = request.data.get('date', appt.date)
            slot_id = request.data.get('time_slot')
            if slot_id:
                appt.time_slot_id = slot_id
        elif action in ['in_progress','approved','completed']:
            appt.status = action
        else:
            # generic partial update
            for f in ['date', 'reason', 'time_slot', 'status']:
                if f in request.data:
                    setattr(appt, f if f != 'time_slot' else 'time_slot_id', request.data[f])
        appt.save()
        return Response(AppointmentSerializer(appt).data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def pay_appointment(request, pk):
    appt = get_object_or_404(Appointment, pk=pk)
    is_staff = request.user.is_staff
    pid = getattr(getattr(request.user,'patient_profile',None),'id',None)
    if not is_staff and pid and appt.patient_id != pid:
        return Response({'error':'Not your appointment'}, status=403)
    # dummy Razorpay/Stripe flow — mark paid flag via notification
    try:
        from apps.notifications.services import create_in_app_notification
        create_in_app_notification(appt.patient.user, f"Payment ₹{appt.doctor.consultation_fee} received for Dr. {appt.doctor.name} on {appt.date} — Invoice /invoice/{appt.id}/", ntype='in_app')
    except: pass
    return Response({'status':'paid','invoice':f'/invoice/{appt.id}/','amount': appt.doctor.consultation_fee if appt.doctor else 500})


@api_view(['GET', 'PUT'])
@permission_classes([IsAuthenticated])
def patient_profile_api(request):
    patient, _ = Patient.objects.get_or_create(user=request.user, defaults={'phone':'9999999999','age':30})
    if request.method == 'GET':
        return Response(PatientSerializer(patient).data)
    # PUT - update
    data = request.data
    if 'phone' in data:
        if not _validate_phone(str(data['phone'])):
            return Response({'error':'Invalid phone'}, status=400)
        if Patient.objects.exclude(pk=patient.pk).filter(phone=data['phone']).exists():
            return Response({'error':'Phone already exists'}, status=400)
        patient.phone = data['phone']
    if 'age' in data:
        try:
            v = int(data['age'])
            patient.age = max(1, min(150, v))
        except: pass
    if 'blood_group' in data:
        patient.blood_group = str(data['blood_group'])[:5]
    if 'address' in data:
        patient.address = str(data['address'])
    if 'email' in data:
        em = str(data['email'])
        if em and not _validate_email(em):
            return Response({'error':'Invalid email'}, status=400)
        if em and User.objects.exclude(pk=request.user.pk).filter(email=em).exists():
            return Response({'error':'Email already used'}, status=400)
        request.user.email = em
        request.user.save(update_fields=['email'])
    if 'password' in data and str(data['password']).strip():
        if len(str(data['password'])) < 6:
            return Response({'error':'Password too short (min 6)'}, status=400)
        request.user.set_password(str(data['password']))
        request.user.save(update_fields=['password'])
    patient.save()
    return Response(PatientSerializer(patient).data)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def current_patient_api(request):
    # Patient info is admin-only; guests/non-staff get limited
    is_staff = request.user.is_authenticated and request.user.is_staff
    if not is_staff:
        # hide queue, only return null to prevent leaking patient names
        return Response({'current': None, 'next': None, 'queue': [], 'today': __import__('datetime').date.today().isoformat(), 'private': True})
    from datetime import date as _date
    today = _date.today()
    current = Appointment.objects.filter(date=today, status='in_progress').select_related('doctor','patient__user','time_slot').first()
    if not current:
        current = Appointment.objects.filter(date=today, status='approved').select_related('doctor','patient__user','time_slot').order_by('time_slot__start_time','created_at').first()
    queue = Appointment.objects.filter(date=today, status__in=['pending','approved']).exclude(pk=getattr(current,'pk',0)).select_related('doctor','patient__user','time_slot').order_by('created_at')[:5]
    data = {
        'current': AppointmentSerializer(current).data if current else None,
        'next': AppointmentSerializer(queue[0]).data if queue else None,
        'queue': AppointmentSerializer(queue, many=True).data,
        'today': today.isoformat(),
    }
    return Response(data)
