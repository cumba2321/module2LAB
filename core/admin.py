from django.contrib import admin
from .models import Building, Sensor, EnergyReading, AnomalyRecord


@admin.register(Building)
class BuildingAdmin(admin.ModelAdmin):
    list_display = ['name', 'building_type', 'floors', 'area_sqm', 'established_year']
    list_filter = ['building_type']
    search_fields = ['name', 'address']


@admin.register(Sensor)
class SensorAdmin(admin.ModelAdmin):
    list_display = ['name', 'building', 'sensor_type', 'appliance_type', 'rated_capacity_kw', 'is_active']
    list_filter = ['sensor_type', 'appliance_type', 'is_active', 'building']
    search_fields = ['name', 'building__name']


@admin.register(EnergyReading)
class EnergyReadingAdmin(admin.ModelAdmin):
    list_display = ['sensor', 'timestamp', 'power_kw', 'voltage', 'current', 'power_factor']
    list_filter = ['sensor__building', 'sensor']
    date_hierarchy = 'timestamp'
    ordering = ['-timestamp']


@admin.register(AnomalyRecord)
class AnomalyRecordAdmin(admin.ModelAdmin):
    list_display = ['sensor', 'anomaly_type', 'severity', 'status', 'detected_at', 'alert_sent', 'energy_saved_kwh']
    list_filter = ['anomaly_type', 'severity', 'status', 'alert_sent']
    date_hierarchy = 'detected_at'
    ordering = ['-detected_at']
