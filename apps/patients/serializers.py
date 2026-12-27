from rest_framework import serializers
from .models import Patient, Appointment


class PatientSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)
    email = serializers.CharField(source='user.email', read_only=True)

    class Meta:
        model = Patient
        fields = ['id', 'username', 'email', 'phone', 'age', 'blood_group', 'address', 'medical_history', 'created_at']


class AppointmentSerializer(serializers.ModelSerializer):
    doctor_name = serializers.CharField(source='doctor.name', read_only=True)
    specialization = serializers.CharField(source='doctor.specialization', read_only=True)
    patient_name = serializers.CharField(source='patient.user.username', read_only=True)
    patient_phone = serializers.CharField(source='patient.phone', read_only=True)
    patient_age = serializers.IntegerField(source='patient.age', read_only=True)
    patient_blood_group = serializers.CharField(source='patient.blood_group', read_only=True)
    patient_address = serializers.CharField(source='patient.address', read_only=True)
    patient_medical_history = serializers.JSONField(source='patient.medical_history', read_only=True)
    slot_start = serializers.TimeField(source='time_slot.start_time', read_only=True)
    slot_end = serializers.TimeField(source='time_slot.end_time', read_only=True)

    def validate_date(self, value):
        from datetime import date as ddate
        if value < ddate.today():
            raise serializers.ValidationError("Past date not allowed.")
        # holiday check
        try:
            from apps.admin_panel.models import Holiday
            if Holiday.objects.filter(date=value).exists():
                raise serializers.ValidationError("Hospital closed on holiday — choose another date.")
        except Exception:
            pass
        return value

    def validate(self, attrs):
        # slot must belong to doctor if both given
        doc = attrs.get('doctor')
        slot = attrs.get('time_slot')
        if doc and slot and hasattr(slot, 'doctor_id') and slot.doctor_id != doc.id:
            raise serializers.ValidationError({'time_slot': 'Slot does not belong to selected doctor.'})
        return attrs

    class Meta:
        model = Appointment
        fields = ['id', 'patient', 'patient_name', 'patient_phone', 'patient_age',
              'patient_blood_group', 'patient_address', 'patient_medical_history',
              'doctor', 'doctor_name', 'specialization',
                  'date', 'time_slot', 'slot_start', 'slot_end', 'reason', 'status',
                  'notification_sent', 'created_at']
        read_only_fields = ['status', 'notification_sent', 'created_at']
        extra_kwargs = {'patient': {'required': False, 'allow_null': True}}
