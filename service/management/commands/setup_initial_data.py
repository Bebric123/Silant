"""
Management command: creates groups, a superuser, and demo data.
Usage: python manage.py setup_initial_data
"""
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User, Group
from service.models import Directory, Machine, Maintenance, Complaint
import datetime


class Command(BaseCommand):
    help = 'Create initial groups, users and demo data'

    def handle(self, *args, **options):
        self.stdout.write('Setting up groups...')
        groups = ['Менеджер', 'Клиент', 'Сервисная организация']
        for name in groups:
            Group.objects.get_or_create(name=name)
        self.stdout.write(self.style.SUCCESS('  Groups created.'))

        # Superuser / manager
        if not User.objects.filter(username='admin').exists():
            admin = User.objects.create_superuser('admin', '', 'admin123')
            self.stdout.write(self.style.SUCCESS('  admin / admin123 created (superuser).'))
        else:
            admin = User.objects.get(username='admin')

        # Manager user
        manager, _ = User.objects.get_or_create(username='manager')
        manager.set_password('manager123')
        manager.first_name = 'Менеджер'
        manager.save()
        manager.groups.set([Group.objects.get(name='Менеджер')])
        self.stdout.write(self.style.SUCCESS('  manager / manager123 created.'))

        # Client user
        client, _ = User.objects.get_or_create(username='client1')
        client.set_password('client123')
        client.first_name = 'ООО Агрострой'
        client.save()
        client.groups.set([Group.objects.get(name='Клиент')])
        self.stdout.write(self.style.SUCCESS('  client1 / client123 created.'))

        # Service user
        service, _ = User.objects.get_or_create(username='service1')
        service.set_password('service123')
        service.first_name = 'СервисПлюс'
        service.save()
        service.groups.set([Group.objects.get(name='Сервисная организация')])
        self.stdout.write(self.style.SUCCESS('  service1 / service123 created.'))

        # Directories
        self.stdout.write('Creating reference data...')
        refs = [
            ('Модель техники', 'ПогрузчикСиL35', 'Вилочный погрузчик грузоподъёмностью 3,5 тонны'),
            ('Модель техники', 'ПогрузчикСиL50', 'Вилочный погрузчик грузоподъёмностью 5 тонн'),
            ('Модель двигателя', 'Д-245', 'Дизельный двигатель ММЗ Д-245, 80 л.с.'),
            ('Модель двигателя', 'Д-260', 'Дизельный двигатель ММЗ Д-260, 130 л.с.'),
            ('Модель трансмиссии', 'АКПП-4', 'Автоматическая 4-ступенчатая коробка передач'),
            ('Модель трансмиссии', 'МКПП-5', 'Механическая 5-ступенчатая коробка передач'),
            ('Модель ведущего моста', 'ВМ-300', 'Ведущий мост с нагрузкой до 300 кН'),
            ('Модель ведущего моста', 'ВМ-500', 'Ведущий мост с нагрузкой до 500 кН'),
            ('Модель управляемого моста', 'УМ-200', 'Управляемый мост стандарт'),
            ('Модель управляемого моста', 'УМ-300', 'Управляемый мост усиленный'),
            ('Вид ТО', 'ТО-1', 'Техническое обслуживание № 1 (250 м/ч)'),
            ('Вид ТО', 'ТО-2', 'Техническое обслуживание № 2 (500 м/ч)'),
            ('Вид ТО', 'ТО-3', 'Техническое обслуживание № 3 (1000 м/ч)'),
            ('Сервисная компания', 'СервисПлюс', 'Авторизованный сервисный центр «СервисПлюс»'),
            ('Сервисная компания', 'АвтоТехЦентр', 'Сервисный центр «АвтоТехЦентр»'),
            ('Узел отказа', 'Двигатель', 'Двигатель внутреннего сгорания'),
            ('Узел отказа', 'Гидросистема', 'Гидравлическая система подъёма'),
            ('Узел отказа', 'Трансмиссия', 'Коробка передач и сцепление'),
            ('Узел отказа', 'Электрика', 'Электрическая система машины'),
            ('Способ восстановления', 'Замена агрегата', 'Полная замена неисправного агрегата'),
            ('Способ восстановления', 'Ремонт', 'Ремонт на месте эксплуатации'),
            ('Способ восстановления', 'Регулировка', 'Регулировка параметров без замены деталей'),
        ]
        for entity, name, desc in refs:
            Directory.objects.get_or_create(
                entity_name=entity, name=name,
                defaults={'description': desc}
            )
        self.stdout.write(self.style.SUCCESS('  Reference data created.'))

        # Demo machines
        if Machine.objects.count() == 0:
            self.stdout.write('Creating demo machines...')
            m1 = Machine.objects.create(
                serial_number='SIL-2024-001',
                equipment_model=Directory.objects.get(entity_name='Модель техники', name='ПогрузчикСиL35'),
                engine_model=Directory.objects.get(entity_name='Модель двигателя', name='Д-245'),
                engine_serial='ENG-001-2024',
                transmission_model=Directory.objects.get(entity_name='Модель трансмиссии', name='АКПП-4'),
                transmission_serial='TRN-001-2024',
                drive_axle_model=Directory.objects.get(entity_name='Модель ведущего моста', name='ВМ-300'),
                drive_axle_serial='DA-001-2024',
                steer_axle_model=Directory.objects.get(entity_name='Модель управляемого моста', name='УМ-200'),
                steer_axle_serial='SA-001-2024',
                supply_contract='ДП-2024/01 от 10.01.2024',
                shipment_date=datetime.date(2024, 2, 15),
                consignee='ООО Агрострой',
                delivery_address='Чувашская Республика, г. Чебоксары, ул. Промышленная, 10',
                options='Кабина с отоплением, боковой сдвиг вил',
                client=client,
                service_company=service,
            )
            m2 = Machine.objects.create(
                serial_number='SIL-2024-002',
                equipment_model=Directory.objects.get(entity_name='Модель техники', name='ПогрузчикСиL50'),
                engine_model=Directory.objects.get(entity_name='Модель двигателя', name='Д-260'),
                engine_serial='ENG-002-2024',
                transmission_model=Directory.objects.get(entity_name='Модель трансмиссии', name='МКПП-5'),
                transmission_serial='TRN-002-2024',
                drive_axle_model=Directory.objects.get(entity_name='Модель ведущего моста', name='ВМ-500'),
                drive_axle_serial='DA-002-2024',
                steer_axle_model=Directory.objects.get(entity_name='Модель управляемого моста', name='УМ-300'),
                steer_axle_serial='SA-002-2024',
                supply_contract='ДП-2024/02 от 15.03.2024',
                shipment_date=datetime.date(2024, 4, 1),
                consignee='АО ПромСклад',
                delivery_address='г. Москва, Варшавское шоссе, 100',
                options='Кабина с кондиционером',
                client=client,
                service_company=service,
            )
            # ТО records
            Maintenance.objects.create(
                machine=m1,
                maintenance_type=Directory.objects.get(entity_name='Вид ТО', name='ТО-1'),
                maintenance_date=datetime.date(2024, 5, 10),
                operating_time=250,
                order_number='ЗН-2024-101',
                order_date=datetime.date(2024, 5, 9),
                maintenance_company=Directory.objects.get(entity_name='Сервисная компания', name='СервисПлюс'),
                service_company=service,
            )
            Maintenance.objects.create(
                machine=m1,
                maintenance_type=Directory.objects.get(entity_name='Вид ТО', name='ТО-2'),
                maintenance_date=datetime.date(2024, 9, 20),
                operating_time=500,
                order_number='ЗН-2024-215',
                order_date=datetime.date(2024, 9, 19),
                maintenance_company=Directory.objects.get(entity_name='Сервисная компания', name='СервисПлюс'),
                service_company=service,
            )
            Maintenance.objects.create(
                machine=m2,
                maintenance_type=Directory.objects.get(entity_name='Вид ТО', name='ТО-1'),
                maintenance_date=datetime.date(2024, 7, 5),
                operating_time=250,
                order_number='ЗН-2024-180',
                order_date=datetime.date(2024, 7, 4),
                maintenance_company=Directory.objects.get(entity_name='Сервисная компания', name='АвтоТехЦентр'),
                service_company=service,
            )
            # Рекламации
            Complaint.objects.create(
                machine=m1,
                failure_date=datetime.date(2024, 8, 12),
                operating_time=420,
                failure_node=Directory.objects.get(entity_name='Узел отказа', name='Гидросистема'),
                failure_description='Течь масла из гидроцилиндра подъёма вил',
                recovery_method=Directory.objects.get(entity_name='Способ восстановления', name='Замена агрегата'),
                spare_parts='Гидроцилиндр подъёма арт. ГЦ-350, уплотнительный комплект',
                recovery_date=datetime.date(2024, 8, 15),
                service_company=service,
            )
            Complaint.objects.create(
                machine=m2,
                failure_date=datetime.date(2024, 10, 3),
                operating_time=310,
                failure_node=Directory.objects.get(entity_name='Узел отказа', name='Электрика'),
                failure_description='Не запускается двигатель, отказ стартера',
                recovery_method=Directory.objects.get(entity_name='Способ восстановления', name='Замена агрегата'),
                spare_parts='Стартер 24В арт. СТ-003',
                recovery_date=datetime.date(2024, 10, 5),
                service_company=service,
            )
            self.stdout.write(self.style.SUCCESS('  Demo data created.'))

        self.stdout.write(self.style.SUCCESS('\nSetup complete! Credentials:'))
        self.stdout.write('  admin     / admin123   (superuser)')
        self.stdout.write('  manager   / manager123 (Менеджер)')
        self.stdout.write('  client1   / client123  (Клиент)')
        self.stdout.write('  service1  / service123 (Сервисная организация)')
