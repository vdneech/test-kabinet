from django.contrib import admin
from .models import Student, Group, Faculty


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ('get_full_name', 'group', 'group_name')

    list_filter = ('group',)

    search_fields = ('first_name', 'middle_name', 'last_name', 'group__name')

    ordering = ('group', )

    fieldsets = (
        ('Персональные данные', {
            'fields': ('first_name', 'middle_name', 'last_name')
        }),
        ('Учебная информация', {
            'fields': ('group',)
        }),
    )

    list_per_page = 20

    def get_full_name(self, obj):
        """Возвращает полное имя студента."""
        if obj.middle_name:
            return f"{obj.last_name} {obj.first_name} {obj.middle_name}"
        return f"{obj.last_name} {obj.first_name}"

    get_full_name.short_description = 'ФИО'

    def group_name(self, obj):
        """Возвращает название группы."""
        return obj.group.name

    group_name.short_description = 'Группа'


class StudentInline(admin.TabularInline):
    model = Student
    fields = ('first_name', 'middle_name', 'last_name')
    readonly_fields = ('first_name', 'middle_name', 'last_name')
    extra = 0
    can_delete = False
    show_change_link = True



@admin.register(Group)
class GroupAdmin(admin.ModelAdmin):
    list_display = ('name', 'student_count', 'course', )
    search_fields = ('name',)
    list_per_page = 20
    inlines = [StudentInline]  # подключаем inline

    def student_count(self, obj):
        """Показывает количество студентов в группе."""
        return obj.students.count()
    student_count.short_description = 'Количество студентов'


@admin.register(Faculty)
class FacultyAdmin(admin.ModelAdmin):
    list_display = ('name', )
    search_fields = ('name',)
    list_per_page = 15
