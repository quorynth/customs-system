"""
Сервис для генерации отчётов в XLSX и PDF форматах
"""
from typing import List, Dict, Any
from datetime import date, datetime
from decimal import Decimal
from io import BytesIO
import openpyxl
from openpyxl.styles import Font, Alignment, Border, Side, PatternFill
from openpyxl.utils import get_column_letter


# ====== Генерация Excel отчётов ======

class ExcelReportGenerator:
    """
    Класс для генерации отчётов в формате XLSX
    """
    
    def __init__(self):
        """Инициализация генератора"""
        self.workbook = openpyxl.Workbook()
        self.worksheet = self.workbook.active
        
        # Стили
        self.header_font = Font(bold=True, size=12)
        self.title_font = Font(bold=True, size=14)
        self.border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )
        self.header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
        self.center_alignment = Alignment(horizontal='center', vertical='center')
    
    def add_title(self, title: str, row: int = 1):
        """
        Добавляет заголовок отчёта
        
        Args:
            title: Текст заголовка
            row: Номер строки
        """
        cell = self.worksheet.cell(row=row, column=1)
        cell.value = title
        cell.font = self.title_font
        cell.alignment = self.center_alignment
    
    def add_info_row(self, label: str, value: Any, row: int):
        """
        Добавляет строку с информацией
        
        Args:
            label: Метка
            value: Значение
            row: Номер строки
        """
        self.worksheet.cell(row=row, column=1, value=label).font = Font(bold=True)
        self.worksheet.cell(row=row, column=2, value=str(value))
    
    def add_table_header(self, headers: List[str], start_row: int):
        """
        Добавляет заголовок таблицы
        
        Args:
            headers: Список заголовков колонок
            start_row: Начальная строка
        """
        for col_idx, header in enumerate(headers, start=1):
            cell = self.worksheet.cell(row=start_row, column=col_idx)
            cell.value = header
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = self.header_fill
            cell.border = self.border
            cell.alignment = self.center_alignment
    
    def add_table_row(self, data: List[Any], row: int):
        """
        Добавляет строку данных в таблицу
        
        Args:
            data: Список значений для строки
            row: Номер строки
        """
        for col_idx, value in enumerate(data, start=1):
            cell = self.worksheet.cell(row=row, column=col_idx)
            cell.value = value
            cell.border = self.border
            
            # Форматирование чисел
            if isinstance(value, (Decimal, float)):
                cell.number_format = '#,##0.00'
            elif isinstance(value, date):
                cell.number_format = 'DD.MM.YYYY'
    
    def auto_adjust_columns(self):
        """
        Автоматически подбирает ширину колонок
        """
        for column in self.worksheet.columns:
            max_length = 0
            column_letter = get_column_letter(column[0].column)
            
            for cell in column:
                try:
                    if cell.value:
                        max_length = max(max_length, len(str(cell.value)))
                except:
                    pass
            
            adjusted_width = min(max_length + 2, 50)
            self.worksheet.column_dimensions[column_letter].width = adjusted_width
    
    def save_to_bytes(self) -> BytesIO:
        """
        Сохраняет отчёт в BytesIO
        
        Returns:
            BytesIO: Буфер с Excel файлом
        """
        self.auto_adjust_columns()
        
        output = BytesIO()
        self.workbook.save(output)
        output.seek(0)
        return output


# ====== Отчёт по фуре ======

