from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q
from rest_framework import viewsets, permissions
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .models import Machine, Maintenance, Complaint, Directory
from .filters import MachineFilter, MaintenanceFilter, ComplaintFilter
from .forms import MachineForm, MaintenanceForm, ComplaintForm, DirectoryForm
from .serializers import (
    MachineSerializer, MachinePublicSerializer,
    MaintenanceSerializer, ComplaintSerializer, DirectorySerializer,
)


# ─── Role helpers ─────────────────────────────────────────────────────────────

def get_user_role(user):
    if not user.is_authenticated:
        return 'guest'
    if user.is_superuser or user.groups.filter(name='Менеджер').exists():
        return 'manager'
    if user.groups.filter(name='Сервисная организация').exists():
        return 'service'
    if user.groups.filter(name='Клиент').exists():
        return 'client'
    return 'guest'


def is_manager(user):
    return user.is_authenticated and (
        user.is_superuser or user.groups.filter(name='Менеджер').exists()
    )


def can_edit_maintenance(user):
    return user.is_authenticated and (
        is_manager(user) or user.groups.filter(name='Сервисная организация').exists()
    )


def can_edit_complaint(user):
    return user.is_authenticated and (
        is_manager(user) or user.groups.filter(name='Сервисная организация').exists()
    )


# ─── Public & landing ─────────────────────────────────────────────────────────

def home(request):
    serial = request.GET.get('serial', '').strip()
    machine = None
    not_found = False

    if serial:
        try:
            machine = Machine.objects.select_related(
                'equipment_model', 'engine_model', 'transmission_model',
                'drive_axle_model', 'steer_axle_model'
            ).get(serial_number=serial)
        except Machine.DoesNotExist:
            not_found = True

    if request.user.is_authenticated:
        return redirect('dashboard')

    return render(request, 'service/home.html', {
        'serial': serial,
        'machine': machine,
        'not_found': not_found,
    })


# ─── Dashboard ────────────────────────────────────────────────────────────────

@login_required
def dashboard(request):
    role = get_user_role(request.user)
    tab = request.GET.get('tab', 'machines')

    if role == 'manager':
        machines_qs = Machine.objects.all()
        maintenances_qs = Maintenance.objects.all()
        complaints_qs = Complaint.objects.all()
    elif role == 'service':
        machines_qs = Machine.objects.filter(service_company=request.user)
        maintenances_qs = Maintenance.objects.filter(
            Q(machine__service_company=request.user) | Q(service_company=request.user)
        )
        complaints_qs = Complaint.objects.filter(
            Q(machine__service_company=request.user) | Q(service_company=request.user)
        )
    elif role == 'client':
        machines_qs = Machine.objects.filter(client=request.user)
        maintenances_qs = Maintenance.objects.filter(machine__client=request.user)
        complaints_qs = Complaint.objects.filter(machine__client=request.user)
    else:
        machines_qs = Machine.objects.none()
        maintenances_qs = Maintenance.objects.none()
        complaints_qs = Complaint.objects.none()

    machines_qs = machines_qs.select_related(
        'equipment_model', 'engine_model', 'transmission_model',
        'drive_axle_model', 'steer_axle_model', 'client', 'service_company'
    ).order_by('-shipment_date')

    maintenances_qs = maintenances_qs.select_related(
        'machine', 'maintenance_type', 'maintenance_company', 'service_company'
    ).order_by('-maintenance_date')

    complaints_qs = complaints_qs.select_related(
        'machine', 'failure_node', 'recovery_method', 'service_company'
    ).order_by('-failure_date')

    machine_filter = MachineFilter(
        request.GET if tab == 'machines' else None,
        queryset=machines_qs
    )
    maintenance_filter = MaintenanceFilter(
        request.GET if tab == 'maintenances' else None,
        queryset=maintenances_qs
    )
    complaint_filter = ComplaintFilter(
        request.GET if tab == 'complaints' else None,
        queryset=complaints_qs
    )

    return render(request, 'service/dashboard.html', {
        'role': role,
        'tab': tab,
        'machine_filter': machine_filter,
        'maintenance_filter': maintenance_filter,
        'complaint_filter': complaint_filter,
        'machines': machine_filter.qs,
        'maintenances': maintenance_filter.qs,
        'complaints': complaint_filter.qs,
        'can_edit_machine': is_manager(request.user),
        'can_edit_maintenance': can_edit_maintenance(request.user),
        'can_edit_complaint': can_edit_complaint(request.user),
    })


