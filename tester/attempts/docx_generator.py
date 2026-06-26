"""
Утилита для генерации ведомостей в формате DOCX.
Использует python-docx для создания документов и Jinja2 для шаблонизации.
"""

import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any

from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from jinja2 import Template

from django.conf import settings

logger = logging.getLogger(__name__)


class DocxGenerator:
    """Генератор DOCX документов из шаблонов"""

    def __init__(self):
        self.documents_dir = Path(settings.STATIC_ROOT) / 'documents' if settings.STATIC_ROOT else Path(settings.BASE_DIR) / 'static' / 'documents'
        self.documents_dir.mkdir(parents=True, exist_ok=True)

    def generate_student_report(self, attempt_data: Dict[str, Any]) -> str:
        """
        Генерирует ведомость для одного студента.
        
        Args:
            attempt_data: Данные попытки прохождения теста
                - student: данные студента
                - test: данные теста
                - attempt: данные попытки
                - result: результаты тестирования
                - questions: список вопросов с ответами
        
        Returns:
            Путь к созданному файлу
        """
        logger.info(f"Генерация ведомости для студента: student_id={attempt_data['student']['id']}")
        
        doc = Document()
        
        # Заголовок
        title = doc.add_heading('Ведомость прохождения теста', level=1)
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        
        # Информация о студенте
        self._add_student_info(doc, attempt_data)
        
        # Информация о тесте
        self._add_test_info(doc, attempt_data)
        
        # Результаты
        self._add_results(doc, attempt_data)
        
        # Детали по вопросам
        self._add_question_details(doc, attempt_data)
        
        # Подписи
        self._add_signatures(doc)
        
        # Сохранение файла
        filename = self._generate_filename('student', attempt_data)
        filepath = self.documents_dir / filename
        doc.save(str(filepath))
        
        logger.info(f"Ведомость сохранена: {filepath}")
        return str(filepath)

    def generate_group_report(self, group_data: Dict[str, Any]) -> str:
        """
        Генерирует ведомость для группы.
        
        Args:
            group_data: Данные группы
                - group: данные группы
                - faculty: данные отделения
                - course: данные курса
                - date: дата фильтрации
                - attempts: список попыток студентов
        
        Returns:
            Путь к созданному файлу
        """
        logger.info(f"Генерация ведомости для группы: group_id={group_data['group']['id']}")
        
        doc = Document()
        
        # Заголовок
        title = doc.add_heading('Ведомость прохождения тестов группы', level=1)
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        
        # Информация о группе
        self._add_group_info(doc, group_data)
        
        # Таблица результатов
        self._add_group_results_table(doc, group_data)
        
        # Статистика
        self._add_group_statistics(doc, group_data)
        
        # Подписи
        self._add_signatures(doc)
        
        # Сохранение файла
        filename = self._generate_filename('group', group_data)
        filepath = self.documents_dir / filename
        doc.save(str(filepath))
        
        logger.info(f"Ведомость сохранена: {filepath}")
        return str(filepath)

    def _add_student_info(self, doc: Document, data: Dict[str, Any]):
        """Добавляет информацию о студенте"""
        student = data['student']
        
        doc.add_heading('Информация о студенте', level=2)
        
        table = doc.add_table(rows=4, cols=2)
        table.style = 'Table Grid'
        
        info = [
            ('ФИО:', f"{student['last_name']} {student['first_name']} {student.get('middle_name', '')}"),
            ('Группа:', student['group_name']),
            ('Отделение:', student['faculty_name']),
            ('Курс:', student['course_number']),
        ]
        
        for i, (label, value) in enumerate(info):
            table.rows[i].cells[0].text = label
            table.rows[i].cells[1].text = str(value)
        
        doc.add_paragraph()

    def _add_test_info(self, doc: Document, data: Dict[str, Any]):
        """Добавляет информацию о тесте"""
        test = data['test']
        attempt = data['attempt']
        
        doc.add_heading('Информация о тесте', level=2)
        
        table = doc.add_table(rows=4, cols=2)
        table.style = 'Table Grid'
        
        info = [
            ('Дисциплина:', test['discipline_name']),
            ('Дата начала:', attempt['started_at'].strftime('%d.%m.%Y %H:%M')),
            ('Дата завершения:', attempt['finished_at'].strftime('%d.%m.%Y %H:%M') if attempt['finished_at'] else 'Не завершён'),
            ('Статус:', 'Завершён' if attempt['is_finished'] else 'В процессе'),
        ]
        
        for i, (label, value) in enumerate(info):
            table.rows[i].cells[0].text = label
            table.rows[i].cells[1].text = str(value)
        
        doc.add_paragraph()

    def _add_results(self, doc: Document, data: Dict[str, Any]):
        """Добавляет результаты тестирования"""
        result = data['result']
        
        doc.add_heading('Результаты', level=2)
        
        table = doc.add_table(rows=3, cols=2)
        table.style = 'Table Grid'
        
        info = [
            ('Правильных ответов:', f"{result['correct']} из {result['total']}"),
            ('Процент правильных:', f"{result['percentage']}%"),
            ('Оценка:', self._get_grade(result['percentage'])),
        ]
        
        for i, (label, value) in enumerate(info):
            table.rows[i].cells[0].text = label
            table.rows[i].cells[1].text = str(value)
        
        doc.add_paragraph()

    def _add_question_details(self, doc: Document, data: Dict[str, Any]):
        """Добавляет детали по вопросам"""
        questions = data.get('questions', [])
        
        if not questions:
            return
        
        doc.add_heading('Детали по вопросам', level=2)
        
        table = doc.add_table(rows=1, cols=3)
        table.style = 'Table Grid'
        
        # Заголовки таблицы
        header_cells = table.rows[0].cells
        header_cells[0].text = '№'
        header_cells[1].text = 'Вопрос'
        header_cells[2].text = 'Результат'
        
        for i, q in enumerate(questions, 1):
            row_cells = table.add_row().cells
            row_cells[0].text = str(i)
            row_cells[1].text = q.get('text', '')[:100] + '...' if len(q.get('text', '')) > 100 else q.get('text', '')
            row_cells[2].text = 'Верно' if q.get('is_correct') else 'Неверно'
            
            # Подсветка результата
            if q.get('is_correct'):
                row_cells[2].paragraphs[0].runs[0].font.color.rgb = RGBColor(0, 128, 0)
            else:
                row_cells[2].paragraphs[0].runs[0].font.color.rgb = RGBColor(255, 0, 0)
        
        doc.add_paragraph()

    def _add_group_info(self, doc: Document, data: Dict[str, Any]):
        """Добавляет информацию о группе"""
        group = data['group']
        faculty = data['faculty']
        course = data['course']
        date = data.get('date')
        
        doc.add_heading('Информация о группе', level=2)
        
        table = doc.add_table(rows=4, cols=2)
        table.style = 'Table Grid'
        
        info = [
            ('Группа:', group['name']),
            ('Отделение:', faculty['name']),
            ('Курс:', str(course['number'])),
            ('Дата:', date.strftime('%d.%m.%Y') if date else 'Все даты'),
        ]
        
        for i, (label, value) in enumerate(info):
            table.rows[i].cells[0].text = label
            table.rows[i].cells[1].text = str(value)
        
        doc.add_paragraph()

    def _add_group_results_table(self, doc: Document, data: Dict[str, Any]):
        """Добавляет таблицу результатов группы"""
        attempts = data['attempts']
        
        doc.add_heading('Результаты студентов', level=2)
        
        table = doc.add_table(rows=1, cols=5)
        table.style = 'Table Grid'
        
        # Заголовки таблицы
        header_cells = table.rows[0].cells
        header_cells[0].text = '№'
        header_cells[1].text = 'ФИО студента'
        header_cells[2].text = 'Дисциплина'
        header_cells[3].text = 'Результат'
        header_cells[4].text = 'Процент'
        
        for i, attempt in enumerate(attempts, 1):
            row_cells = table.add_row().cells
            row_cells[0].text = str(i)
            row_cells[1].text = f"{attempt['student_last_name']} {attempt['student_first_name']}"
            row_cells[2].text = attempt['discipline_name']
            row_cells[3].text = f"{attempt['score']}/{attempt['total_questions']}"
            row_cells[4].text = f"{attempt['percentage']}%"
            
            # Подсветка результата
            percentage = attempt.get('percentage', 0)
            if percentage >= 70:
                row_cells[4].paragraphs[0].runs[0].font.color.rgb = RGBColor(0, 128, 0)
            elif percentage >= 50:
                row_cells[4].paragraphs[0].runs[0].font.color.rgb = RGBColor(255, 165, 0)
            else:
                row_cells[4].paragraphs[0].runs[0].font.color.rgb = RGBColor(255, 0, 0)
        
        doc.add_paragraph()

    def _add_group_statistics(self, doc: Document, data: Dict[str, Any]):
        """Добавляет статистику по группе"""
        attempts = data['attempts']
        
        if not attempts:
            return
        
        total_students = len(attempts)
        avg_percentage = sum(a.get('percentage', 0) for a in attempts) / total_students if total_students > 0 else 0
        passed = sum(1 for a in attempts if a.get('percentage', 0) >= 50)
        
        doc.add_heading('Статистика по группе', level=2)
        
        table = doc.add_table(rows=3, cols=2)
        table.style = 'Table Grid'
        
        info = [
            ('Всего студентов:', str(total_students)),
            ('Средний процент:', f"{avg_percentage:.1f}%"),
            ('Сдали (>=50%):', f"{passed} ({passed/total_students*100:.1f}%)"),
        ]
        
        for i, (label, value) in enumerate(info):
            table.rows[i].cells[0].text = label
            table.rows[i].cells[1].text = str(value)
        
        doc.add_paragraph()

    def _add_signatures(self, doc: Document):
        """Добавляет блок подписей"""
        doc.add_page_break()
        
        p = doc.add_paragraph()
        p.add_run('Преподаватель: ___________________')
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        
        p = doc.add_paragraph()
        p.add_run('Дата: ___________________')
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT

    def _generate_filename(self, report_type: str, data: Dict[str, Any]) -> str:
        """Генерирует имя файла"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        if report_type == 'student':
            student = data['student']
            test = data['test']
            return f"vedomost_student_{student['last_name']}_{test['discipline_name']}_{timestamp}.docx"
        else:
            group = data['group']
            date = data.get('date')
            date_str = date.strftime('%Y%m%d') if date else 'all'
            return f"vedomost_group_{group['name']}_{date_str}_{timestamp}.docx"

    def _get_grade(self, percentage: float) -> str:
        """Возвращает оценку по проценту правильных ответов"""
        if percentage >= 90:
            return 'Отлично (5)'
        elif percentage >= 70:
            return 'Хорошо (4)'
        elif percentage >= 50:
            return 'Удовлетворительно (3)'
        else:
            return 'Неудовлетворительно (2)'
