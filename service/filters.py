import django_filters
from .models import Machine, Maintenance, Complaint


class MachineFilter(django_filters.FilterSet):
    equipment_model = django_filters.CharFilter(
        field_name='equipment_model__name', lookup_expr='icontains', label='Модель техники'
    )
    engine_model = django_filters.CharFilter(
        field_name='engine_model__name', lookup_expr='icontains', label='Модель двигателя'
    )
    transmission_model = django_filters.CharFilter(
        field_name='transmission_model__name', lookup_expr='icontains', label='Модель трансмиссии'
    )
    steer_axle_model = django_filters.CharFilter(
        field_name='steer_axle_model__name', lookup_expr='icontains', label='Модель управляемого моста'
    )
    drive_axle_model = django_filters.CharFilter(
        field_name='drive_axle_model__name', lookup_expr='icontains', label='Модель ведущего моста'
    )

    class Meta:
        model = Machine
        fields = [
            'equipment_model', 'engine_model', 'transmission_model',
            'steer_axle_model', 'drive_axle_model',
        ]


class MaintenanceFilter(django_filters.FilterSet):
    maintenance_type = django_filters.CharFilter(
        field_name='maintenance_type__name', lookup_expr='icontains', label='Вид ТО'
    )
    machine_serial = django_filters.CharFilter(
        field_name='machine__serial_number', lookup_expr='icontains', label='Зав. № машины'
    )
    service_company = django_filters.CharFilter(
        field_name='service_company__username', lookup_expr='icontains', label='Сервисная компания'
    )

    class Meta:
        model = Maintenance
        fields = ['maintenance_type', 'machine_serial', 'service_company']


class ComplaintFilter(django_filters.FilterSet):
    failure_node = django_filters.CharFilter(
        field_name='failure_node__name', lookup_expr='icontains', label='Узел отказа'
    )
    recovery_method = django_filters.CharFilter(
        field_name='recovery_method__name', lookup_expr='icontains', label='Способ восстановления'
    )
    service_company = django_filters.CharFilter(
        field_name='service_company__username', lookup_expr='icontains', label='Сервисная компания'
    )

    class Meta:
        model = Complaint
        fields = ['failure_node', 'recovery_method', 'service_company']