async def generate_truck_report(truck_data: Dict[str, Any]) -> BytesIO:
    """
    Генерирует отчёт по фуре
    
    Args:
        truck_data: Данные фуры с декларациями и затратами
        
    Returns:
        BytesIO: Excel файл
    """
    generator = ExcelReportGenerator()
    ws = generator.worksheet
    
    # Заголовок
    generator.add_title(f"Отчёт по фуре {truck_data['truck_number']}", row=1)
    
    # Информация о фуре
    current_row = 3
    generator.add_info_row("Номер фуры:", truck_data['truck_number'], current_row)
    current_row += 1
    generator.add_info_row("Перевозчик:", truck_data.get('carrier_name', '-'), current_row)
    current_row += 1
    generator.add_info_row("Дата отправления:", truck_data.get('departure_date', '-'), current_row)
    current_row += 1
    generator.add_info_row("Дата прибытия:", truck_data.get('arrival_date', '-'), current_row)
    current_row += 2
    
    # Декларации
    generator.add_title("Декларации", row=current_row)
    current_row += 2
    
    # Заголовок таблицы деклараций
    headers = ["№", "Номер декларации", "Таможня", "Дата", "Валюта", "Сумма затрат"]
    generator.add_table_header(headers, current_row)
    current_row += 1
    
    # Данные деклараций
    total_amount = Decimal(0)
    for idx, declaration in enumerate(truck_data.get('declarations', []), start=1):
        decl_total = sum(
            (expense.get('amount', 0) for expense in declaration.get('expenses', [])),
            Decimal(0)
        )
        total_amount += decl_total
        
        row_data = [
            idx,
            declaration['declaration_number'],
            declaration.get('customs_office', '-'),
            declaration.get('declaration_date', '-'),
            declaration.get('currency', 'EUR'),
            decl_total
        ]
        generator.add_table_row(row_data, current_row)
        current_row += 1
    
    # Итого
    current_row += 1
    ws.cell(row=current_row, column=5, value="ИТОГО:").font = Font(bold=True)
    ws.cell(row=current_row, column=6, value=total_amount).font = Font(bold=True)
    ws.cell(row=current_row, column=6).number_format = '#,##0.00'
    
    return generator.save_to_bytes()


# ====== Отчёт по декларации ======

async def generate_declaration_report(declaration_data: Dict[str, Any]) -> BytesIO:
    """
    Генерирует отчёт по декларации
    
    Args:
        declaration_data: Данные декларации с затратами
        
    Returns:
        BytesIO: Excel файл
    """
    generator = ExcelReportGenerator()
    ws = generator.worksheet
    
    # Заголовок
    generator.add_title(
        f"Отчёт по декларации {declaration_data['declaration_number']}", 
        row=1
    )
    
    # Информация о декларации
    current_row = 3
    generator.add_info_row("Номер декларации:", declaration_data['declaration_number'], current_row)
    current_row += 1
    generator.add_info_row("Таможня:", declaration_data.get('customs_office', '-'), current_row)
    current_row += 1
    generator.add_info_row("Дата декларации:", declaration_data.get('declaration_date', '-'), current_row)
    current_row += 1
    generator.add_info_row("Валюта:", declaration_data.get('currency', 'EUR'), current_row)
    current_row += 2
    
    # Затраты
    generator.add_title("Затраты", row=current_row)
    current_row += 2
    
    # Заголовок таблицы затрат
    headers = ["№", "Тип затрат", "Сумма", "НДС", "Дата", "Описание"]
    generator.add_table_header(headers, current_row)
    current_row += 1
    
    # Данные затрат
    total_amount = Decimal(0)
    total_vat = Decimal(0)
    
    for idx, expense in enumerate(declaration_data.get('expenses', []), start=1):
        amount = expense.get('amount', 0)
        vat = expense.get('vat_amount', 0) or 0
        total_amount += amount
        total_vat += vat
        
        row_data = [
            idx,
            expense.get('expense_type', {}).get('name', '-'),
            amount,
            vat,
            expense.get('incurred_at', '-'),
            expense.get('description', '-')
        ]
        generator.add_table_row(row_data, current_row)
        current_row += 1
    
    # Итого
    current_row += 1
    ws.cell(row=current_row, column=2, value="ИТОГО:").font = Font(bold=True)
    ws.cell(row=current_row, column=3, value=total_amount).font = Font(bold=True)
    ws.cell(row=current_row, column=3).number_format = '#,##0.00'
    ws.cell(row=current_row, column=4, value=total_vat).font = Font(bold=True)
    ws.cell(row=current_row, column=4).number_format = '#,##0.00'
    
    return generator.save_to_bytes()


# ====== Отчёт за период ======

