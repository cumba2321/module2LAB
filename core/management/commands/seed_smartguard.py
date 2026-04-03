"""
Management command: seed_smartguard
Populates the database with:
  - 3+ Buildings (residential, school, commercial)
  - 2+ Sensors per building
  - 100+ Energy readings per sensor
  - 10+ Anomaly records
"""

import random
from datetime import timedelta
from django.core.management.base import BaseCommand
from django.utils import timezone
from core.models import Building, Sensor, EnergyReading, AnomalyRecord


# ──────────────────────────────────────────────
# Seed configuration
# ──────────────────────────────────────────────
BUILDINGS_DATA = [
    {
        "name": "Sunrise Residential Complex",
        "building_type": "residential",
        "address": "123 Mango Street, Davao City, Philippines",
        "floors": 3,
        "area_sqm": 850.0,
        "established_year": 2015,
    },
    {
        "name": "Davao Science High School",
        "building_type": "school",
        "address": "456 Acacia Avenue, Davao City, Philippines",
        "floors": 4,
        "area_sqm": 3200.0,
        "established_year": 1998,
    },
    {
        "name": "Metro Commercial Center",
        "building_type": "commercial",
        "address": "789 Roxas Boulevard, Davao City, Philippines",
        "floors": 6,
        "area_sqm": 7500.0,
        "established_year": 2010,
    },
    {
        "name": "City Hall Annex Building",
        "building_type": "government",
        "address": "1 City Hall Drive, Davao City, Philippines",
        "floors": 5,
        "area_sqm": 4200.0,
        "established_year": 2005,
    },
]

SENSORS_DATA = {
    "residential": [
        {"name": "Main Panel Monitor", "sensor_type": "panel_monitor", "appliance_type": "main_panel",
         "location": "Ground Floor Electrical Room", "rated_kw": 15.0},
        {"name": "HVAC Sensor", "sensor_type": "clamp_sensor", "appliance_type": "hvac",
         "location": "Rooftop AC Unit", "rated_kw": 5.5},
        {"name": "Water Heater Monitor", "sensor_type": "appliance_monitor", "appliance_type": "water_heater",
         "location": "Utility Room", "rated_kw": 3.0},
    ],
    "school": [
        {"name": "Admin Building Panel", "sensor_type": "smart_meter", "appliance_type": "main_panel",
         "location": "Admin Wing - Ground Floor", "rated_kw": 50.0},
        {"name": "Laboratory Equipment Sensor", "sensor_type": "clamp_sensor", "appliance_type": "lab_equipment",
         "location": "Science Lab - 2nd Floor", "rated_kw": 12.0},
        {"name": "Lighting System Monitor", "sensor_type": "appliance_monitor", "appliance_type": "lighting",
         "location": "Main Corridor Panel", "rated_kw": 8.0},
        {"name": "Kitchen Equipment Sensor", "sensor_type": "appliance_monitor", "appliance_type": "kitchen",
         "location": "School Canteen", "rated_kw": 10.0},
    ],
    "commercial": [
        {"name": "Mall Main Smart Meter", "sensor_type": "smart_meter", "appliance_type": "main_panel",
         "location": "Basement Electrical Room", "rated_kw": 200.0},
        {"name": "Elevator Bank A Sensor", "sensor_type": "clamp_sensor", "appliance_type": "elevator",
         "location": "Elevator Shaft A", "rated_kw": 22.0},
        {"name": "Server Room Monitor", "sensor_type": "panel_monitor", "appliance_type": "server_room",
         "location": "IT Room - 3rd Floor", "rated_kw": 30.0},
        {"name": "Central HVAC Monitor", "sensor_type": "clamp_sensor", "appliance_type": "hvac",
         "location": "Rooftop Plant Room", "rated_kw": 75.0},
        {"name": "Refrigeration Cluster", "sensor_type": "appliance_monitor", "appliance_type": "refrigeration",
         "location": "Supermarket Wing", "rated_kw": 40.0},
    ],
    "government": [
        {"name": "Main Building Panel", "sensor_type": "smart_meter", "appliance_type": "main_panel",
         "location": "Ground Floor - Electrical Room", "rated_kw": 80.0},
        {"name": "Central AC Sensor", "sensor_type": "clamp_sensor", "appliance_type": "hvac",
         "location": "Mechanical Room - Basement", "rated_kw": 35.0},
        {"name": "Workshop Equipment", "sensor_type": "appliance_monitor", "appliance_type": "workshop",
         "location": "Maintenance Workshop", "rated_kw": 15.0},
    ],
}

