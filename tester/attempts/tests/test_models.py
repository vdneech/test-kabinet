import pytest
from django.utils import timezone
from attempts.models import TestAttempt, StudentAnswer, StudentMatchingAnswer
from quizzes.models import Test, Question, AnswerOption, MatchingPair
from students.models import Student, Group, Faculty, Course


@pytest.mark.django_db
class TestTestAttemptModel:
    """Тесты модели TestAttempt (Попытка прохождения теста)"""

    def test_create_test_attempt(self):
        """Тест создания попытки прохождения теста"""
        faculty = Faculty.objects.create(name="Факультет")
        course = Course.objects.create(number=1)
        group = Group.objects.create(name="ИС-21", course=course, faculty=faculty)
        student = Student.objects.create(first_name="Иван", last_name="Иванов", group=group)
        
        from quizzes.models import Discipline
        discipline = Discipline.objects.create(name="Математика")
        test = Test.objects.create(discipline=discipline)
        
        attempt = TestAttempt.objects.create(
            student=student,
            test=test
        )
        
        assert attempt.student == student
        assert attempt.test == test
        assert attempt.is_finished is False
        assert attempt.started_at is not None

    def test_test_attempt_unique_together(self):
        """Тест уникальности пары student-test"""
        faculty = Faculty.objects.create(name="Факультет")
        course = Course.objects.create(number=1)
        group = Group.objects.create(name="ИС-21", course=course, faculty=faculty)
        student = Student.objects.create(first_name="Иван", last_name="Иванов", group=group)
        
        from quizzes.models import Discipline
        discipline = Discipline.objects.create(name="Математика")
        test = Test.objects.create(discipline=discipline)
        
        TestAttempt.objects.create(student=student, test=test)
        
        with pytest.raises(Exception):  # IntegrityError
            TestAttempt.objects.create(student=student, test=test)

    def test_test_attempt_question_ids_snapshot(self):
        """Тест работы с snapshot ID вопросов"""
        faculty = Faculty.objects.create(name="Факультет")
        course = Course.objects.create(number=1)
        group = Group.objects.create(name="ИС-21", course=course, faculty=faculty)
        student = Student.objects.create(first_name="Иван", last_name="Иванов", group=group)
        
        from quizzes.models import Discipline
        discipline = Discipline.objects.create(name="Математика")
        test = Test.objects.create(discipline=discipline)
        
        attempt = TestAttempt.objects.create(student=student, test=test)
        
        ids = [1, 2, 3, 4, 5]
        attempt.set_question_ids(ids)
        attempt.save()
        
        assert attempt.get_question_ids() == ids

    def test_test_attempt_finish(self):
        """Тест завершения попытки"""
        faculty = Faculty.objects.create(name="Факультет")
        course = Course.objects.create(number=1)
        group = Group.objects.create(name="ИС-21", course=course, faculty=faculty)
        student = Student.objects.create(first_name="Иван", last_name="Иванов", group=group)
        
        from quizzes.models import Discipline
        discipline = Discipline.objects.create(name="Математика")
        test = Test.objects.create(discipline=discipline)
        
        attempt = TestAttempt.objects.create(student=student, test=test)
        attempt.is_finished = True
        attempt.finished_at = timezone.now()
        attempt.score = 5
        attempt.save()
        
        assert attempt.is_finished is True
        assert attempt.finished_at is not None
        assert attempt.score == 5

    def test_test_attempt_verbose_name(self):
        """Тест verbose_name попытки"""
        attempt = TestAttempt._meta
        assert attempt.verbose_name == "Попытка прохождения теста"
        assert attempt.verbose_name_plural == "Попытки прохождения тестов"


@pytest.mark.django_db
class TestStudentAnswerModel:
    """Тесты модели StudentAnswer (Ответ студента)"""

    def test_create_student_answer(self):
        """Тест создания ответа студента"""
        faculty = Faculty.objects.create(name="Факультет")
        course = Course.objects.create(number=1)
        group = Group.objects.create(name="ИС-21", course=course, faculty=faculty)
        student = Student.objects.create(first_name="Иван", last_name="Иванов", group=group)
        
        from quizzes.models import Discipline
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
        
        attempt = TestAttempt.objects.create(student=student, test=test)
        
        answer = StudentAnswer.objects.create(
            attempt=attempt,
            question=question,
            selected_option=option
        )
        
        assert answer.attempt == attempt
        assert answer.question == question
        assert answer.selected_option == option

    def test_student_answer_unique_together(self):
        """Тест уникальности пары attempt-question-option"""
        faculty = Faculty.objects.create(name="Факультет")
        course = Course.objects.create(number=1)
        group = Group.objects.create(name="ИС-21", course=course, faculty=faculty)
        student = Student.objects.create(first_name="Иван", last_name="Иванов", group=group)
        
        from quizzes.models import Discipline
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
        
        attempt = TestAttempt.objects.create(student=student, test=test)
        
        StudentAnswer.objects.create(
            attempt=attempt,
            question=question,
            selected_option=option
        )
        
        with pytest.raises(Exception):  # IntegrityError
            StudentAnswer.objects.create(
                attempt=attempt,
                question=question,
                selected_option=option
            )

    def test_student_answer_verbose_name(self):
        """Тест verbose_name ответа студента"""
        answer = StudentAnswer._meta
        assert answer.verbose_name == "Ответ студента"
        assert answer.verbose_name_plural == "Ответы студентов"


@pytest.mark.django_db
class TestStudentMatchingAnswerModel:
    """Тесты модели StudentMatchingAnswer (Ответ на соответствие)"""

    def test_create_student_matching_answer(self):
        """Тест создания ответа на соответствие"""
        faculty = Faculty.objects.create(name="Факультет")
        course = Course.objects.create(number=1)
        group = Group.objects.create(name="ИС-21", course=course, faculty=faculty)
        student = Student.objects.create(first_name="Иван", last_name="Иванов", group=group)
        
        from quizzes.models import Discipline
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
        
        attempt = TestAttempt.objects.create(student=student, test=test)
        
        answer = StudentMatchingAnswer.objects.create(
            attempt=attempt,
            question=question,
            left_pair=pair,
            chosen_right_side="Определение 1"
        )
        
        assert answer.attempt == attempt
        assert answer.question == question
        assert answer.left_pair == pair
        assert answer.chosen_right_side == "Определение 1"

    def test_student_matching_answer_unique_together(self):
        """Тест уникальности пары attempt-question-left_pair"""
        faculty = Faculty.objects.create(name="Факультет")
        course = Course.objects.create(number=1)
        group = Group.objects.create(name="ИС-21", course=course, faculty=faculty)
        student = Student.objects.create(first_name="Иван", last_name="Иванов", group=group)
        
        from quizzes.models import Discipline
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
        
        attempt = TestAttempt.objects.create(student=student, test=test)
        
        StudentMatchingAnswer.objects.create(
            attempt=attempt,
            question=question,
            left_pair=pair,
            chosen_right_side="Определение 1"
        )
        
        with pytest.raises(Exception):  # IntegrityError
            StudentMatchingAnswer.objects.create(
                attempt=attempt,
                question=question,
                left_pair=pair,
                chosen_right_side="Определение 1"
            )

    def test_student_matching_answer_verbose_name(self):
        """Тест verbose_name ответа на соответствие"""
        answer = StudentMatchingAnswer._meta
        assert answer.verbose_name == "Ответ на соответствие"
        assert answer.verbose_name_plural == "Ответы на соответствия"