async def generate_period_report(
    period_data: Dict[str, Any],
    from_date: date,
    to_date: date
) -> BytesIO:
    """
    Генерирует отчёт за период
    
    Args:
        period_data: Данные за период (группировка по типам затрат)
        from_date: Начало периода
        to_date: Конец периода
        
    Returns:
        BytesIO: Excel файл
    """
    generator = ExcelReportGenerator()
    ws = generator.worksheet
    
    # Заголовок
    generator.add_title("Отчёт за период", row=1)
    
    # Информация о периоде
    current_row = 3
    generator.add_info_row("Период с:", from_date.strftime('%d.%m.%Y'), current_row)
    current_row += 1
    generator.add_info_row("Период по:", to_date.strftime('%d.%m.%Y'), current_row)
    current_row += 1
    generator.add_info_row("Валюта:", period_data.get('currency', 'EUR'), current_row)
    current_row += 1
    generator.add_info_row("Дата формирования:", datetime.now().strftime('%d.%m.%Y %H:%M'), current_row)
    current_row += 2
    
    # Затраты по типам
    generator.add_title("Затраты по типам", row=current_row)
    current_row += 2
    
    # Заголовок таблицы
    headers = ["№", "Тип затрат", "Количество", "Сумма", "Доля %"]
    generator.add_table_header(headers, current_row)
    current_row += 1
    
    # Данные
    groups = period_data.get('groups', [])
    grand_total = period_data.get('grand_total', 0)
    
    for idx, group in enumerate(groups, start=1):
        amount = group.get('total', 0)
        count = group.get('count', 0)
        percentage = (amount / grand_total * 100) if grand_total > 0 else 0
        
        row_data = [
            idx,
            group.get('label', '-'),
            count,
            amount,
            f"{percentage:.1f}%"
        ]
        generator.add_table_row(row_data, current_row)
        current_row += 1
    
    # Итого
    current_row += 1
    ws.cell(row=current_row, column=2, value="ИТОГО:").font = Font(bold=True)
    ws.cell(row=current_row, column=3, value=period_data.get('records_count', 0)).font = Font(bold=True)
    ws.cell(row=current_row, column=4, value=grand_total).font = Font(bold=True)
    ws.cell(row=current_row, column=4).number_format = '#,##0.00'
    ws.cell(row=current_row, column=5, value="100.0%").font = Font(bold=True)
    
    return generator.save_to_bytes()


# ====== Сводный отчёт ======

async def generate_summary_report(summary_data: Dict[str, Any]) -> BytesIO:
    """
    Генерирует сводный отчёт
    
    Args:
        summary_data: Сводные данные
        
    Returns:
        BytesIO: Excel файл
    """
    generator = ExcelReportGenerator()
    ws = generator.worksheet
    
    # Заголовок
    generator.add_title("Сводный отчёт", row=1)
    
    # Общая статистика
    current_row = 3
    generator.add_title("Общая статистика", row=current_row)
    current_row += 2
    
    stats = summary_data.get('statistics', {})
    generator.add_info_row("Всего фур:", stats.get('total_trucks', 0), current_row)
    current_row += 1
    generator.add_info_row("Всего деклараций:", stats.get('total_declarations', 0), current_row)
    current_row += 1
    generator.add_info_row("Всего затрат:", stats.get('total_expenses', 0), current_row)
    current_row += 1
    generator.add_info_row("Общая сумма:", stats.get('total_amount', 0), current_row)
    current_row += 2
    
    # ТОП-5 типов затрат
    generator.add_title("ТОП-5 типов затрат", row=current_row)
    current_row += 2
    
    headers = ["№", "Тип", "Сумма"]
    generator.add_table_header(headers, current_row)
    current_row += 1
    
    for idx, item in enumerate(summary_data.get('top_expense_types', [])[:5], start=1):
        row_data = [idx, item.get('name', '-'), item.get('total', 0)]
        generator.add_table_row(row_data, current_row)
        current_row += 1
    
    return generator.save_to_bytes()


# ====== Экспорт отчёта ======

async def export_report(
    report_type: str,
    data: Dict[str, Any],
    format: str = 'xlsx'
) -> BytesIO:
    """
    Универсальная функция экспорта отчётов
    
    Args:
        report_type: Тип отчёта (truck, declaration, period, summary)
        data: Данные для отчёта
        format: Формат файла (xlsx или pdf)
        
    Returns:
        BytesIO: Файл отчёта
        
    Raises:
        ValueError: Если неизвестный тип отчёта
    """
    if format.lower() == 'xlsx':
        if report_type == 'truck':
            return await generate_truck_report(data)
        elif report_type == 'declaration':
            return await generate_declaration_report(data)
        elif report_type == 'period':
            return await generate_period_report(
                data, 
                data.get('from_date'), 
                data.get('to_date')
            )
        elif report_type == 'summary':
            return await generate_summary_report(data)
        else:
            raise ValueError(f"Неизвестный тип отчёта: {report_type}")
    elif format.lower() == 'pdf':
        # TODO: Реализовать генерацию PDF с помощью WeasyPrint
        raise NotImplementedError("PDF отчёты пока не реализованы")
    else:
        raise ValueError(f"Неизвестный формат: {format}")