from django.core.exceptions import ValidationError
from django.db import models

from students.models import Group


class Discipline(models.Model):
    name = models.CharField(
        max_length=128,
        null=False,
        blank=False,
        verbose_name="Наименование"
    )

    def __str__(self):
        return f"{self.name}"

    class Meta:
        verbose_name = "Дисциплина"
        verbose_name_plural = "Дисциплины"


class Test(models.Model):
    discipline = models.ForeignKey(
        to=Discipline,
        on_delete=models.SET_NULL,
        null=True,
        db_index=True,
        related_name="tests",
        verbose_name="Дисциплины"
    )

    created_at = models.DateField(
        auto_now_add=True,
        verbose_name="Дата создания",
    )

    groups = models.ManyToManyField(
        Group,
        related_name="tests",
        verbose_name="Группы",
    )

    time_limit = models.PositiveSmallIntegerField(
        default=150,
        verbose_name="Лимит времени (минуты)",
        help_text="Время на прохождение теста в минутах"
    )

    questions_count = models.PositiveSmallIntegerField(
        default=50,
        verbose_name="Количество вопросов",
        help_text="Количество вопросов в тесте (не может превышать общее количество вопросов)"
    )

    def __str__(self):
        return f"{self.discipline.name}"

    class Meta:
        verbose_name = "Тест"
        verbose_name_plural = "Тесты"


class Question(models.Model):
    class QuestionType(models.TextChoices):
        MATCHING = "matching", "Установление соответствия"
        MULTIPLE = "multiple", "Множественный выбор"
        SINGLE = "single", "Одиночный выбор"

    text = models.TextField(
        null=False,
        blank=False,
        verbose_name="Текст вопроса"
    )
    type = models.CharField(
        choices=QuestionType.choices,
        verbose_name="Тип вопроса"
    )
    test = models.ForeignKey(
        to=Test,
        on_delete=models.CASCADE,
        verbose_name="Тесты",
        related_name="questions",
        db_index=True,
    )

    def __str__(self):
        return f"{self.text}"

    def clean(self):
        if self.type == 'matching' and self.answer_options.exists():
            raise ValidationError("Для вопросов на соответствие нельзя заполнять обычные варианты ответов.")

        # Если выбран "single/multiple", но есть пары соответствия
        if self.type in ['single', 'multiple'] and self.matching_pairs.exists():
            raise ValidationError("Для обычных вопросов нельзя заполнять пары соответствий.")

    class Meta:
        verbose_name = "Вопрос"
        verbose_name_plural = "Вопросы"


class QuestionImage(models.Model):
    """
    Модель для хранения картинок к вопросам.
    Один вопрос может содержать до 3-х изображений (контролируется в uploader).
    """
    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        related_name='images',
        verbose_name="Вопрос"
    )
    image = models.ImageField(
        upload_to='test_images/',
        verbose_name="Изображение"
    )

    def __str__(self):
        return f"Картинка для вопроса №{self.question.pk}"

    class Meta:
        verbose_name = "Изображение к вопросу"
        verbose_name_plural = "Изображения к вопросам"

class AnswerOption(models.Model):
    text = models.TextField(
        null=False,
        blank=False,
        verbose_name="Текст ответа"
    )
    is_correct = models.BooleanField(
        default=False,
        blank=True,
        null=False,
        verbose_name="Корректность",
    )
    question = models.ForeignKey(
        to=Question,
        on_delete=models.CASCADE,
        related_name="answer_options",
        db_index=True,
        verbose_name="Одиночные и множественные ответы",
    )

    def __str__(self):
        return f"{self.text}"

    class Meta:
        verbose_name = "Ответ"
        verbose_name_plural = "Ответы"

class MatchingPair(models.Model):

    left_side = models.CharField(
        max_length=128,
        db_index=True,
        verbose_name="Левая часть",
    )
    right_side = models.CharField(
        max_length=128,
        verbose_name="Правая часть",
    )

    question = models.ForeignKey(
        to=Question,
        on_delete=models.CASCADE,
        related_name="matching_pairs",
        db_index=True,
        verbose_name="Одиночные и множественные ответы",
    )

    class Meta:
        verbose_name = "Соответствие"
        verbose_name_plural = "Соответствия"

    def __str__(self):
        return f"{self.left_side}"