# Typical load profiles (hour-of-day multipliers) per building type
LOAD_PROFILES = {
    "residential": [0.3, 0.2, 0.2, 0.2, 0.3, 0.5, 0.8, 0.9, 0.7, 0.6, 0.6, 0.7,
                    0.7, 0.6, 0.5, 0.6, 0.8, 1.0, 1.0, 0.9, 0.8, 0.7, 0.5, 0.4],
    "school":      [0.1, 0.1, 0.1, 0.1, 0.1, 0.2, 0.4, 0.7, 1.0, 1.0, 0.9, 0.8,
                    0.9, 1.0, 0.9, 0.8, 0.5, 0.3, 0.2, 0.2, 0.1, 0.1, 0.1, 0.1],
    "commercial":  [0.2, 0.2, 0.2, 0.2, 0.2, 0.3, 0.5, 0.7, 0.9, 1.0, 1.0, 1.0,
                    1.0, 1.0, 1.0, 0.9, 0.9, 0.8, 0.6, 0.4, 0.3, 0.3, 0.2, 0.2],
    "government":  [0.1, 0.1, 0.1, 0.1, 0.1, 0.2, 0.3, 0.6, 0.9, 1.0, 1.0, 0.9,
                    0.8, 1.0, 1.0, 0.9, 0.7, 0.4, 0.2, 0.1, 0.1, 0.1, 0.1, 0.1],
    "industrial":  [0.6, 0.6, 0.6, 0.6, 0.6, 0.7, 0.8, 0.9, 1.0, 1.0, 1.0, 0.9,
                    0.8, 1.0, 1.0, 1.0, 0.9, 0.8, 0.7, 0.6, 0.6, 0.6, 0.6, 0.6],
}


def gauss_clamp(mean, std, lo, hi):
    return max(lo, min(hi, random.gauss(mean, std)))


def generate_readings(sensor, num_readings=120):
    """Generate realistic energy readings for a sensor."""
    readings = []
    now = timezone.now()
    # Spread readings over the last 30 days
    start = now - timedelta(days=30)
    interval_minutes = int((30 * 24 * 60) / num_readings)

    profile = LOAD_PROFILES.get(sensor.building.building_type, LOAD_PROFILES["commercial"])
    rated_kw = sensor.rated_capacity_kw
    cumulative_kwh = random.uniform(100, 500)

    for i in range(num_readings):
        ts = start + timedelta(minutes=i * interval_minutes + random.randint(-5, 5))
        hour = ts.hour
        load_factor = profile[hour] * gauss_clamp(1.0, 0.15, 0.5, 1.5)

        power_kw = gauss_clamp(rated_kw * load_factor * 0.7, rated_kw * 0.1, 0.1, rated_kw * 1.3)
        power_factor = gauss_clamp(0.88, 0.06, 0.6, 1.0)
        apparent_kva = power_kw / max(power_factor, 0.1)
        reactive_kvar = (apparent_kva ** 2 - power_kw ** 2) ** 0.5 if apparent_kva > power_kw else 0.0
        voltage = gauss_clamp(220.0, 5.0, 195.0, 245.0)
        current = (apparent_kva * 1000) / max(voltage, 1)
        freq = gauss_clamp(60.0, 0.2, 59.0, 61.0)
        temp = gauss_clamp(35.0, 4.0, 20.0, 55.0)
        cumulative_kwh += power_kw * (interval_minutes / 60.0)

        readings.append(EnergyReading(
            sensor=sensor,
            timestamp=ts,
            voltage=round(voltage, 2),
            current=round(current, 3),
            power_kw=round(power_kw, 3),
            reactive_power_kvar=round(reactive_kvar, 3),
            apparent_power_kva=round(apparent_kva, 3),
            power_factor=round(power_factor, 3),
            energy_kwh=round(cumulative_kwh, 3),
            frequency_hz=round(freq, 2),
            temperature_c=round(temp, 1),
        ))
    return readings


