from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


class Directory(models.Model):
    """Generic reference table (Справочник)"""
    entity_name = models.CharField('Название сущности', max_length=100)
    name = models.CharField('Название', max_length=255)
    description = models.TextField('Описание', blank=True)

    class Meta:
        verbose_name = 'Справочник'
        verbose_name_plural = 'Справочники'
        ordering = ['entity_name', 'name']
        unique_together = ['entity_name', 'name']

    def __str__(self):
        return f'{self.entity_name}: {self.name}'


class Machine(models.Model):
    """Машина (forklift unit)"""
    serial_number = models.CharField('Зав. № машины', max_length=100, unique=True)
    equipment_model = models.ForeignKey(
        Directory, verbose_name='Модель техники', on_delete=models.PROTECT,
        related_name='machines_equipment', limit_choices_to={'entity_name': 'Модель техники'}
    )
    engine_model = models.ForeignKey(
        Directory, verbose_name='Модель двигателя', on_delete=models.PROTECT,
        related_name='machines_engine', limit_choices_to={'entity_name': 'Модель двигателя'}
    )
    engine_serial = models.CharField('Зав. № двигателя', max_length=100)
    transmission_model = models.ForeignKey(
        Directory, verbose_name='Модель трансмиссии', on_delete=models.PROTECT,
        related_name='machines_transmission', limit_choices_to={'entity_name': 'Модель трансмиссии'}
    )
    transmission_serial = models.CharField('Зав. № трансмиссии', max_length=100)
    drive_axle_model = models.ForeignKey(
        Directory, verbose_name='Модель ведущего моста', on_delete=models.PROTECT,
        related_name='machines_drive_axle', limit_choices_to={'entity_name': 'Модель ведущего моста'}
    )
    drive_axle_serial = models.CharField('Зав. № ведущего моста', max_length=100)
    steer_axle_model = models.ForeignKey(
        Directory, verbose_name='Модель управляемого моста', on_delete=models.PROTECT,
        related_name='machines_steer_axle', limit_choices_to={'entity_name': 'Модель управляемого моста'}
    )
    steer_axle_serial = models.CharField('Зав. № управляемого моста', max_length=100)
    supply_contract = models.CharField('Договор поставки №, дата', max_length=255, blank=True)
    shipment_date = models.DateField('Дата отгрузки с завода')
    consignee = models.CharField('Грузополучатель (конечный потребитель)', max_length=255)
    delivery_address = models.CharField('Адрес поставки (эксплуатации)', max_length=500)
    options = models.TextField('Комплектация (доп. опции)', blank=True)
    client = models.ForeignKey(
        User, verbose_name='Клиент', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='client_machines'
    )
    service_company = models.ForeignKey(
        User, verbose_name='Сервисная компания', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='service_machines'
    )

    class Meta:
        verbose_name = 'Машина'
        verbose_name_plural = 'Машины'
        ordering = ['-shipment_date']

    def __str__(self):
        return self.serial_number


class Maintenance(models.Model):
    """ТО — техническое обслуживание"""
    machine = models.ForeignKey(
        Machine, verbose_name='Машина', on_delete=models.CASCADE,
        related_name='maintenances'
    )
    maintenance_type = models.ForeignKey(
        Directory, verbose_name='Вид ТО', on_delete=models.PROTECT,
        related_name='maintenances', limit_choices_to={'entity_name': 'Вид ТО'}
    )
    maintenance_date = models.DateField('Дата проведения ТО')
    operating_time = models.PositiveIntegerField('Наработка, м/час')
    order_number = models.CharField('№ заказ-наряда', max_length=100)
    order_date = models.DateField('Дата заказ-наряда')
    maintenance_company = models.ForeignKey(
        Directory, verbose_name='Организация, проводившая ТО', on_delete=models.PROTECT,
        related_name='maintenance_company_records', null=True, blank=True,
        limit_choices_to={'entity_name': 'Сервисная компания'}
    )
    service_company = models.ForeignKey(
        User, verbose_name='Сервисная компания', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='service_maintenances'
    )

    class Meta:
        verbose_name = 'ТО'
        verbose_name_plural = 'ТО'
        ordering = ['-maintenance_date']

    def __str__(self):
        return f'ТО {self.machine} — {self.maintenance_date}'


class Complaint(models.Model):
    """Рекламация"""
    machine = models.ForeignKey(
        Machine, verbose_name='Машина', on_delete=models.CASCADE,
        related_name='complaints'
    )
    failure_date = models.DateField('Дата отказа')
    operating_time = models.PositiveIntegerField('Наработка, м/час')
    failure_node = models.ForeignKey(
        Directory, verbose_name='Узел отказа', on_delete=models.PROTECT,
        related_name='complaints_node', limit_choices_to={'entity_name': 'Узел отказа'}
    )
    failure_description = models.TextField('Описание отказа')
    recovery_method = models.ForeignKey(
        Directory, verbose_name='Способ восстановления', on_delete=models.PROTECT,
        related_name='complaints_recovery', limit_choices_to={'entity_name': 'Способ восстановления'}
    )
    spare_parts = models.TextField('Используемые запасные части', blank=True)
    recovery_date = models.DateField('Дата восстановления')
    service_company = models.ForeignKey(
        User, verbose_name='Сервисная компания', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='service_complaints'
    )

    class Meta:
        verbose_name = 'Рекламация'
        verbose_name_plural = 'Рекламации'
        ordering = ['-failure_date']

    def __str__(self):
        return f'Рекламация {self.machine} — {self.failure_date}'

    @property
    def downtime(self):
        if self.recovery_date and self.failure_date:
            return (self.recovery_date - self.failure_date).days
        return 0
