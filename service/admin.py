from django.contrib import admin
from .models import Directory, Machine, Maintenance, Complaint


@admin.register(Directory)
class DirectoryAdmin(admin.ModelAdmin):
    list_display = ('entity_name', 'name', 'description')
    list_filter = ('entity_name',)
    search_fields = ('name', 'entity_name')


@admin.register(Machine)
class MachineAdmin(admin.ModelAdmin):
    list_display = (
        'serial_number', 'equipment_model', 'engine_model',
        'shipment_date', 'client', 'service_company'
    )
    list_filter = ('equipment_model', 'engine_model', 'transmission_model')
    search_fields = ('serial_number', 'consignee', 'delivery_address')
    date_hierarchy = 'shipment_date'


@admin.register(Maintenance)
class MaintenanceAdmin(admin.ModelAdmin):
    list_display = (
        'machine', 'maintenance_type', 'maintenance_date',
        'operating_time', 'order_number', 'service_company'
    )
    list_filter = ('maintenance_type', 'service_company')
    search_fields = ('machine__serial_number', 'order_number')
    date_hierarchy = 'maintenance_date'


@admin.register(Complaint)
class ComplaintAdmin(admin.ModelAdmin):
    list_display = (
        'machine', 'failure_date', 'failure_node',
        'recovery_method', 'recovery_date', 'downtime', 'service_company'
    )
    list_filter = ('failure_node', 'recovery_method', 'service_company')
    search_fields = ('machine__serial_number', 'failure_description')
    date_hierarchy = 'failure_date'
    readonly_fields = ('downtime',)
