"""
SmartGuard IoT — Analytics Module
All 5 analytical questions answered using pure Django ORM queries.
"""

from django.db.models import (
    Avg, Max, Min, Sum, Count, F, Q,
    FloatField, ExpressionWrapper, Case, When, Value, IntegerField
)
from django.db.models.functions import (
    TruncHour, TruncDate, ExtractHour, ExtractWeekDay
)

from core.models import Building, Sensor, EnergyReading, AnomalyRecord


# ═══════════════════════════════════════════════════════════════════════════════
# Q1: Which appliances contribute the highest energy spikes per building?
# ═══════════════════════════════════════════════════════════════════════════════
def q1_highest_energy_spikes_per_building():
    """
    Find the top energy-spiking appliances per building.
    Strategy: For each sensor, find its max power_kw reading.
    Rank within each building by max_power descending.
    """
    results = (
        EnergyReading.objects
        .values(
            building_name=F('sensor__building__name'),
            building_type=F('sensor__building__building_type'),
            sensor_name=F('sensor__name'),
            appliance=F('sensor__appliance_type'),
            rated_kw=F('sensor__rated_capacity_kw'),
        )
        .annotate(
            max_power_kw=Max('power_kw'),
            avg_power_kw=Avg('power_kw'),
            spike_ratio=ExpressionWrapper(
                Max('power_kw') / F('sensor__rated_capacity_kw'),
                output_field=FloatField()
            ),
            reading_count=Count('id'),
        )
        .order_by('building_name', '-max_power_kw')
    )

    # Group by building, take top appliance per building
    seen_buildings = {}
    top_per_building = []
    for row in results:
        bname = row['building_name']
        if bname not in seen_buildings:
            seen_buildings[bname] = True
            top_per_building.append(row)

    return {
        "question": "Which appliances contribute the highest energy spikes per building?",
        "all_sensors_ranked": list(results),
        "top_per_building": top_per_building,
    }


# ═══════════════════════════════════════════════════════════════════════════════
# Q2: What time periods show the highest risk of electrical overload?
# ═══════════════════════════════════════════════════════════════════════════════
def q2_high_risk_time_periods():
    """
    Identify hours of day where power consumption is highest relative to rated capacity.
    Also count anomalies per hour to find dangerous periods.
    """
    hourly_load = (
        EnergyReading.objects
        .annotate(hour=ExtractHour('timestamp'))
        .values('hour')
        .annotate(
            avg_power=Avg('power_kw'),
            max_power=Max('power_kw'),
            avg_current=Avg('current'),
            readings_count=Count('id'),
            # Count how many readings exceed 90% of sensor rated capacity
            overload_count=Count(
                Case(
                    When(
                        power_kw__gte=ExpressionWrapper(
                            F('sensor__rated_capacity_kw') * 0.9,
                            output_field=FloatField()
                        ),
                        then=Value(1)
                    ),
                    output_field=IntegerField()
                )
            ),
        )
        .order_by('hour')
    )

    # Anomalies grouped by hour detected
    anomaly_by_hour = (
        AnomalyRecord.objects
        .annotate(hour=ExtractHour('detected_at'))
        .values('hour')
        .annotate(
            anomaly_count=Count('id'),
            critical_count=Count(Case(When(severity='critical', then=Value(1)),
                                      output_field=IntegerField())),
        )
        .order_by('-anomaly_count')
    )

    return {
        "question": "What time periods show the highest risk of electrical overload?",
        "hourly_load_profile": list(hourly_load),
        "anomalies_by_hour": list(anomaly_by_hour),
        "peak_risk_hours": list(hourly_load.order_by('-overload_count')[:5]),
    }


