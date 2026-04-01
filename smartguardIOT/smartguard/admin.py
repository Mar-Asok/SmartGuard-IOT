from django.contrib import admin
from .models import Building, Sensor, EnergyReading, AnomalyRecord, Alert

admin.site.register(Building)
admin.site.register(Sensor)
admin.site.register(EnergyReading)
admin.site.register(AnomalyRecord)
admin.site.register(Alert)