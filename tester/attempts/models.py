from django.db import models
from django.utils import timezone

from quizzes.models import AnswerOption, MatchingPair, Question, Test
from students.models import Student


class TestAttempt(models.Model):
    """Одна попытка прохождения теста конкретным студентом."""

    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name="attempts",
        verbose_name="Студент",
        db_index=True,
    )
    test = models.ForeignKey(
        Test,
        on_delete=models.CASCADE,
        related_name="attempts",
        verbose_name="Тест",
        db_index=True,
    )
    started_at = models.DateTimeField(
        default=timezone.now,
        verbose_name="Начало",
    )
    finished_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Завершение",
    )
    is_finished = models.BooleanField(
        default=False,
        verbose_name="Завершён",
    )
    score = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        verbose_name="Кол-во правильных ответов",
    )
    question_ids_snapshot = models.TextField(
        blank=True,
        default="",
        verbose_name="Вопросы",
    )

    class Meta:
        unique_together = [("student", "test")]
        verbose_name = "Попытка прохождения теста"
        verbose_name_plural = "Попытки прохождения тестов"
        ordering = ["-started_at"]

    def __str__(self):
        return f"{self.student} → {self.test} ({'завершён' if self.is_finished else 'в процессе'})"

    def get_question_ids(self) -> list[int]:
        if not self.question_ids_snapshot:
            return []
        return [int(x) for x in self.question_ids_snapshot.split(",") if x]

    def set_question_ids(self, ids: list[int]) -> None:
        self.question_ids_snapshot = ",".join(str(i) for i in ids)


class StudentAnswer(models.Model):
    """Ответ студента на вопрос типа single/multiple."""

    attempt = models.ForeignKey(
        TestAttempt,
        on_delete=models.CASCADE,
        related_name="answers",
        verbose_name="Попытка",
        db_index=True,
    )
    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        related_name="student_answers",
        verbose_name="Вопрос",
    )
    selected_option = models.ForeignKey(
        AnswerOption,
        on_delete=models.CASCADE,
        related_name="selections",
        verbose_name="Выбранный вариант",
    )

    class Meta:
        verbose_name = "Ответ студента"
        verbose_name_plural = "Ответы студентов"
        # Один вариант нельзя выбрать дважды в рамках одной попытки.
        unique_together = [("attempt", "question", "selected_option")]

    def __str__(self):
        return f"{self.attempt} / {self.question_id} → {self.selected_option_id}"


class StudentMatchingAnswer(models.Model):
    """Ответ студента на вопрос типа matching (одна пара)."""

    attempt = models.ForeignKey(
        TestAttempt,
        on_delete=models.CASCADE,
        related_name="matching_answers",
        verbose_name="Попытка",
        db_index=True,
    )
    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        related_name="student_matching_answers",
        verbose_name="Вопрос",
    )
    left_pair = models.ForeignKey(
        MatchingPair,
        on_delete=models.CASCADE,
        related_name="student_answers",
        verbose_name="Левая часть пары",
    )
    chosen_right_side = models.CharField(
        max_length=128,
        verbose_name="Выбранная правая часть",
    )

    class Meta:
        verbose_name = "Ответ на соответствие"
        verbose_name_plural = "Ответы на соответствия"
        unique_together = [("attempt", "question", "left_pair")]

    def __str__(self):
        return f"{self.left_pair_id}: {self.chosen_right_side}"