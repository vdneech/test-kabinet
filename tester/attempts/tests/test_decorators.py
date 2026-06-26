import pytest
from django.test import RequestFactory
from unittest.mock import Mock, patch
from attempts.decorators import student_required, COOKIE_NAME
from students.models import Student, Group, Faculty, Course


@pytest.mark.django_db
class TestStudentRequiredDecorator:
    """Тесты декоратора student_required"""

    def test_decorator_without_token(self):
        """Тест декоратора без токена"""
        factory = RequestFactory()
        request = factory.get('/')
        
        @student_required
        def view(request):
            return "success"
        
        response = view(request)
        
        assert response.status_code == 302  # Redirect

    def test_decorator_with_invalid_token(self):
        """Тест декоратора с недействительным токеном"""
        factory = RequestFactory()
        request = factory.get('/')
        request.COOKIES = {COOKIE_NAME: "invalid_token"}
        
        @patch('attempts.decorators.get_student_id', return_value=None)
        @student_required
        def view(request):
            return "success"
        
        response = view(request)
        
        assert response.status_code == 302  # Redirect

    def test_decorator_json_response_without_token(self):
        """Тест декоратора с json_response=True без токена"""
        factory = RequestFactory()
        request = factory.get('/')
        
        @student_required(json_response=True)
        def view(request):
            return "success"
        
        response = view(request)
        
        assert response.status_code == 401
        assert response['Content-Type'] == 'application/json'

    def test_decorator_json_response_with_invalid_token(self):
        """Тест декоратора с json_response=True с недействительным токеном"""
        factory = RequestFactory()
        request = factory.get('/')
        request.COOKIES = {COOKIE_NAME: "invalid_token"}
        
        @patch('attempts.decorators.get_student_id', return_value=None)
        @student_required(json_response=True)
        def view(request):
            return "success"
        
        response = view(request)
        
        assert response.status_code == 401