# ═══════════════════════════════════════════════════════════════════════════════
# Q3: How does anomaly detection vary across different building types?
# ═══════════════════════════════════════════════════════════════════════════════
def q3_anomaly_variation_by_building_type():
    """
    Compare anomaly frequency, severity distribution, and types by building category.
    """
    anomalies_by_type = (
        AnomalyRecord.objects
        .values(
            building_type=F('sensor__building__building_type'),
            anomaly_type=F('anomaly_type'),
            severity=F('severity'),
        )
        .annotate(count=Count('id'))
        .order_by('building_type', '-count')
    )

    # Summary stats per building type
    summary_by_building_type = (
        AnomalyRecord.objects
        .values(building_type=F('sensor__building__building_type'))
        .annotate(
            total_anomalies=Count('id'),
            critical_count=Count(Case(When(severity='critical', then=Value(1)),
                                       output_field=IntegerField())),
            high_count=Count(Case(When(severity='high', then=Value(1)),
                                   output_field=IntegerField())),
            medium_count=Count(Case(When(severity='medium', then=Value(1)),
                                     output_field=IntegerField())),
            resolved_count=Count(Case(When(status='resolved', then=Value(1)),
                                       output_field=IntegerField())),
            avg_energy_saved=Avg('energy_saved_kwh'),
        )
        .order_by('-total_anomalies')
    )

    # Anomaly rate normalized by number of sensors per building type
    sensor_counts = (
        Sensor.objects
        .values(building_type=F('building__building_type'))
        .annotate(sensor_count=Count('id'))
    )

    return {
        "question": "How does anomaly detection vary across different building types?",
        "anomalies_by_building_and_type": list(anomalies_by_type),
        "summary_by_building_type": list(summary_by_building_type),
        "sensor_counts_by_building_type": list(sensor_counts),
    }


# ═══════════════════════════════════════════════════════════════════════════════
# Q4: Is there a correlation between power factor degradation and fault occurrence?
# ═══════════════════════════════════════════════════════════════════════════════
def q4_power_factor_fault_correlation():
    """
    Compare average power factors of sensors that have had faults vs those that haven't.
    Also bucket power factor readings and count co-occurring anomalies.
    """
    # Sensors with power factor degradation anomalies
    degraded_sensor_ids = (
        AnomalyRecord.objects
        .filter(anomaly_type='power_factor_degradation')
        .values_list('sensor_id', flat=True)
        .distinct()
    )

    # Sensors with any critical/high fault anomalies
    fault_sensor_ids = (
        AnomalyRecord.objects
        .filter(severity__in=['critical', 'high'])
        .values_list('sensor_id', flat=True)
        .distinct()
    )

    # Average power factor: faulted vs non-faulted sensors
    avg_pf_faulted = (
        EnergyReading.objects
        .filter(sensor_id__in=fault_sensor_ids)
        .aggregate(avg_pf=Avg('power_factor'), count=Count('id'))
    )

    avg_pf_healthy = (
        EnergyReading.objects
        .exclude(sensor_id__in=fault_sensor_ids)
        .aggregate(avg_pf=Avg('power_factor'), count=Count('id'))
    )

    # Power factor buckets with fault counts
    pf_buckets = (
        EnergyReading.objects
        .annotate(
            pf_bucket=Case(
                When(power_factor__lt=0.70, then=Value('< 0.70 (Poor)')),
                When(power_factor__lt=0.80, then=Value('0.70–0.80 (Below Standard)')),
                When(power_factor__lt=0.90, then=Value('0.80–0.90 (Acceptable)')),
                When(power_factor__gte=0.90, then=Value('≥ 0.90 (Good)')),
                output_field=FloatField(),
            )
        )
        .values('pf_bucket')
        .annotate(
            reading_count=Count('id'),
            avg_power_kw=Avg('power_kw'),
            avg_current=Avg('current'),
        )
        .order_by('pf_bucket')
    )

    # Per-sensor power factor vs anomaly count
    sensor_correlation = (
        Sensor.objects
        .annotate(
            avg_pf=Avg('readings__power_factor'),
            anomaly_count=Count('anomalies'),
            fault_count=Count(
                Case(When(anomalies__severity__in=['critical', 'high'], then=Value(1)),
                     output_field=IntegerField())
            ),
        )
        .values('name', 'building__name', 'appliance_type', 'avg_pf', 'anomaly_count', 'fault_count')
        .order_by('avg_pf')
    )

    return {
        "question": "Is there a correlation between power factor degradation and fault occurrence?",
        "avg_pf_faulted_sensors": avg_pf_faulted,
        "avg_pf_healthy_sensors": avg_pf_healthy,
        "power_factor_buckets": list(pf_buckets),
        "per_sensor_correlation": list(sensor_correlation),
        "sensors_with_pf_degradation": list(degraded_sensor_ids),
        "sensors_with_faults": list(fault_sensor_ids),
    }


