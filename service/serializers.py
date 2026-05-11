from rest_framework import serializers
from .models import Machine, Maintenance, Complaint, Directory


class DirectorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Directory
        fields = '__all__'


class MachinePublicSerializer(serializers.ModelSerializer):
    """Public serializer: fields 1-10 only"""
    equipment_model = serializers.StringRelatedField()
    engine_model = serializers.StringRelatedField()
    transmission_model = serializers.StringRelatedField()
    drive_axle_model = serializers.StringRelatedField()
    steer_axle_model = serializers.StringRelatedField()

    class Meta:
        model = Machine
        fields = [
            'id', 'serial_number', 'equipment_model', 'engine_model',
            'engine_serial', 'transmission_model', 'transmission_serial',
            'drive_axle_model', 'drive_axle_serial', 'steer_axle_model',
            'steer_axle_serial',
        ]


class MachineSerializer(serializers.ModelSerializer):
    equipment_model_display = serializers.StringRelatedField(source='equipment_model')
    engine_model_display = serializers.StringRelatedField(source='engine_model')
    transmission_model_display = serializers.StringRelatedField(source='transmission_model')
    drive_axle_model_display = serializers.StringRelatedField(source='drive_axle_model')
    steer_axle_model_display = serializers.StringRelatedField(source='steer_axle_model')
    client_display = serializers.StringRelatedField(source='client')
    service_company_display = serializers.StringRelatedField(source='service_company')

    class Meta:
        model = Machine
        fields = '__all__'


class MaintenanceSerializer(serializers.ModelSerializer):
    machine_display = serializers.StringRelatedField(source='machine')
    maintenance_type_display = serializers.StringRelatedField(source='maintenance_type')
    maintenance_company_display = serializers.StringRelatedField(source='maintenance_company')
    service_company_display = serializers.StringRelatedField(source='service_company')

    class Meta:
        model = Maintenance
        fields = '__all__'


class ComplaintSerializer(serializers.ModelSerializer):
    machine_display = serializers.StringRelatedField(source='machine')
    failure_node_display = serializers.StringRelatedField(source='failure_node')
    recovery_method_display = serializers.StringRelatedField(source='recovery_method')
    service_company_display = serializers.StringRelatedField(source='service_company')
    downtime = serializers.ReadOnlyField()

    class Meta:
        model = Complaint
        fields = '__all__'
