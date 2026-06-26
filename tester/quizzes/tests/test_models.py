import pytest
from django.core.exceptions import ValidationError
from django.test import TestCase
from quizzes.models import Discipline, Test, Question, AnswerOption, MatchingPair, QuestionImage
from students.models import Group, Faculty, Course


@pytest.mark.django_db
class TestDisciplineModel:
    """Тесты модели Discipline (Дисциплина)"""

    def test_create_discipline(self):
        """Тест создания дисциплины"""
        discipline = Discipline.objects.create(name="Математика")
        assert discipline.name == "Математика"
        assert str(discipline) == "Математика"

    def test_discipline_verbose_name(self):
        """Тест verbose_name дисциплины"""
        discipline = Discipline._meta
        assert discipline.verbose_name == "Дисциплина"
        assert discipline.verbose_name_plural == "Дисциплины"


@pytest.mark.django_db
class TestTestModel:
    """Тесты модели Test (Тест)"""

    def test_create_test(self):
        """Тест создания теста"""
        discipline = Discipline.objects.create(name="Математика")
        test = Test.objects.create(discipline=discipline)
        assert test.discipline == discipline
        assert str(test) == "Математика"

    def test_create_test_without_discipline(self):
        """Тест создания теста без дисциплины"""
        test = Test.objects.create(discipline=None)
        assert test.discipline is None

    def test_test_verbose_name(self):
        """Тест verbose_name теста"""
        test = Test._meta
        assert test.verbose_name == "Тест"
        assert test.verbose_name_plural == "Тесты"

    def test_test_groups_relation(self):
        """Тест связи теста с группами"""
        discipline = Discipline.objects.create(name="Математика")
        faculty = Faculty.objects.create(name="Факультет")
        course = Course.objects.create(number=1)
        group1 = Group.objects.create(name="ИС-21", course=course, faculty=faculty)
        group2 = Group.objects.create(name="ИС-22", course=course, faculty=faculty)
        
        test = Test.objects.create(discipline=discipline)
        test.groups.add(group1, group2)
        
        assert test.groups.count() == 2
        assert group1 in test.groups.all()
        assert group2 in test.groups.all()


@pytest.mark.django_db
class TestQuestionModel:
    """Тесты модели Question (Вопрос)"""

    def test_create_single_choice_question(self):
        """Тест создания вопроса с одиночным выбором"""
        discipline = Discipline.objects.create(name="Математика")
        test = Test.objects.create(discipline=discipline)
        
        question = Question.objects.create(
            text="Сколько будет 2+2?",
            type=Question.QuestionType.SINGLE,
            test=test
        )
        
        assert question.text == "Сколько будет 2+2?"
        assert question.type == Question.QuestionType.SINGLE
        assert question.test == test

    def test_create_multiple_choice_question(self):
        """Тест создания вопроса с множественным выбором"""
        discipline = Discipline.objects.create(name="Математика")
        test = Test.objects.create(discipline=discipline)
        
        question = Question.objects.create(
            text="Выберите чётные числа",
            type=Question.QuestionType.MULTIPLE,
            test=test
        )
        
        assert question.type == Question.QuestionType.MULTIPLE

    def test_create_matching_question(self):
        """Тест создания вопроса на соответствие"""
        discipline = Discipline.objects.create(name="Математика")
        test = Test.objects.create(discipline=discipline)
        
        question = Question.objects.create(
            text="Соотнесите термины",
            type=Question.QuestionType.MATCHING,
            test=test
        )
        
        assert question.type == Question.QuestionType.MATCHING

    def test_question_verbose_name(self):
        """Тест verbose_name вопроса"""
        question = Question._meta
        assert question.verbose_name == "Вопрос"
        assert question.verbose_name_plural == "Вопросы"

    def test_question_clean_matching_with_options(self):
        """Тест валидации: вопрос на соответствие не может иметь варианты ответов"""
        discipline = Discipline.objects.create(name="Математика")
        test = Test.objects.create(discipline=discipline)
        
        question = Question.objects.create(
            text="Соотнесите термины",
            type=Question.QuestionType.MATCHING,
            test=test
        )
        
        AnswerOption.objects.create(
            text="Вариант 1",
            is_correct=True,
            question=question
        )
        
        with pytest.raises(ValidationError) as exc_info:
            question.clean()
        
        assert "Для вопросов на соответствие нельзя заполнять обычные варианты ответов" in str(exc_info.value)

    def test_question_clean_single_with_matching_pairs(self):
        """Тест валидации: обычный вопрос не может иметь пары соответствия"""
        discipline = Discipline.objects.create(name="Математика")
        test = Test.objects.create(discipline=discipline)
        
        question = Question.objects.create(
            text="Сколько будет 2+2?",
            type=Question.QuestionType.SINGLE,
            test=test
        )
        
        MatchingPair.objects.create(
            left_side="Лево",
            right_side="Право",
            question=question
        )
        
        with pytest.raises(ValidationError) as exc_info:
            question.clean()
        
        assert "Для обычных вопросов нельзя заполнять пары соответствий" in str(exc_info.value)


