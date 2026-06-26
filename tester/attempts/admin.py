
import logging
import os
from datetime import datetime, date
from django.contrib import admin
from django.http import HttpResponse, FileResponse
from django.shortcuts import get_object_or_404
from django.template.context_processors import request
from django.urls import path
from django.utils import timezone

from .models import TestAttempt, StudentAnswer, StudentMatchingAnswer
from .docx_generator import DocxGenerator
from .admin_filters import DateFilter, GroupFilter, FacultyFilter

logger = logging.getLogger(__name__)


class StudentAnswerInline(admin.TabularInline):
    model = StudentAnswer
    extra = 0
    readonly_fields = ("question", "selected_option", )
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


class StudentMatchingAnswerInline(admin.TabularInline):
    model = StudentMatchingAnswer
    extra = 0
    readonly_fields = ("question", "left_pair", "chosen_right_side",)
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False



@admin.register(TestAttempt)
class TestAttemptAdmin(admin.ModelAdmin):
    list_display = ("student", "test", "started_at", "finished_at", "is_finished", "score")
    list_filter = ("is_finished", "test", DateFilter, GroupFilter, FacultyFilter)
    list_display_links = ("student", "test",)
    search_fields = ("student__last_name", "student__first_name")
    date_hierarchy = "started_at"

    readonly_fields = (
        "started_at",
        "finished_at",
        "score",
        "test",
        "student",
        "question_ids_snapshot",
    )
    can_delete = False
    actions = ["export_student_report", "export_group_report"]

    def get_inlines(self, _request, obj=None):
        if obj is None:
            return []
        return self._do_inlines_list(request, obj)

    @staticmethod
    def _do_inlines_list(_request, obj) -> list:
        inlines = []

        has_answers = obj.answers.exists()
        has_matching_answers = obj.matching_answers.exists()

        if has_answers:
            inlines.append(StudentAnswerInline)

        if has_matching_answers:
            inlines.append(StudentMatchingAnswerInline)

        return inlines

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path(
                '<path:object_id>/export_student/',
                self.admin_site.admin_view(self.export_student_report_view),
                name='export_student_report'
            ),
            path(
                'export_group/',
                self.admin_site.admin_view(self.export_group_report_view),
                name='export_group_report'
            ),
        ]
        return custom_urls + urls

    def export_student_report(self, request, queryset):
        """Admin action для экспорта ведомости выбранного студента"""
        if queryset.count() != 1:
            self.message_user(request, "Выберите ровно одну попытку для экспорта ведомости студента.", level='error')
            return
        
        attempt = queryset.first()
        return self._generate_student_report(request, attempt)

    export_student_report.short_description = "Экспортировать ведомость студента"

    def export_group_report(self, request, queryset):
        """Admin action для экспорта ведомости группы"""
        # Получаем уникальные группы из выбранных попыток
        groups = queryset.values_list('student__group', flat=True).distinct()
        
        if groups.count() != 1:
            self.message_user(request, "Выберите попытки только одной группы для экспорта ведомости.", level='error')
            return
        
        group_id = groups.first()
        
        # Фильтруем попытки по группе
        group_attempts = TestAttempt.objects.filter(student__group_id=group_id)
        
        # Применяем фильтры из changelist
        cl = self.get_changelist_instance(request)
        filtered_queryset = cl.get_queryset(request)
        
        return self._generate_group_report(request, filtered_queryset, group_id)

    export_group_report.short_description = "Экспортировать ведомость группы"

    def export_student_report_view(self, request, object_id):
        """View для экспорта ведомости студента по URL"""
        attempt = get_object_or_404(TestAttempt, pk=object_id)
        return self._generate_student_report(request, attempt)

    def export_group_report_view(self, request):
        """View для экспорта ведомости группы по URL с фильтрами"""
        cl = self.get_changelist_instance(request)
        queryset = cl.get_queryset(request)
        
        if not queryset.exists():
            self.message_user(request, "Нет попыток для экспорта.", level='error')
            return
        
        # Получаем группу из первой попытки
        group_id = queryset.first().student.group_id
        
        return self._generate_group_report(request, queryset, group_id)

    def _generate_student_report(self, request, attempt):
        """Генерирует ведомость для одного студента"""
        logger.info(f"Экспорт ведомости студента: attempt_id={attempt.id}")
        
        # Импортируем здесь для избежания циклического импорта
        from attempts.views import _grade_attempt
        
        # Подготавливаем данные
        result = _grade_attempt(attempt)
        
        # Получаем детали по вопросам
        questions_data = []
        snapshot_ids = attempt.get_question_ids()
        questions_qs = attempt.test.questions.prefetch_related("answer_options", "matching_pairs")
        if snapshot_ids:
            questions_qs = questions_qs.filter(id__in=snapshot_ids)
        
        for q in questions_qs:
            questions_data.append({
                'text': q.text,
                'is_correct': next((d['is_correct'] for d in result['details'] if d['question_id'] == q.id), False)
            })
        
        attempt_data = {
            'student': {
                'id': attempt.student.id,
                'last_name': attempt.student.last_name,
                'first_name': attempt.student.first_name,
                'middle_name': attempt.student.middle_name,
                'group_name': attempt.student.group.name,
                'faculty_name': attempt.student.group.faculty.name,
                'course_number': attempt.student.group.course.number,
            },
            'test': {
                'discipline_name': attempt.test.discipline.name if attempt.test.discipline else 'Без дисциплины',
            },
            'attempt': {
                'started_at': attempt.started_at,
                'finished_at': attempt.finished_at,
                'is_finished': attempt.is_finished,
            },
            'result': result,
            'questions': questions_data,
        }
        
        # Генерируем документ
        generator = DocxGenerator()
        filepath = generator.generate_student_report(attempt_data)
        
        # Отправляем файл
        return FileResponse(
            open(filepath, 'rb'),
            as_attachment=True,
            filename=os.path.basename(filepath)
        )

    def _generate_group_report(self, request, queryset, group_id):
        """Генерирует ведомость для группы"""
        from students.models import Group, Faculty, Course
        
        # Импортируем здесь для избежания циклического импорта
        from attempts.views import _grade_attempt
        
        group = Group.objects.get(id=group_id)
        
        logger.info(f"Экспорт ведомости группы: group_id={group_id}, attempts_count={queryset.count()}")
        
        # Подготавливаем данные
        attempts_data = []
        for attempt in queryset.select_related('student', 'student__group', 'student__group__faculty', 'student__group__course', 'test', 'test__discipline'):
            result = _grade_attempt(attempt)
            attempts_data.append({
                'student_last_name': attempt.student.last_name,
                'student_first_name': attempt.student.first_name,
                'discipline_name': attempt.test.discipline.name if attempt.test.discipline else 'Без дисциплины',
                'score': result['correct'],
                'total_questions': result['total'],
                'percentage': result['percentage'],
            })
        
        group_data = {
            'group': {
                'id': group.id,
                'name': group.name,
            },
            'faculty': {
                'name': group.faculty.name,
            },
            'course': {
                'number': group.course.number,
            },
            'date': None,  # Можно добавить фильтр по дате
            'attempts': attempts_data,
        }
        
        # Генерируем документ
        generator = DocxGenerator()
        filepath = generator.generate_group_report(group_data)
        
        # Отправляем файл
        return FileResponse(
            open(filepath, 'rb'),
            as_attachment=True,
            filename=os.path.basename(filepath)
        )