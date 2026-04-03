from django.db import models
from django.utils import timezone


class Building(models.Model):
    BUILDING_TYPES = [
        ('residential', 'Residential'),
        ('school', 'School'),
        ('commercial', 'Commercial'),
        ('government', 'Government'),
        ('industrial', 'Industrial'),
    ]

    name = models.CharField(max_length=200)
    building_type = models.CharField(max_length=50, choices=BUILDING_TYPES)
    address = models.TextField()
    floors = models.PositiveIntegerField(default=1)
    area_sqm = models.FloatField(help_text="Total area in square meters")
    established_year = models.PositiveIntegerField(default=2020)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.get_building_type_display()})"

    class Meta:
        ordering = ['name']


class Sensor(models.Model):
    SENSOR_TYPES = [
        ('smart_meter', 'Smart Meter'),
        ('clamp_sensor', 'Current Clamp Sensor'),
        ('panel_monitor', 'Panel Monitor'),
        ('appliance_monitor', 'Appliance Monitor'),
    ]

    APPLIANCE_TYPES = [
        ('hvac', 'HVAC / Air Conditioning'),
        ('lighting', 'Lighting System'),
        ('elevator', 'Elevator / Lift'),
        ('server_room', 'Server Room'),
        ('kitchen', 'Kitchen Equipment'),
        ('water_heater', 'Water Heater'),
        ('main_panel', 'Main Electrical Panel'),
        ('workshop', 'Workshop Equipment'),
        ('lab_equipment', 'Laboratory Equipment'),
        ('refrigeration', 'Refrigeration'),
    ]

    building = models.ForeignKey(Building, on_delete=models.CASCADE, related_name='sensors')
    name = models.CharField(max_length=200)
    sensor_type = models.CharField(max_length=50, choices=SENSOR_TYPES)
    appliance_type = models.CharField(max_length=50, choices=APPLIANCE_TYPES)
    location_in_building = models.CharField(max_length=200)
    installed_at = models.DateTimeField(default=timezone.now)
    is_active = models.BooleanField(default=True)
    rated_capacity_kw = models.FloatField(help_text="Rated capacity in kilowatts")

    def __str__(self):
        return f"{self.name} @ {self.building.name}"

    class Meta:
        ordering = ['building', 'name']


class EnergyReading(models.Model):
    sensor = models.ForeignKey(Sensor, on_delete=models.CASCADE, related_name='readings')
    timestamp = models.DateTimeField()
    voltage = models.FloatField(help_text="Voltage in Volts")
    current = models.FloatField(help_text="Current in Amperes")
    power_kw = models.FloatField(help_text="Active power in kW")
    reactive_power_kvar = models.FloatField(help_text="Reactive power in kVAR")
    apparent_power_kva = models.FloatField(help_text="Apparent power in kVA")
    power_factor = models.FloatField(help_text="Power factor 0.0 to 1.0")
    energy_kwh = models.FloatField(help_text="Cumulative energy in kWh")
    frequency_hz = models.FloatField(default=60.0)
    temperature_c = models.FloatField(null=True, blank=True, help_text="Sensor temperature")

    def __str__(self):
        return f"{self.sensor.name} at {self.timestamp}"

    class Meta:
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['sensor', 'timestamp']),
            models.Index(fields=['timestamp']),
        ]


class AnomalyRecord(models.Model):
    ANOMALY_TYPES = [
        ('voltage_spike', 'Voltage Spike'),
        ('current_overload', 'Current Overload'),
        ('power_factor_degradation', 'Power Factor Degradation'),
        ('unusual_consumption', 'Unusual Consumption Pattern'),
        ('frequency_deviation', 'Frequency Deviation'),
        ('thermal_runaway', 'Thermal Runaway Risk'),
        ('harmonic_distortion', 'Harmonic Distortion'),
        ('ground_fault', 'Ground Fault Detected'),
    ]

    SEVERITY_LEVELS = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('critical', 'Critical'),
    ]

    STATUS_CHOICES = [
        ('open', 'Open'),
        ('acknowledged', 'Acknowledged'),
        ('resolved', 'Resolved'),
        ('false_positive', 'False Positive'),
    ]

    sensor = models.ForeignKey(Sensor, on_delete=models.CASCADE, related_name='anomalies')
    reading = models.ForeignKey(EnergyReading, on_delete=models.SET_NULL, null=True, blank=True)
    anomaly_type = models.CharField(max_length=50, choices=ANOMALY_TYPES)
    severity = models.CharField(max_length=20, choices=SEVERITY_LEVELS)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='open')
    detected_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    description = models.TextField()
    measured_value = models.FloatField(help_text="The anomalous measured value")
    threshold_value = models.FloatField(help_text="The threshold that was exceeded")
    alert_sent = models.BooleanField(default=False)
    alert_sent_at = models.DateTimeField(null=True, blank=True)
    energy_saved_kwh = models.FloatField(default=0.0, help_text="Energy saved after alert resolution")

    def __str__(self):
        return f"{self.get_anomaly_type_display()} - {self.sensor} [{self.severity}]"

    class Meta:
        ordering = ['-detected_at']
