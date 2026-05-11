from django import forms
from django.contrib.auth.models import User
from .models import Machine, Maintenance, Complaint, Directory


def directory_choices(entity_name):
    return Directory.objects.filter(entity_name=entity_name).order_by('name')


class StyledMixin:
    """Adds Bootstrap-like classes to all fields."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            widget = field.widget
            if isinstance(widget, (forms.TextInput, forms.NumberInput,
                                   forms.EmailInput, forms.URLInput,
                                   forms.PasswordInput, forms.Textarea)):
                widget.attrs.setdefault('class', 'form-control')
            elif isinstance(widget, forms.Select):
                widget.attrs.setdefault('class', 'form-select')
            elif isinstance(widget, forms.DateInput):
                widget.attrs.setdefault('class', 'form-control')
                widget.attrs.setdefault('type', 'date')
            if isinstance(widget, forms.Textarea):
                widget.attrs.setdefault('rows', 3)


class MachineForm(StyledMixin, forms.ModelForm):
    class Meta:
        model = Machine
        fields = [
            'serial_number', 'equipment_model', 'engine_model', 'engine_serial',
            'transmission_model', 'transmission_serial',
            'drive_axle_model', 'drive_axle_serial',
            'steer_axle_model', 'steer_axle_serial',
            'supply_contract', 'shipment_date',
            'consignee', 'delivery_address', 'options',
            'client', 'service_company',
        ]
        widgets = {
            'shipment_date': forms.DateInput(attrs={'type': 'date'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['equipment_model'].queryset = directory_choices('Модель техники')
        self.fields['engine_model'].queryset = directory_choices('Модель двигателя')
        self.fields['transmission_model'].queryset = directory_choices('Модель трансмиссии')
        self.fields['drive_axle_model'].queryset = directory_choices('Модель ведущего моста')
        self.fields['steer_axle_model'].queryset = directory_choices('Модель управляемого моста')
        self.fields['client'].queryset = User.objects.filter(
            groups__name='Клиент'
        ).order_by('username')
        self.fields['client'].empty_label = '— выберите клиента —'
        self.fields['client'].required = False
        self.fields['service_company'].queryset = User.objects.filter(
            groups__name='Сервисная организация'
        ).order_by('username')
        self.fields['service_company'].empty_label = '— выберите сервисную компанию —'
        self.fields['service_company'].required = False
        self.fields['options'].required = False
        self.fields['supply_contract'].required = False


class MaintenanceForm(StyledMixin, forms.ModelForm):
    class Meta:
        model = Maintenance
        fields = [
            'machine', 'maintenance_type', 'maintenance_date',
            'operating_time', 'order_number', 'order_date',
            'maintenance_company', 'service_company',
        ]
        widgets = {
            'maintenance_date': forms.DateInput(attrs={'type': 'date'}),
            'order_date': forms.DateInput(attrs={'type': 'date'}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['maintenance_type'].queryset = directory_choices('Вид ТО')
        self.fields['maintenance_company'].queryset = directory_choices('Сервисная компания')
        self.fields['maintenance_company'].required = False
        self.fields['service_company'].queryset = User.objects.filter(
            groups__name='Сервисная организация'
        ).order_by('username')
        self.fields['service_company'].empty_label = '— выберите сервисную компанию —'
        self.fields['service_company'].required = False

        if user and not (user.is_superuser or user.groups.filter(name='Менеджер').exists()):
            # Service org: limit machines to their own
            self.fields['machine'].queryset = Machine.objects.filter(
                service_company=user
            ).order_by('serial_number')
        else:
            self.fields['machine'].queryset = Machine.objects.order_by('serial_number')


class ComplaintForm(StyledMixin, forms.ModelForm):
    class Meta:
        model = Complaint
        fields = [
            'machine', 'failure_date', 'operating_time',
            'failure_node', 'failure_description',
            'recovery_method', 'spare_parts',
            'recovery_date', 'service_company',
        ]
        widgets = {
            'failure_date': forms.DateInput(attrs={'type': 'date'}),
            'recovery_date': forms.DateInput(attrs={'type': 'date'}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['failure_node'].queryset = directory_choices('Узел отказа')
        self.fields['recovery_method'].queryset = directory_choices('Способ восстановления')
        self.fields['spare_parts'].required = False
        self.fields['service_company'].queryset = User.objects.filter(
            groups__name='Сервисная организация'
        ).order_by('username')
        self.fields['service_company'].empty_label = '— выберите сервисную компанию —'
        self.fields['service_company'].required = False

        if user and not (user.is_superuser or user.groups.filter(name='Менеджер').exists()):
            self.fields['machine'].queryset = Machine.objects.filter(
                service_company=user
            ).order_by('serial_number')
        else:
            self.fields['machine'].queryset = Machine.objects.order_by('serial_number')

    def clean(self):
        cleaned = super().clean()
        fd = cleaned.get('failure_date')
        rd = cleaned.get('recovery_date')
        if fd and rd and rd < fd:
            raise forms.ValidationError('Дата восстановления не может быть раньше даты отказа.')
        return cleaned


class DirectoryForm(StyledMixin, forms.ModelForm):
    class Meta:
        model = Directory
        fields = ['entity_name', 'name', 'description']

    ENTITY_CHOICES = [
        ('Модель техники', 'Модель техники'),
        ('Модель двигателя', 'Модель двигателя'),
        ('Модель трансмиссии', 'Модель трансмиссии'),
        ('Модель ведущего моста', 'Модель ведущего моста'),
        ('Модель управляемого моста', 'Модель управляемого моста'),
        ('Вид ТО', 'Вид ТО'),
        ('Сервисная компания', 'Сервисная компания'),
        ('Узел отказа', 'Узел отказа'),
        ('Способ восстановления', 'Способ восстановления'),
    ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['entity_name'] = forms.ChoiceField(
            choices=self.ENTITY_CHOICES,
            label='Справочник',
            widget=forms.Select(attrs={'class': 'form-select'}),
        )
        self.fields['description'].required = False
