"""
Кастомные фильтры для админки приложения attempts.
"""

import logging
from datetime import datetime
from django.contrib import admin
from django.utils.translation import gettext_lazy as _

logger = logging.getLogger(__name__)


class DateFilter(admin.SimpleListFilter):
    """Фильтр по дате (день, месяц, год)"""
    title = _('Дата прохождения')
    parameter_name = 'date_filter'

    def lookups(self, request, model_admin):
        return (
            ('today', _('Сегодня')),
            ('yesterday', _('Вчера')),
            ('this_week', _('Эта неделя')),
            ('this_month', _('Этот месяц')),
            ('this_year', _('Этот год')),
        )

    def queryset(self, request, queryset):
        from django.utils import timezone
        from django.db.models import Q
        
        if not self.value():
            return queryset
        
        now = timezone.now()
        
        if self.value() == 'today':
            return queryset.filter(
                started_at__date=now.date()
            )
        elif self.value() == 'yesterday':
            from datetime import timedelta
            yesterday = now - timedelta(days=1)
            return queryset.filter(
                started_at__date=yesterday.date()
            )
        elif self.value() == 'this_week':
            from datetime import timedelta
            week_start = now - timedelta(days=now.weekday())
            week_start = week_start.replace(hour=0, minute=0, second=0, microsecond=0)
            return queryset.filter(
                started_at__gte=week_start
            )
        elif self.value() == 'this_month':
            return queryset.filter(
                started_at__year=now.year,
                started_at__month=now.month
            )
        elif self.value() == 'this_year':
            return queryset.filter(
                started_at__year=now.year
            )
        
        return queryset


class GroupFilter(admin.SimpleListFilter):
    """Фильтр по группе"""
    title = _('Группа')
    parameter_name = 'group'

    def lookups(self, request, model_admin):
        from students.models import Group
        groups = Group.objects.all().order_by('name')
        return [(g.id, g.name) for g in groups]

    def queryset(self, request, queryset):
        if self.value():
            return queryset.filter(student__group_id=self.value())
        return queryset


class FacultyFilter(admin.SimpleListFilter):
    """Фильтр по отделению"""
    title = _('Отделение')
    parameter_name = 'faculty'

    def lookups(self, request, model_admin):
        from students.models import Faculty
        faculties = Faculty.objects.all().order_by('name')
        return [(f.id, f.name) for f in faculties]

    def queryset(self, request, queryset):
        if self.value():
            return queryset.filter(student__group__faculty_id=self.value())
        return queryset