# ─── Machine views ────────────────────────────────────────────────────────────

@login_required
def machine_detail(request, pk):
    role = get_user_role(request.user)
    machine = get_object_or_404(Machine.objects.select_related(
        'equipment_model', 'engine_model', 'transmission_model',
        'drive_axle_model', 'steer_axle_model', 'client', 'service_company'
    ), pk=pk)

    if role == 'client' and machine.client != request.user:
        return redirect('dashboard')
    if role == 'service' and machine.service_company != request.user:
        return redirect('dashboard')

    return render(request, 'service/machine_detail.html', {
        'machine': machine,
        'role': role,
        'can_edit': is_manager(request.user),
    })


@login_required
def machine_create(request):
    if not is_manager(request.user):
        messages.error(request, 'Недостаточно прав для создания машины.')
        return redirect('dashboard')

    form = MachineForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        machine = form.save()
        messages.success(request, f'Машина {machine.serial_number} успешно создана.')
        return redirect('machine_detail', pk=machine.pk)

    return render(request, 'service/machine_form.html', {
        'form': form,
        'title': 'Новая машина',
        'back_url': 'dashboard',
    })


@login_required
def machine_edit(request, pk):
    if not is_manager(request.user):
        messages.error(request, 'Недостаточно прав для редактирования машины.')
        return redirect('dashboard')

    machine = get_object_or_404(Machine, pk=pk)
    form = MachineForm(request.POST or None, instance=machine)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f'Машина {machine.serial_number} обновлена.')
        return redirect('machine_detail', pk=machine.pk)

    return render(request, 'service/machine_form.html', {
        'form': form,
        'title': f'Редактировать машину: {machine.serial_number}',
        'back_url': f'/machines/{pk}/',
        'object': machine,
    })


@login_required
def machine_delete(request, pk):
    if not is_manager(request.user):
        messages.error(request, 'Недостаточно прав.')
        return redirect('dashboard')

    machine = get_object_or_404(Machine, pk=pk)
    if request.method == 'POST':
        serial = machine.serial_number
        machine.delete()
        messages.success(request, f'Машина {serial} удалена.')
        return redirect('dashboard')

    return render(request, 'service/confirm_delete.html', {
        'object': machine,
        'object_name': f'Машина {machine.serial_number}',
        'back_url': f'/machines/{pk}/',
    })


# ─── Maintenance views ────────────────────────────────────────────────────────

@login_required
def maintenance_detail(request, pk):
    role = get_user_role(request.user)
    maintenance = get_object_or_404(Maintenance.objects.select_related(
        'machine', 'maintenance_type', 'maintenance_company', 'service_company'
    ), pk=pk)

    machine = maintenance.machine
    if role == 'client' and machine.client != request.user:
        return redirect('dashboard')
    if role == 'service':
        if machine.service_company != request.user and maintenance.service_company != request.user:
            return redirect('dashboard')

    return render(request, 'service/maintenance_detail.html', {
        'maintenance': maintenance,
        'role': role,
        'can_edit': can_edit_maintenance(request.user),
    })


@login_required
def maintenance_create(request):
    if not can_edit_maintenance(request.user):
        messages.error(request, 'Недостаточно прав.')
        return redirect('dashboard')

    form = MaintenanceForm(request.POST or None, user=request.user)
    if request.method == 'POST' and form.is_valid():
        obj = form.save()
        messages.success(request, 'Запись ТО успешно создана.')
        return redirect('maintenance_detail', pk=obj.pk)

    return render(request, 'service/maintenance_form.html', {
        'form': form,
        'title': 'Новая запись ТО',
        'back_url': '/dashboard/?tab=maintenances',
    })


@login_required
def maintenance_edit(request, pk):
    if not can_edit_maintenance(request.user):
        messages.error(request, 'Недостаточно прав.')
        return redirect('dashboard')

    maintenance = get_object_or_404(Maintenance, pk=pk)
    role = get_user_role(request.user)
    if role == 'service':
        machine = maintenance.machine
        if machine.service_company != request.user and maintenance.service_company != request.user:
            messages.error(request, 'Нет доступа к этой записи.')
            return redirect('dashboard')

    form = MaintenanceForm(request.POST or None, instance=maintenance, user=request.user)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Запись ТО обновлена.')
        return redirect('maintenance_detail', pk=pk)

    return render(request, 'service/maintenance_form.html', {
        'form': form,
        'title': f'Редактировать ТО #{maintenance.pk}',
        'back_url': f'/maintenance/{pk}/',
        'object': maintenance,
    })