# ═══════════════════════════════════════════════════════════════════════════════
# Q5: How effective are alerts in reducing overall energy consumption?
# ═══════════════════════════════════════════════════════════════════════════════
def q5_alert_effectiveness():
    """
    Compare energy metrics before and after alerts were sent.
    Also compare resolved anomalies vs unresolved for energy savings.
    """
    # Total energy saved by resolved anomalies that had alerts
    alert_savings = (
        AnomalyRecord.objects
        .filter(alert_sent=True, status='resolved')
        .aggregate(
            total_saved_kwh=Sum('energy_saved_kwh'),
            avg_saved_kwh=Avg('energy_saved_kwh'),
            count=Count('id'),
        )
    )

    no_alert_savings = (
        AnomalyRecord.objects
        .filter(alert_sent=False, status='resolved')
        .aggregate(
            total_saved_kwh=Sum('energy_saved_kwh'),
            avg_saved_kwh=Avg('energy_saved_kwh'),
            count=Count('id'),
        )
    )

    # Resolution rate: alerts sent vs not sent
    resolution_stats = (
        AnomalyRecord.objects
        .values('alert_sent')
        .annotate(
            total=Count('id'),
            resolved=Count(Case(When(status='resolved', then=Value(1)),
                                 output_field=IntegerField())),
            open_count=Count(Case(When(status='open', then=Value(1)),
                                   output_field=IntegerField())),
            total_energy_saved=Sum('energy_saved_kwh'),
        )
        .order_by('alert_sent')
    )

    # Average time to resolution (approximate via counting)
    alert_response_time = (
        AnomalyRecord.objects
        .filter(alert_sent=True, status='resolved', resolved_at__isnull=False)
        .annotate(
            resolution_hours=ExpressionWrapper(
                (F('resolved_at') - F('detected_at')),
                output_field=FloatField()
            )
        )
        .aggregate(
            avg_resolution_micros=Avg(
                ExpressionWrapper(
                    (F('resolved_at') - F('detected_at')),
                    output_field=FloatField()
                )
            ),
            count=Count('id'),
        )
    )

    # Savings by severity: shows if alerts help more for serious issues
    savings_by_severity = (
        AnomalyRecord.objects
        .filter(status='resolved')
        .values('severity', 'alert_sent')
        .annotate(
            count=Count('id'),
            total_saved=Sum('energy_saved_kwh'),
            avg_saved=Avg('energy_saved_kwh'),
        )
        .order_by('severity', 'alert_sent')
    )

    return {
        "question": "How effective are alerts in reducing overall energy consumption?",
        "alert_sent_savings": alert_savings,
        "no_alert_savings": no_alert_savings,
        "resolution_stats_by_alert": list(resolution_stats),
        "savings_by_severity_and_alert": list(savings_by_severity),
        "resolution_timing": alert_response_time,
    }


# ═══════════════════════════════════════════════════════════════════════════════
# Run all analytics and print a summary report
# ═══════════════════════════════════════════════════════════════════════════════
def run_full_report():
    import json
    from decimal import Decimal

    def json_safe(obj):
        if isinstance(obj, Decimal):
            return float(obj)
        raise TypeError(f"Not serializable: {type(obj)}")

    results = {
        "Q1": q1_highest_energy_spikes_per_building(),
        "Q2": q2_high_risk_time_periods(),
        "Q3": q3_anomaly_variation_by_building_type(),
        "Q4": q4_power_factor_fault_correlation(),
        "Q5": q5_alert_effectiveness(),
    }
    return results
