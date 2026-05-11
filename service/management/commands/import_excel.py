"""
Management command: import data from the Silant Excel file.
Usage: python manage.py import_excel
"""
import os
import datetime
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from service.models import Directory, Machine, Maintenance, Complaint


def get_or_create_dir(entity_name, name):
    if not name:
        return None
    name = str(name).strip()
    if not name:
        return None
    obj, _ = Directory.objects.get_or_create(
        entity_name=entity_name,
        name=name,
        defaults={'description': ''}
    )
    return obj


def parse_date(val):
    if val is None:
        return None
    if isinstance(val, (datetime.date, datetime.datetime)):
        return val.date() if isinstance(val, datetime.datetime) else val
    s = str(val).strip()
    for fmt in ('%Y-%m-%d %H:%M:%S', '%Y-%m-%d', '%d.%m.%Y'):
        try:
            return datetime.datetime.strptime(s.split('.')[0].strip(), fmt).date()
        except ValueError:
            continue
    return None


def parse_int(val):
    try:
        return int(float(val))
    except (TypeError, ValueError):
        return 0


class Command(BaseCommand):
    help = 'Import machines, maintenance and complaints from Excel file'

    def handle(self, *args, **options):
        try:
            import openpyxl
        except ImportError:
            self.stderr.write('Please install openpyxl: pip install openpyxl')
            return

        project_dir = os.path.dirname(os.path.dirname(os.path.dirname(
            os.path.dirname(os.path.abspath(__file__))
        )))
        xlsx_files = [f for f in os.listdir(project_dir) if f.endswith('.xlsx')]
        if not xlsx_files:
            self.stderr.write('No .xlsx files found in project root.')
            return

        xlsx_path = os.path.join(project_dir, xlsx_files[0])
        self.stdout.write(f'Reading: {xlsx_files[0]}')

        wb = openpyxl.load_workbook(xlsx_path, read_only=True)

        # ─── Import machines ──────────────────────────────────────────────
        self.stdout.write('\nImporting machines...')
        ws = wb['машины']
        rows = list(ws.iter_rows(values_only=True))

        # Find header row (contains "Зав. № машины")
        header_row_idx = None
        for i, row in enumerate(rows):
            if row and any('Зав.' in str(c) for c in row if c):
                header_row_idx = i
                break
        if header_row_idx is None:
            header_row_idx = 2  # row index 2 = 3rd row

        headers = [str(c).strip().replace('\n', ' ') if c else '' for c in rows[header_row_idx]]
        self.stdout.write(f'  Headers ({len(headers)}): {headers[:12]}')

        # Map column names to indices
        def find_col(keywords, cols):
            for kw in keywords:
                for i, h in enumerate(cols):
                    if kw.lower() in h.lower():
                        return i
            return None

        col_map = {
            'serial': find_col(['Зав. № \nмашины', 'Зав. №\nмашины', 'Зав. № машины', 'Зав.№'], headers),
            'equip_model': find_col(['Модель \nтехники', 'Модель техники'], headers),
            'engine_model': find_col(['Модель\nдвигателя', 'Модель двигателя'], headers),
            'engine_serial': find_col(['Зав. № двигателя', 'Зав.№ двигателя'], headers),
            'trans_model': find_col(['Модель трансмиссии', 'Модель\nтрансмиссии'], headers),
            'trans_serial': find_col(['Зав. № трансмиссии', 'Зав.№ трансмиссии'], headers),
            'drive_model': find_col(['Модель\nведущего моста', 'Модель ведущего моста'], headers),
            'drive_serial': find_col(['Зав. № ведущего моста', 'Зав.№ ведущего моста'], headers),
            'steer_model': find_col(['Модель управляемого моста'], headers),
            'steer_serial': find_col(['Зав. № управляемого моста', 'Зав.№ управляемого моста'], headers),
            'supply_contract': find_col(['Договор поставки', 'Договор'], headers),
            'shipment_date': find_col(['Дата отгрузки', 'Дата\nотгрузки'], headers),
            'consignee': find_col(['Грузополучатель', 'конечный потребитель'], headers),
            'delivery_address': find_col(['Адрес поставки', 'Адрес\nпоставки'], headers),
            'options': find_col(['Комплектация', 'доп. опции', 'Доп. опции'], headers),
        }
        self.stdout.write(f'  Column map: {col_map}')

        # Fallback: use positional mapping based on ТЗ field order
        # Col 0=№, 1=Модель техники, 2=Зав.№ машины, 3=Модель двигателя,
        # 4=Зав.№ двигателя, 5=Модель трансмиссии, 6=Зав.№ трансмиссии,
        # 7=Модель ведущего моста, 8=Зав.№ ведущего моста,
        # 9=Модель управляемого моста, 10=Зав.№ управляемого моста,
        # 11=Договор, 12=Дата отгрузки, 13=Грузополучатель,
        # 14=Адрес, 15=Комплектация
        positional = {
            'serial': 2, 'equip_model': 1, 'engine_model': 3, 'engine_serial': 4,
            'trans_model': 5, 'trans_serial': 6, 'drive_model': 7, 'drive_serial': 8,
            'steer_model': 9, 'steer_serial': 10, 'supply_contract': 11,
            'shipment_date': 12, 'consignee': 13, 'delivery_address': 14, 'options': 15,
        }
        for k, v in col_map.items():
            if v is None:
                col_map[k] = positional.get(k)

        manager_user = User.objects.filter(
            groups__name='Менеджер'
        ).first() or User.objects.filter(is_superuser=True).first()

        machines_created = 0
        machines_skipped = 0
        for row in rows[header_row_idx + 1:]:
            if not row or not row[col_map['serial']]:
                continue
            serial = str(row[col_map['serial']]).strip()
            if not serial or serial.lower() in ('nan', 'none', ''):
                continue

            if Machine.objects.filter(serial_number=serial).exists():
                machines_skipped += 1
                continue

            def cell(key):
                idx = col_map.get(key)
                if idx is None or idx >= len(row):
                    return None
                v = row[idx]
                return str(v).strip() if v is not None else None

            equip = get_or_create_dir('Модель техники', cell('equip_model'))
            engine = get_or_create_dir('Модель двигателя', cell('engine_model'))
            trans = get_or_create_dir('Модель трансмиссии', cell('trans_model'))
            drive = get_or_create_dir('Модель ведущего моста', cell('drive_model'))
            steer = get_or_create_dir('Модель управляемого моста', cell('steer_model'))

            if not all([equip, engine, trans, drive, steer]):
                self.stdout.write(f'  Skipping {serial}: missing required model ref')
                continue

            ship_date = parse_date(cell('shipment_date')) or datetime.date(2021, 1, 1)

            try:
                Machine.objects.create(
                    serial_number=serial,
                    equipment_model=equip,
                    engine_model=engine,
                    engine_serial=cell('engine_serial') or '',
                    transmission_model=trans,
                    transmission_serial=cell('trans_serial') or '',
                    drive_axle_model=drive,
                    drive_axle_serial=cell('drive_serial') or '',
                    steer_axle_model=steer,
                    steer_axle_serial=cell('steer_serial') or '',
                    supply_contract=cell('supply_contract') or '',
                    shipment_date=ship_date,
                    consignee=cell('consignee') or 'Не указан',
                    delivery_address=cell('delivery_address') or 'Не указан',
                    options=cell('options') or '',
                    client=None,
                    service_company=None,
                )
                machines_created += 1
            except Exception as e:
                self.stderr.write(f'  Error creating machine {serial}: {e}')

        self.stdout.write(self.style.SUCCESS(
            f'  Machines: created {machines_created}, skipped {machines_skipped}'
        ))

        # ─── Import maintenance (ТО) ──────────────────────────────────────
        self.stdout.write('\nImporting maintenance records...')
        ws_to = wb['ТО output']
        rows_to = list(ws_to.iter_rows(values_only=True))

        to_created = 0
        to_skipped = 0
        service_user = User.objects.filter(
            groups__name='Сервисная организация'
        ).first()

        for row in rows_to[1:]:  # skip header
            if not row or not row[0]:
                continue
            serial = str(row[0]).strip()
            try:
                machine = Machine.objects.get(serial_number=serial)
            except Machine.DoesNotExist:
                to_skipped += 1
                continue

            to_type = get_or_create_dir('Вид ТО', str(row[1]).strip() if row[1] else 'ТО')
            maint_date = parse_date(row[2])
            if not maint_date:
                to_skipped += 1
                continue

            op_time = parse_int(row[3])
            order_num = str(row[4]).strip() if row[4] else ''
            order_date = parse_date(row[5]) or maint_date
            org_name = str(row[6]).strip() if len(row) > 6 and row[6] else None
            maint_company = get_or_create_dir('Сервисная компания', org_name) if org_name else None

            try:
                Maintenance.objects.create(
                    machine=machine,
                    maintenance_type=to_type,
                    maintenance_date=maint_date,
                    operating_time=op_time,
                    order_number=order_num,
                    order_date=order_date,
                    maintenance_company=maint_company,
                    service_company=service_user,
                )
                to_created += 1
            except Exception as e:
                self.stderr.write(f'  Error creating maintenance: {e}')

        self.stdout.write(self.style.SUCCESS(
            f'  Maintenance: created {to_created}, skipped {to_skipped}'
        ))

        # ─── Import complaints (рекламации) ───────────────────────────────
        self.stdout.write('\nImporting complaints...')
        ws_cl = wb['рекламация output']
        rows_cl = list(ws_cl.iter_rows(values_only=True))

        # Find header row
        cl_header_idx = 0
        for i, row in enumerate(rows_cl[:5]):
            if row and any('Зав.' in str(c) or 'Узел' in str(c) for c in row if c):
                cl_header_idx = i
                break

        cl_created = 0
        cl_skipped = 0

        for row in rows_cl[cl_header_idx + 1:]:
            if not row or not row[0]:
                continue
            serial = str(row[0]).strip()
            try:
                machine = Machine.objects.get(serial_number=serial)
            except Machine.DoesNotExist:
                cl_skipped += 1
                continue

            failure_date = parse_date(row[1] if len(row) > 1 else None)
            if not failure_date:
                cl_skipped += 1
                continue

            op_time = parse_int(row[2] if len(row) > 2 else 0)
            node_name = str(row[3]).strip() if len(row) > 3 and row[3] else 'Не указан'
            failure_node = get_or_create_dir('Узел отказа', node_name)
            description = str(row[4]).strip() if len(row) > 4 and row[4] else ''
            recovery_name = str(row[5]).strip() if len(row) > 5 and row[5] else 'Не указан'
            recovery_method = get_or_create_dir('Способ восстановления', recovery_name)
            spare_parts = str(row[6]).strip() if len(row) > 6 and row[6] else ''
            recovery_date = parse_date(row[7] if len(row) > 7 else None) or failure_date

            try:
                Complaint.objects.create(
                    machine=machine,
                    failure_date=failure_date,
                    operating_time=op_time,
                    failure_node=failure_node,
                    failure_description=description,
                    recovery_method=recovery_method,
                    spare_parts=spare_parts,
                    recovery_date=recovery_date,
                    service_company=service_user,
                )
                cl_created += 1
            except Exception as e:
                self.stderr.write(f'  Error creating complaint: {e}')

        self.stdout.write(self.style.SUCCESS(
            f'  Complaints: created {cl_created}, skipped {cl_skipped}'
        ))
        self.stdout.write(self.style.SUCCESS('\nImport complete!'))
