from rest_framework import serializers
from .models import Driver, Ambulance, EmergencyRequest


class DriverSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)

    class Meta:
        model = Driver
        fields = ['id', 'username', 'phone', 'license_number', 'rating', 'shift_status']


class AmbulanceSerializer(serializers.ModelSerializer):
    driver_name = serializers.CharField(source='driver.user.username', read_only=True, default='')
    driver_phone = serializers.CharField(source='driver.phone', read_only=True, default='')
    driver_id = serializers.IntegerField(source='driver.id', read_only=True, default=None)

    class Meta:
        model = Ambulance
        fields = ['id', 'driver', 'driver_id', 'driver_name', 'driver_phone', 'vehicle_number', 'current_lat', 'current_lng',
                  'is_available', 'last_location_update']


class EmergencyRequestSerializer(serializers.ModelSerializer):
    ambulance_number = serializers.SerializerMethodField()
    ambulance_id = serializers.SerializerMethodField()
    # driver info via ambulance.driver
    driver_id = serializers.SerializerMethodField()
    driver_name = serializers.SerializerMethodField()
    driver_phone = serializers.SerializerMethodField()
    driver_license = serializers.SerializerMethodField()
    driver_rating = serializers.SerializerMethodField()
    ambulance_lat = serializers.SerializerMethodField()
    ambulance_lng = serializers.SerializerMethodField()

    class Meta:
        model = EmergencyRequest
        fields = ['id', 'patient', 'patient_name', 'patient_phone', 'location_lat', 'location_lng',
                  'address', 'priority', 'assigned_ambulance', 'ambulance_number', 'ambulance_id',
                  'ambulance_lat', 'ambulance_lng',
                  'driver_id', 'driver_name', 'driver_phone', 'driver_license', 'driver_rating',
                  'status', 'created_at', 'resolved_at']

    def _on_the_way(self, obj):
        return obj.status in ['assigned','in_progress'] and obj.assigned_ambulance and obj.assigned_ambulance.driver

    def _is_admin(self):
        req = self.context.get('request')
        return bool(req and req.user.is_authenticated and req.user.is_staff)

    def get_driver_id(self, obj):
        if not self._on_the_way(obj) or not self._is_admin():
            return None
        try:
            return obj.assigned_ambulance.driver.id if obj.assigned_ambulance and obj.assigned_ambulance.driver else None
        except: return None
    def get_driver_name(self, obj):
        if not self._on_the_way(obj) or not self._is_admin():
            return ''
        try:
            return obj.assigned_ambulance.driver.user.username if obj.assigned_ambulance and obj.assigned_ambulance.driver and obj.assigned_ambulance.driver.user else ''
        except: return ''
    def get_driver_phone(self, obj):
        if not self._on_the_way(obj) or not self._is_admin():
            return ''
        try:
            return obj.assigned_ambulance.driver.phone if obj.assigned_ambulance and obj.assigned_ambulance.driver else ''
        except: return ''
    def get_driver_license(self, obj):
        if not self._on_the_way(obj) or not self._is_admin():
            return ''
        try:
            return obj.assigned_ambulance.driver.license_number if obj.assigned_ambulance and obj.assigned_ambulance.driver else ''
        except: return ''
    def get_driver_rating(self, obj):
        if not self._on_the_way(obj) or not self._is_admin():
            return ''
        try:
            return str(obj.assigned_ambulance.driver.rating) if obj.assigned_ambulance and obj.assigned_ambulance.driver else ''
        except: return ''
    def get_ambulance_lat(self, obj):
        if not self._on_the_way(obj) or not self._is_admin():
            return None
        try:
            return str(obj.assigned_ambulance.current_lat) if obj.assigned_ambulance and obj.assigned_ambulance.current_lat else None
        except: return None
    def get_ambulance_lng(self, obj):
        if not self._on_the_way(obj) or not self._is_admin():
            return None
        try:
            return str(obj.assigned_ambulance.current_lng) if obj.assigned_ambulance and obj.assigned_ambulance.current_lng else None
        except: return None
    def get_ambulance_number(self, obj):
        if not self._on_the_way(obj) or not self._is_admin():
            return ''
        try:
            return obj.assigned_ambulance.vehicle_number if obj.assigned_ambulance else ''
        except: return ''
    def get_ambulance_id(self, obj):
        if not self._on_the_way(obj) or not self._is_admin():
            return None
        try:
            return obj.assigned_ambulance.id if obj.assigned_ambulance else None
        except: return None
