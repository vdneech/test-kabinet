from django.db import models


class Student(models.Model):
    """Модель студентов. """
    first_name = models.CharField(
        max_length=50, null=False, blank=False,
        verbose_name="Имя",
    )
    middle_name = models.CharField(
        max_length=100, null=True, blank=True,
        verbose_name="Отчество",
    )
    last_name = models.CharField(
        max_length=100, null=False, blank=False,
        verbose_name="Фамилия",
    )

    group = models.ForeignKey(
        to="Group",
        on_delete=models.CASCADE,
        verbose_name="Группа",
        related_name="students",
    )

    def __str__(self):
        return f"{self.first_name} {self.last_name}"

    class Meta:
        verbose_name = "Студент"
        verbose_name_plural = "Студенты"
        ordering = ['group']

class Group(models.Model):
    """Студенческие группы. """
    name = models.CharField(
        max_length=5, null=False, blank=False,
        verbose_name="Название группы",
    )

    course = models.ForeignKey(
        to="Course",
        on_delete=models.CASCADE,
        related_name="groups",
        verbose_name="Курс",
    )


    faculty = models.ForeignKey(
        to="Faculty",
        on_delete=models.CASCADE,
        related_name="groups",
        verbose_name="Отделение",
    )

    def __str__(self):
        return f"{self.name}"

    class Meta:
        verbose_name = "Группа"
        verbose_name_plural = "Группы"
        ordering = ['name']

class Faculty(models.Model):
    name = models.CharField(
        max_length=256, null=False, blank=False,
        verbose_name="Название",
    )

    class Meta:
        verbose_name = "Отделение"
        verbose_name_plural = "Отделения"
        ordering = ['name']

    def __str__(self):
        return f"{self.name}"


class Course(models.Model):
    number = models.SmallIntegerField(
        null=False, blank=False,
        verbose_name="Курс",
    )

    def __str__(self):
        return f"{self.number}"