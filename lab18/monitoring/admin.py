from django.contrib import admin

from .models import Device, Measurement, Passport, Tag

admin.site.register(Tag)
admin.site.register(Passport)
admin.site.register(Measurement)


@admin.register(Device)
class DeviceAdmin(admin.ModelAdmin):
    list_display = ("serial", "name", "owner")
    list_filter = ("owner",)