@login_required
def maintenance_delete(request, pk):
    if not can_edit_maintenance(request.user):
        messages.error(request, 'Недостаточно прав.')
        return redirect('dashboard')

    maintenance = get_object_or_404(Maintenance, pk=pk)
    if request.method == 'POST':
        maintenance.delete()
        messages.success(request, 'Запись ТО удалена.')
        return redirect('dashboard')

    return render(request, 'service/confirm_delete.html', {
        'object': maintenance,
        'object_name': f'ТО #{maintenance.pk} для {maintenance.machine}',
        'back_url': f'/maintenance/{pk}/',
    })


# ─── Complaint views ──────────────────────────────────────────────────────────

@login_required
def complaint_detail(request, pk):
    role = get_user_role(request.user)
    complaint = get_object_or_404(Complaint.objects.select_related(
        'machine', 'failure_node', 'recovery_method', 'service_company'
    ), pk=pk)

    machine = complaint.machine
    if role == 'client' and machine.client != request.user:
        return redirect('dashboard')
    if role == 'service':
        if machine.service_company != request.user and complaint.service_company != request.user:
            return redirect('dashboard')

    return render(request, 'service/complaint_detail.html', {
        'complaint': complaint,
        'role': role,
        'can_edit': can_edit_complaint(request.user),
    })


@login_required
def complaint_create(request):
    if not can_edit_complaint(request.user):
        messages.error(request, 'Недостаточно прав.')
        return redirect('dashboard')

    form = ComplaintForm(request.POST or None, user=request.user)
    if request.method == 'POST' and form.is_valid():
        obj = form.save()
        messages.success(request, 'Рекламация успешно создана.')
        return redirect('complaint_detail', pk=obj.pk)

    return render(request, 'service/complaint_form.html', {
        'form': form,
        'title': 'Новая рекламация',
        'back_url': '/dashboard/?tab=complaints',
    })


@login_required
def complaint_edit(request, pk):
    if not can_edit_complaint(request.user):
        messages.error(request, 'Недостаточно прав.')
        return redirect('dashboard')

    complaint = get_object_or_404(Complaint, pk=pk)
    role = get_user_role(request.user)
    if role == 'service':
        machine = complaint.machine
        if machine.service_company != request.user and complaint.service_company != request.user:
            messages.error(request, 'Нет доступа к этой записи.')
            return redirect('dashboard')

    form = ComplaintForm(request.POST or None, instance=complaint, user=request.user)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Рекламация обновлена.')
        return redirect('complaint_detail', pk=pk)

    return render(request, 'service/complaint_form.html', {
        'form': form,
        'title': f'Редактировать рекламацию #{complaint.pk}',
        'back_url': f'/complaints/{pk}/',
        'object': complaint,
    })


@login_required
def complaint_delete(request, pk):
    if not can_edit_complaint(request.user):
        messages.error(request, 'Недостаточно прав.')
        return redirect('dashboard')

    complaint = get_object_or_404(Complaint, pk=pk)
    if request.method == 'POST':
        complaint.delete()
        messages.success(request, 'Рекламация удалена.')
        return redirect('dashboard')

    return render(request, 'service/confirm_delete.html', {
        'object': complaint,
        'object_name': f'Рекламация #{complaint.pk} для {complaint.machine}',
        'back_url': f'/complaints/{pk}/',
    })


# ─── Directory management ─────────────────────────────────────────────────────

@login_required
def directory_list(request):
    if not is_manager(request.user):
        messages.error(request, 'Недостаточно прав.')
        return redirect('dashboard')

    entity_filter = request.GET.get('entity', '')
    directories = Directory.objects.all().order_by('entity_name', 'name')
    if entity_filter:
        directories = directories.filter(entity_name=entity_filter)

    entities = Directory.objects.values_list('entity_name', flat=True).distinct().order_by('entity_name')

    return render(request, 'service/directory_list.html', {
        'directories': directories,
        'entities': entities,
        'entity_filter': entity_filter,
    })


@login_required
def directory_create(request):
    if not is_manager(request.user):
        messages.error(request, 'Недостаточно прав.')
        return redirect('dashboard')

    form = DirectoryForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Запись справочника создана.')
        return redirect('directory_list')

    return render(request, 'service/directory_form.html', {
        'form': form,
        'title': 'Новая запись справочника',
    })


