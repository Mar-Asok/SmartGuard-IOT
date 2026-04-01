import os
import sys
import django

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()
from django.db.models import Avg, Max, Min, Count, F, Q, ExpressionWrapper, FloatField
from django.db.models.functions import ExtractHour
from smartguard.models import Building, Sensor, EnergyReading, AnomalyRecord


print("\n" + "="*60)
print("QUERY 1: Highest Energy Spikes per Building")
print("="*60)

results = EnergyReading.objects.values(
    building_name=F('sensor__building__name'),
    building_type=F('sensor__building__building_type'),
    appliance=F('sensor__name'),
).annotate(
    max_power=Max('power_watts'),
    avg_power=Avg('power_watts'),
).annotate(
    spike_ratio=ExpressionWrapper(F('max_power') / F('avg_power'), output_field=FloatField())
).order_by('building_name', '-max_power')

current = None
for r in results:
    if r['building_name'] != current:
        current = r['building_name']
        print(f"\nBuilding: {r['building_name']} ({r['building_type']})")
        print(f"  {'Appliance':<30} {'Max Watts':>10} {'Avg Watts':>10} {'Spike Ratio':>12}")
        print("  " + "-"*65)
    print(f"  {r['appliance']:<30} {r['max_power']:>10.1f} {r['avg_power']:>10.1f} {r['spike_ratio']:>11.2f}x")


print("\n" + "="*60)
print("QUERY 2: Time Periods with Highest Overload Risk")
print("="*60)

results = EnergyReading.objects.annotate(
    hour=ExtractHour('timestamp')
).values('hour').annotate(
    avg_power=Avg('power_watts'),
    overload_count=Count('id', filter=Q(power_watts__gte=1500)),
    total=Count('id'),
).annotate(
    overload_rate=ExpressionWrapper(F('overload_count') * 100.0 / F('total'), output_field=FloatField())
).order_by('-overload_count')[:5]

print(f"\n  {'Hour':<8} {'Avg Power':>10} {'Overloads':>10} {'Rate':>8}")
print("  " + "-"*40)
for r in results:
    print(f"  {r['hour']:02d}:00   {r['avg_power']:>10.1f}W {r['overload_count']:>10} {r['overload_rate']:>7.1f}%")


print("\n" + "="*60)
print("QUERY 3: Anomaly Detection by Building Type")
print("="*60)

results = AnomalyRecord.objects.values(
    building_type=F('sensor__building__building_type')
).annotate(
    total=Count('id'),
    avg_severity=Avg('severity_score'),
    resolved=Count('id', filter=Q(resolved_at__isnull=False)),
    unresolved=Count('id', filter=Q(resolved_at__isnull=True)),
).order_by('-total')

print(f"\n  {'Building Type':<15} {'Total':>6} {'Avg Severity':>13} {'Resolved':>9} {'Unresolved':>11}")
print("  " + "-"*58)
for r in results:
    print(f"  {r['building_type']:<15} {r['total']:>6} {r['avg_severity']:>13.1f} {r['resolved']:>9} {r['unresolved']:>11}")


print("\n" + "="*60)
print("QUERY 4: Power Factor Degradation vs Fault Occurrence")
print("="*60)

results = Sensor.objects.annotate(
    avg_pf=Avg('readings__power_factor'),
    min_pf=Min('readings__power_factor'),
    anomaly_count=Count('anomalies'),
    faults=Count('anomalies', filter=Q(anomalies__anomaly_type__in=['current_overload', 'sustained_overload', 'voltage_spike'])),
).filter(avg_pf__isnull=False).values('name', 'avg_pf', 'min_pf', 'anomaly_count', 'faults', building_name=F('building__name')).order_by('avg_pf')

print(f"\n  {'Sensor':<25} {'Avg PF':>7} {'Min PF':>7} {'Anomalies':>10} {'Faults':>7}")
print("  " + "-"*60)
for r in results:
    flag = "⚠" if r['avg_pf'] < 0.85 else " "
    print(f"  {flag}{r['name']:<24} {r['avg_pf']:>7.3f} {r['min_pf']:>7.3f} {r['anomaly_count']:>10} {r['faults']:>7}")


print("\n" + "="*60)
print("QUERY 5: Alert Effectiveness on Energy Consumption")
print("="*60)

print(f"\n  {'Sensor':<25} {'Pre-Alert':>10} {'Post-Alert':>11} {'Change':>8}")
print("  " + "-"*58)

for sensor in Sensor.objects.filter(anomalies__alert_sent=True).distinct():
    first = AnomalyRecord.objects.filter(sensor=sensor, alert_sent=True).order_by('detected_at').values('detected_at').first()
    pre = EnergyReading.objects.filter(sensor=sensor, timestamp__lt=first['detected_at']).aggregate(avg=Avg('power_watts'))['avg']
    post = EnergyReading.objects.filter(sensor=sensor, timestamp__gte=first['detected_at']).aggregate(avg=Avg('power_watts'))['avg']
    if pre and post:
        change = (post - pre) / pre * 100
        arrow = "↓" if change < 0 else "↑"
        print(f"  {sensor.name:<25} {pre:>9.1f}W {post:>10.1f}W {arrow}{abs(change):>6.1f}%")