@pytest.mark.django_db
class TestAnswerOptionModel:
    """Тесты модели AnswerOption (Вариант ответа)"""

    def test_create_answer_option(self):
        """Тест создания варианта ответа"""
        discipline = Discipline.objects.create(name="Математика")
        test = Test.objects.create(discipline=discipline)
        question = Question.objects.create(
            text="Сколько будет 2+2?",
            type=Question.QuestionType.SINGLE,
            test=test
        )
        
        option = AnswerOption.objects.create(
            text="4",
            is_correct=True,
            question=question
        )
        
        assert option.text == "4"
        assert option.is_correct is True
        assert option.question == question

    def test_answer_option_verbose_name(self):
        """Тест verbose_name варианта ответа"""
        option = AnswerOption._meta
        assert option.verbose_name == "Ответ"
        assert option.verbose_name_plural == "Ответы"


@pytest.mark.django_db
class TestMatchingPairModel:
    """Тесты модели MatchingPair (Пара соответствия)"""

    def test_create_matching_pair(self):
        """Тест создания пары соответствия"""
        discipline = Discipline.objects.create(name="Математика")
        test = Test.objects.create(discipline=discipline)
        question = Question.objects.create(
            text="Соотнесите термины",
            type=Question.QuestionType.MATCHING,
            test=test
        )
        
        pair = MatchingPair.objects.create(
            left_side="Термин 1",
            right_side="Определение 1",
            question=question
        )
        
        assert pair.left_side == "Термин 1"
        assert pair.right_side == "Определение 1"
        assert pair.question == question
        assert str(pair) == "Термин 1"

    def test_matching_pair_verbose_name(self):
        """Тест verbose_name пары соответствия"""
        pair = MatchingPair._meta
        assert pair.verbose_name == "Соответствие"
        assert pair.verbose_name_plural == "Соответствия"


@pytest.mark.django_db
class TestQuestionImageModel:
    """Тесты модели QuestionImage (Изображение вопроса)"""

    def test_create_question_image(self):
        """Тест создания изображения вопроса (без файла)"""
        discipline = Discipline.objects.create(name="Математика")
        test = Test.objects.create(discipline=discipline)
        question = Question.objects.create(
            text="Вопрос с изображением",
            type=Question.QuestionType.SINGLE,
            test=test
        )
        
        # Создаём изображение без файла (для теста модели)
        image = QuestionImage(question=question)
        image.image = "test_images/test.jpg"  # Заглушка
        image.save()
        
        assert image.question == question
        assert str(image) == f"Картинка для вопроса №{question.id}"

    def test_question_image_verbose_name(self):
        """Тест verbose_name изображения вопроса"""
        image = QuestionImage._meta
        assert image.verbose_name == "Изображение к вопросу"
        assert image.verbose_name_plural == "Изображения к вопросам"
