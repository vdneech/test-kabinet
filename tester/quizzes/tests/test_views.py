import pytest
import json
from django.test import TestCase, Client
from django.urls import reverse
from quizzes.models import Discipline, Test, Question, AnswerOption, MatchingPair
from students.models import Group, Faculty, Course


@pytest.mark.django_db
class TestQuizzesViews:
    """Тесты views приложения quizzes"""

    def test_run_test_view_get(self):
        """Тест GET запроса на страницу теста"""
        discipline = Discipline.objects.create(name="Математика")
        test = Test.objects.create(discipline=discipline)
        
        question = Question.objects.create(
            text="Сколько будет 2+2?",
            type=Question.QuestionType.SINGLE,
            test=test
        )
        
        AnswerOption.objects.create(
            text="4",
            is_correct=True,
            question=question
        )
        
        client = Client()
        response = client.get(reverse('quizzes:run_test', kwargs={'test_id': test.id}))
        
        assert response.status_code == 200

    def test_submit_test_view_post_single_choice(self):
        """Тест POST запроса с ответом на вопрос с одиночным выбором"""
        discipline = Discipline.objects.create(name="Математика")
        test = Test.objects.create(discipline=discipline)
        
        question = Question.objects.create(
            text="Сколько будет 2+2?",
            type=Question.QuestionType.SINGLE,
            test=test
        )
        
        correct_option = AnswerOption.objects.create(
            text="4",
            is_correct=True,
            question=question
        )
        
        AnswerOption.objects.create(
            text="5",
            is_correct=False,
            question=question
        )
        
        client = Client()
        response = client.post(
            reverse('quizzes:submit_test', kwargs={'test_id': test.id}),
            data=json.dumps({'answers': {str(question.id): correct_option.id}}),
            content_type='application/json'
        )
        
        assert response.status_code == 200
        data = json.loads(response.content)
        assert data['correct_count'] == 1
        assert data['total_questions'] == 1

    def test_submit_test_view_post_multiple_choice(self):
        """Тест POST запроса с ответом на вопрос с множественным выбором"""
        discipline = Discipline.objects.create(name="Математика")
        test = Test.objects.create(discipline=discipline)
        
        question = Question.objects.create(
            text="Выберите чётные числа",
            type=Question.QuestionType.MULTIPLE,
            test=test
        )
        
        opt1 = AnswerOption.objects.create(text="2", is_correct=True, question=question)
        opt2 = AnswerOption.objects.create(text="4", is_correct=True, question=question)
        opt3 = AnswerOption.objects.create(text="3", is_correct=False, question=question)
        
        client = Client()
        response = client.post(
            reverse('quizzes:submit_test', kwargs={'test_id': test.id}),
            data=json.dumps({'answers': {str(question.id): [opt1.id, opt2.id]}}),
            content_type='application/json'
        )
        
        assert response.status_code == 200
        data = json.loads(response.content)
        assert data['correct_count'] == 1
        assert data['total_questions'] == 1

    def test_submit_test_view_post_matching(self):
        """Тест POST запроса с ответом на вопрос на соответствие"""
        discipline = Discipline.objects.create(name="Математика")
        test = Test.objects.create(discipline=discipline)
        
        question = Question.objects.create(
            text="Соотнесите термины",
            type=Question.QuestionType.MATCHING,
            test=test
        )
        
        MatchingPair.objects.create(
            left_side="Термин 1",
            right_side="Определение 1",
            question=question
        )
        
        client = Client()
        response = client.post(
            reverse('quizzes:submit_test', kwargs={'test_id': test.id}),
            data=json.dumps({'answers': {str(question.id): {"Термин 1": "Определение 1"}}}),
            content_type='application/json'
        )
        
        assert response.status_code == 200
        data = json.loads(response.content)
        assert data['correct_count'] == 1
        assert data['total_questions'] == 1

    def test_submit_test_view_wrong_method(self):
        """Тест POST запроса с неправильным методом"""
        discipline = Discipline.objects.create(name="Математика")
        test = Test.objects.create(discipline=discipline)
        
        client = Client()
        response = client.get(reverse('quizzes:submit_test', kwargs={'test_id': test.id}))
        
        assert response.status_code == 405

    def test_submit_test_view_invalid_json(self):
        """Тест POST запроса с некорректным JSON"""
        discipline = Discipline.objects.create(name="Математика")
        test = Test.objects.create(discipline=discipline)
        
        client = Client()
        response = client.post(
            reverse('quizzes:submit_test', kwargs={'test_id': test.id}),
            data='invalid json',
            content_type='application/json'
        )
        
        assert response.status_code == 400
