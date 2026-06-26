import pytest
from django.test import TestCase
from students.models import Student, Group, Faculty, Course


@pytest.mark.django_db
class TestFacultyModel:
    """Тесты модели Faculty (Отделение)"""

    def test_create_faculty(self):
        """Тест создания отделения"""
        faculty = Faculty.objects.create(name="Факультет информатики")
        assert faculty.name == "Факультет информатики"
        assert str(faculty) == "Факультет информатики"

    def test_faculty_verbose_name(self):
        """Тест verbose_name отделения"""
        faculty = Faculty._meta
        assert faculty.verbose_name == "Отделение"
        assert faculty.verbose_name_plural == "Отделения"


@pytest.mark.django_db
class TestCourseModel:
    """Тесты модели Course (Курс)"""

    def test_create_course(self):
        """Тест создания курса"""
        course = Course.objects.create(number=1)
        assert course.number == 1
        assert str(course) == "1"

    def test_course_verbose_name(self):
        """Тест verbose_name курса"""
        course = Course._meta
        assert course.verbose_name == "Курс"


@pytest.mark.django_db
class TestGroupModel:
    """Тесты модели Group (Группа)"""

    def test_create_group(self):
        """Тест создания группы"""
        faculty = Faculty.objects.create(name="Факультет информатики")
        course = Course.objects.create(number=1)
        group = Group.objects.create(
            name="ИС-21",
            course=course,
            faculty=faculty
        )
        assert group.name == "ИС-21"
        assert group.course == course
        assert group.faculty == faculty
        assert str(group) == "ИС-21"

    def test_group_verbose_name(self):
        """Тест verbose_name группы"""
        group = Group._meta
        assert group.verbose_name == "Группа"
        assert group.verbose_name_plural == "Группы"

    def test_group_ordering(self):
        """Тест сортировки групп"""
        faculty = Faculty.objects.create(name="Факультет")
        course = Course.objects.create(number=1)
        group1 = Group.objects.create(name="ИС-22", course=course, faculty=faculty)
        group2 = Group.objects.create(name="ИС-21", course=course, faculty=faculty)
        groups = list(Group.objects.all())
        assert groups == [group2, group1]


@pytest.mark.django_db
class TestStudentModel:
    """Тесты модели Student (Студент)"""

    def test_create_student(self):
        """Тест создания студента"""
        faculty = Faculty.objects.create(name="Факультет информатики")
        course = Course.objects.create(number=1)
        group = Group.objects.create(name="ИС-21", course=course, faculty=faculty)
        
        student = Student.objects.create(
            first_name="Иван",
            last_name="Иванов",
            middle_name="Иванович",
            group=group
        )
        
        assert student.first_name == "Иван"
        assert student.last_name == "Иванов"
        assert student.middle_name == "Иванович"
        assert student.group == group
        assert str(student) == "Иван Иванов"

    def test_create_student_without_middle_name(self):
        """Тест создания студента без отчества"""
        faculty = Faculty.objects.create(name="Факультет")
        course = Course.objects.create(number=1)
        group = Group.objects.create(name="ИС-21", course=course, faculty=faculty)
        
        student = Student.objects.create(
            first_name="Петр",
            last_name="Петров",
            group=group
        )
        
        assert student.middle_name is None
        assert str(student) == "Петр Петров"

    def test_student_verbose_name(self):
        """Тест verbose_name студента"""
        student = Student._meta
        assert student.verbose_name == "Студент"
        assert student.verbose_name_plural == "Студенты"

    def test_student_ordering(self):
        """Тест сортировки студентов"""
        faculty = Faculty.objects.create(name="Факультет")
        course = Course.objects.create(number=1)
        group1 = Group.objects.create(name="ИС-22", course=course, faculty=faculty)
        group2 = Group.objects.create(name="ИС-21", course=course, faculty=faculty)
        
        student1 = Student.objects.create(first_name="А", last_name="А", group=group2)
        student2 = Student.objects.create(first_name="Б", last_name="Б", group=group1)
        
        students = list(Student.objects.all())
        assert students == [student2, student1]

    def test_student_cascade_delete_group(self):
        """Тест каскадного удаления студента при удалении группы"""
        faculty = Faculty.objects.create(name="Факультет")
        course = Course.objects.create(number=1)
        group = Group.objects.create(name="ИС-21", course=course, faculty=faculty)
        student = Student.objects.create(first_name="Иван", last_name="Иванов", group=group)
        
        group.delete()
        assert not Student.objects.filter(id=student.id).exists()