@login_required
def directory_edit(request, pk):
    if not is_manager(request.user):
        messages.error(request, 'Недостаточно прав.')
        return redirect('dashboard')

    directory = get_object_or_404(Directory, pk=pk)
    form = DirectoryForm(request.POST or None, instance=directory)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Запись справочника обновлена.')
        return redirect('directory_list')

    return render(request, 'service/directory_form.html', {
        'form': form,
        'title': f'Редактировать: {directory.name}',
        'object': directory,
    })


@login_required
def directory_delete(request, pk):
    if not is_manager(request.user):
        messages.error(request, 'Недостаточно прав.')
        return redirect('dashboard')

    directory = get_object_or_404(Directory, pk=pk)
    if request.method == 'POST':
        try:
            directory.delete()
            messages.success(request, 'Запись удалена.')
        except Exception:
            messages.error(request, 'Невозможно удалить: запись используется.')
        return redirect('directory_list')

    return render(request, 'service/confirm_delete.html', {
        'object': directory,
        'object_name': f'{directory.entity_name}: {directory.name}',
        'back_url': '/directories/',
    })


# ─── REST API ─────────────────────────────────────────────────────────────────

class IsManagerOrReadOnly(permissions.BasePermission):
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.user.is_authenticated and (
            request.user.is_superuser or
            request.user.groups.filter(name='Менеджер').exists()
        )


class MachineViewSet(viewsets.ModelViewSet):
    serializer_class = MachineSerializer
    permission_classes = [IsManagerOrReadOnly]
    filterset_class = MachineFilter
    ordering_fields = ['shipment_date', 'serial_number']
    ordering = ['-shipment_date']

    def get_queryset(self):
        user = self.request.user
        role = get_user_role(user)
        qs = Machine.objects.select_related(
            'equipment_model', 'engine_model', 'transmission_model',
            'drive_axle_model', 'steer_axle_model', 'client', 'service_company'
        )
        if role == 'manager':
            return qs
        if role == 'service':
            return qs.filter(service_company=user)
        if role == 'client':
            return qs.filter(client=user)
        return qs.none()

    def get_serializer_class(self):
        if not self.request.user.is_authenticated:
            return MachinePublicSerializer
        return MachineSerializer


class MaintenanceViewSet(viewsets.ModelViewSet):
    serializer_class = MaintenanceSerializer
    permission_classes = [permissions.IsAuthenticated, IsManagerOrReadOnly]
    filterset_class = MaintenanceFilter
    ordering_fields = ['maintenance_date']
    ordering = ['-maintenance_date']

    def get_queryset(self):
        user = self.request.user
        role = get_user_role(user)
        qs = Maintenance.objects.select_related(
            'machine', 'maintenance_type', 'maintenance_company', 'service_company'
        )
        if role == 'manager':
            return qs
        if role == 'service':
            return qs.filter(
                Q(machine__service_company=user) | Q(service_company=user)
            )
        if role == 'client':
            return qs.filter(machine__client=user)
        return qs.none()


class ComplaintViewSet(viewsets.ModelViewSet):
    serializer_class = ComplaintSerializer
    permission_classes = [permissions.IsAuthenticated, IsManagerOrReadOnly]
    filterset_class = ComplaintFilter
    ordering_fields = ['failure_date']
    ordering = ['-failure_date']

    def get_queryset(self):
        user = self.request.user
        role = get_user_role(user)
        qs = Complaint.objects.select_related(
            'machine', 'failure_node', 'recovery_method', 'service_company'
        )
        if role == 'manager':
            return qs
        if role == 'service':
            return qs.filter(
                Q(machine__service_company=user) | Q(service_company=user)
            )
        if role == 'client':
            return qs.filter(machine__client=user)
        return qs.none()


class DirectoryViewSet(viewsets.ModelViewSet):
    queryset = Directory.objects.all()
    serializer_class = DirectorySerializer
    permission_classes = [IsManagerOrReadOnly]


@api_view(['GET'])
def api_machine_public(request, serial):
    try:
        machine = Machine.objects.select_related(
            'equipment_model', 'engine_model', 'transmission_model',
            'drive_axle_model', 'steer_axle_model'
        ).get(serial_number=serial)
        return Response(MachinePublicSerializer(machine).data)
    except Machine.DoesNotExist:
        return Response({'detail': 'Машина с таким заводским номером не найдена.'}, status=404)
