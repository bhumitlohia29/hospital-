from django.shortcuts import render, get_object_or_404
from django.utils import timezone
from rest_framework import generics
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated, IsAdminUser
from rest_framework.response import Response

from .models import EmergencyRequest, Ambulance, Driver
from .serializers import EmergencyRequestSerializer, AmbulanceSerializer, DriverSerializer

def sos_page(request):
    return render(request, 'emergency_sos.html')


def emergency_map(request):
    reqs = EmergencyRequest.objects.order_by('-created_at')[:50]
    ambulances = Ambulance.objects.all()
    return render(request, 'emergency_map.html', {'requests': reqs, 'ambulances': ambulances})


from django.contrib.auth.decorators import login_required

def _staff_required(view_func):
    @login_required(login_url='/login/')
    def _w(request, *args, **kwargs):
        if not request.user.is_staff and not request.user.is_superuser:
            return render(request, '403.html', status=403)
        return view_func(request, *args, **kwargs)
    return _w


@_staff_required
def driver_dashboard(request):
    assignments = EmergencyRequest.objects.exclude(status__in=['completed', 'cancelled']).order_by('-created_at')[:30]
    ambulances = Ambulance.objects.select_related('driver__user').all()
    return render(request, 'driver_dashboard.html', {'assignments': assignments, 'ambulances': ambulances})


class EmergencyRequestListCreate(generics.ListCreateAPIView):
    serializer_class = EmergencyRequestSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        qs = EmergencyRequest.objects.order_by('-created_at')
        s = self.request.query_params.get('status')
        if s:
            qs = qs.filter(status=s)
        return qs[:200]


def _notify_patient(req, title, msg):
    try:
        from apps.notifications.services import send_sms, send_email, create_in_app_notification
        # In-app always
        if req.patient and req.patient.user:
            create_in_app_notification(req.patient.user, f"{title}: {msg}", ntype='in_app')
            # email if exists
            email = getattr(req.patient.user, 'email', '')
            if email:
                send_email(email, title, f"<p>{msg}</p><p>Driver: {req.assigned_ambulance.driver.user.username if req.assigned_ambulance and req.assigned_ambulance.driver else ''} • Ambulance {req.assigned_ambulance.vehicle_number if req.assigned_ambulance else ''}</p>")
        # SMS if phone
        phone = req.patient_phone or (req.patient.phone if req.patient else '')
        if phone:
            send_sms(phone, f"{title} - {msg} | Ambulance {req.assigned_ambulance.vehicle_number if req.assigned_ambulance else ''} Track: /sos/")
    except Exception:
        pass

@api_view(['PUT'])
@permission_classes([IsAdminUser])
def assign_ambulance(request, pk):
    req = get_object_or_404(EmergencyRequest, pk=pk)
    amb_id = request.data.get('ambulance_id')
    amb = get_object_or_404(Ambulance, pk=amb_id)
    req.assigned_ambulance = amb
    req.status = 'assigned'
    req.save(update_fields=['assigned_ambulance', 'status'])
    amb.is_available = False
    amb.save(update_fields=['is_available'])
    _notify_patient(req, "Driver Assigned", f"Driver {amb.driver.user.username if amb.driver else ''} on the way to {req.address}. Ambulance {amb.vehicle_number} live location active.")
    return Response(EmergencyRequestSerializer(req).data)


@api_view(['GET'])
@permission_classes([AllowAny])
def ambulance_location(request, pk):
    amb = get_object_or_404(Ambulance, pk=pk)
    return Response(AmbulanceSerializer(amb).data)


@api_view(['GET'])
@permission_classes([AllowAny])
def driver_assignments(request):
    driver_id = request.query_params.get('driver')
    qs = EmergencyRequest.objects.order_by('-created_at')
    if driver_id:
        qs = qs.filter(assigned_ambulance__driver_id=driver_id)
    else:
        qs = qs.exclude(status__in=['completed', 'cancelled'])
    return Response(EmergencyRequestSerializer(qs[:50], many=True).data)


@api_view(['PUT'])
@permission_classes([IsAuthenticated])
def update_assignment_status(request, pk):
    req = get_object_or_404(EmergencyRequest, pk=pk)
    new_status = request.data.get('status', 'in_progress')
    old = req.status
    req.status = new_status
    if new_status == 'completed':
        req.resolved_at = timezone.now()
        req.save(update_fields=['status', 'resolved_at'])
        if req.assigned_ambulance:
            req.assigned_ambulance.is_available = True
            req.assigned_ambulance.save(update_fields=['is_available'])
        _notify_patient(req, "Driver Reached - Completed", f"SOS #{req.id} completed. Ambulance {req.assigned_ambulance.vehicle_number if req.assigned_ambulance else ''} done.")
    else:
        req.save(update_fields=['status'])
        if new_status == 'in_progress' and old != 'in_progress':
            loc = f" {req.assigned_ambulance.current_lat},{req.assigned_ambulance.current_lng}" if req.assigned_ambulance and req.assigned_ambulance.current_lat else ""
            _notify_patient(req, "Driver is on the way", f"Driver {req.assigned_ambulance.driver.user.username if req.assigned_ambulance and req.assigned_ambulance.driver else ''} is gone to {req.address}.{loc} Live track: /sos/")
    return Response(EmergencyRequestSerializer(req).data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def update_driver_location(request):
    amb_id = request.data.get('ambulance_id')
    lat = request.data.get('lat')
    lng = request.data.get('lng')
    amb = get_object_or_404(Ambulance, pk=amb_id)
    amb.current_lat = lat
    amb.current_lng = lng
    amb.save(update_fields=['current_lat', 'current_lng', 'last_location_update'])
    # also push live update to patient via notification throttled
    try:
        # find active SOS for this ambulance
        req = EmergencyRequest.objects.filter(assigned_ambulance=amb, status__in=['assigned','in_progress']).first()
        if req:
            from apps.notifications.services import create_in_app_notification
            if req.patient and req.patient.user:
                # create light notification (optional, not spamming)
                pass
    except: pass
    return Response(AmbulanceSerializer(amb).data)