def generate_anomalies(sensors, min_count=12):
    """Generate anomaly records spread across sensors."""
    anomalies = []
    anomaly_configs = [
        {
            "type": "voltage_spike", "severity": "high",
            "desc": "Voltage rose sharply above safe operating range. Risk of equipment damage.",
            "measured": random.uniform(245, 270), "threshold": 240.0,
        },
        {
            "type": "current_overload", "severity": "critical",
            "desc": "Current draw exceeded rated capacity. Immediate risk of breaker trip or fire.",
            "measured": random.uniform(1.1, 1.4), "threshold": 1.0,  # ratio
        },
        {
            "type": "power_factor_degradation", "severity": "medium",
            "desc": "Power factor dropped below acceptable limit indicating reactive load buildup.",
            "measured": random.uniform(0.55, 0.70), "threshold": 0.75,
        },
        {
            "type": "unusual_consumption", "severity": "medium",
            "desc": "Energy consumption 40%+ above baseline for this time period.",
            "measured": random.uniform(1.4, 2.0), "threshold": 1.3,  # multiplier
        },
        {
            "type": "frequency_deviation", "severity": "low",
            "desc": "Grid frequency deviation detected outside ±0.5 Hz tolerance.",
            "measured": random.uniform(58.5, 59.0), "threshold": 59.5,
        },
        {
            "type": "thermal_runaway", "severity": "critical",
            "desc": "Sensor temperature rising rapidly. Possible insulation failure or overheating.",
            "measured": random.uniform(68, 85), "threshold": 65.0,
        },
        {
            "type": "harmonic_distortion", "severity": "medium",
            "desc": "High harmonic distortion detected. May degrade equipment lifespan.",
            "measured": random.uniform(8.5, 15.0), "threshold": 8.0,
        },
        {
            "type": "ground_fault", "severity": "critical",
            "desc": "Ground fault current detected. Potential shock hazard.",
            "measured": random.uniform(30, 80), "threshold": 6.0,  # mA
        },
    ]

    now = timezone.now()
    statuses = ['open', 'acknowledged', 'resolved', 'resolved', 'resolved', 'false_positive']

    sensor_pool = list(sensors) * 3  # repeat pool so we can draw enough
    random.shuffle(sensor_pool)

    for idx in range(max(min_count, 15)):
        sensor = sensor_pool[idx % len(sensor_pool)]
        config = anomaly_configs[idx % len(anomaly_configs)]
        detected = now - timedelta(days=random.randint(0, 28), hours=random.randint(0, 23))
        status = random.choice(statuses)
        resolved_at = None
        energy_saved = 0.0
        if status == 'resolved':
            resolved_at = detected + timedelta(hours=random.randint(1, 48))
            energy_saved = round(random.uniform(0.5, 25.0), 2)

        alert_sent = random.random() > 0.15
        alert_time = detected + timedelta(minutes=random.randint(1, 10)) if alert_sent else None

        anomalies.append(AnomalyRecord(
            sensor=sensor,
            anomaly_type=config["type"],
            severity=config["severity"],
            status=status,
            detected_at=detected,
            resolved_at=resolved_at,
            description=config["desc"],
            measured_value=round(config["measured"], 3),
            threshold_value=config["threshold"],
            alert_sent=alert_sent,
            alert_sent_at=alert_time,
            energy_saved_kwh=energy_saved,
        ))
    return anomalies


class Command(BaseCommand):
    help = "Seed SmartGuard IoT database with simulated data"

    def handle(self, *args, **options):
        self.stdout.write(self.style.WARNING("🔄 Clearing existing data..."))
        AnomalyRecord.objects.all().delete()
        EnergyReading.objects.all().delete()
        Sensor.objects.all().delete()
        Building.objects.all().delete()

        # ── Buildings ──────────────────────────────
        self.stdout.write("🏢 Creating buildings...")
        buildings = []
        for bd in BUILDINGS_DATA:
            b = Building.objects.create(**{k: v for k, v in bd.items()
                                           if k != 'address'} | {"address": bd["address"]})
            buildings.append(b)
        self.stdout.write(self.style.SUCCESS(f"  ✔ {len(buildings)} buildings created"))

        # ── Sensors ────────────────────────────────
        self.stdout.write("📡 Creating sensors...")
        all_sensors = []
        for building in buildings:
            sensor_list = SENSORS_DATA.get(building.building_type, SENSORS_DATA["government"])
            for sd in sensor_list:
                s = Sensor.objects.create(
                    building=building,
                    name=sd["name"],
                    sensor_type=sd["sensor_type"],
                    appliance_type=sd["appliance_type"],
                    location_in_building=sd["location"],
                    rated_capacity_kw=sd["rated_kw"],
                )
                all_sensors.append(s)
        self.stdout.write(self.style.SUCCESS(f"  ✔ {len(all_sensors)} sensors created"))

        # ── Energy Readings ────────────────────────
        self.stdout.write("⚡ Generating energy readings (120 per sensor)...")
        total_readings = 0
        for sensor in all_sensors:
            readings = generate_readings(sensor, num_readings=120)
            EnergyReading.objects.bulk_create(readings, batch_size=500)
            total_readings += len(readings)
        self.stdout.write(self.style.SUCCESS(f"  ✔ {total_readings} energy readings created"))

        # ── Anomalies ──────────────────────────────
        self.stdout.write("🚨 Generating anomaly records...")
        anomalies = generate_anomalies(all_sensors, min_count=15)
        AnomalyRecord.objects.bulk_create(anomalies)
        self.stdout.write(self.style.SUCCESS(f"  ✔ {len(anomalies)} anomaly records created"))

        self.stdout.write(self.style.SUCCESS("\n✅ SmartGuard IoT database seeded successfully!"))
        self.stdout.write(f"   Buildings : {Building.objects.count()}")
        self.stdout.write(f"   Sensors   : {Sensor.objects.count()}")
        self.stdout.write(f"   Readings  : {EnergyReading.objects.count()}")
        self.stdout.write(f"   Anomalies : {AnomalyRecord.objects.count()}")
