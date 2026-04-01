from django.db import models


class Building(models.Model):
    BUILDING_TYPES = [
        ('residential', 'Residential'),
        ('school', 'School'),
        ('commercial', 'Commercial'),
        ('government', 'Government'),
    ]

    name = models.CharField(max_length=200)
    address = models.TextField()
    building_type = models.CharField(max_length=50, choices=BUILDING_TYPES)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.building_type})"


class Sensor(models.Model):
    SENSOR_TYPES = [
        ('current', 'Current Sensor'),
        ('voltage', 'Voltage Sensor'),
        ('power', 'Power Sensor'),
        ('multi', 'Multi-Parameter Sensor'),
    ]

    building = models.ForeignKey(Building, on_delete=models.CASCADE, related_name='sensors')
    name = models.CharField(max_length=200)
    sensor_type = models.CharField(max_length=50, choices=SENSOR_TYPES)
    location = models.CharField(max_length=200)  
    is_active = models.BooleanField(default=True)
    installed_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} @ {self.building.name}"


class EnergyReading(models.Model):
    sensor = models.ForeignKey(Sensor, on_delete=models.CASCADE, related_name='readings')
    current_amperes = models.FloatField()
    voltage_volts = models.FloatField()
    power_watts = models.FloatField()
    power_factor = models.FloatField()  
    timestamp = models.DateTimeField()

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        return f"Reading [{self.sensor}] @ {self.timestamp}"


class AnomalyRecord(models.Model):
    ANOMALY_TYPES = [
        ('voltage_spike', 'Voltage Spike'),
        ('current_overload', 'Current Overload'),
        ('power_factor_drop', 'Power Factor Drop'),
        ('abnormal_consumption', 'Abnormal Consumption'),
        ('sustained_overload', 'Sustained Overload'),
    ]

    sensor = models.ForeignKey(Sensor, on_delete=models.CASCADE, related_name='anomalies')
    anomaly_type = models.CharField(max_length=100, choices=ANOMALY_TYPES)
    severity_score = models.FloatField() 
    description = models.TextField()
    alert_sent = models.BooleanField(default=False)
    detected_at = models.DateTimeField()
    resolved_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.anomaly_type} [{self.sensor}] @ {self.detected_at}"


class Alert(models.Model):
    CHANNELS = [
        ('email', 'Email'),
        ('push', 'Push Notification'),
        ('sms', 'SMS'),
    ]
    STATUS_CHOICES = [
        ('sent', 'Sent'),
        ('failed', 'Failed'),
        ('pending', 'Pending'),
    ]

    anomaly = models.ForeignKey(AnomalyRecord, on_delete=models.CASCADE, related_name='alerts')
    channel = models.CharField(max_length=50, choices=CHANNELS)
    status = models.CharField(max_length=50, choices=STATUS_CHOICES, default='pending')
    sent_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Alert [{self.channel}] for {self.anomaly}"