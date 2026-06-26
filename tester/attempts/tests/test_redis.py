import pytest
from unittest.mock import Mock, patch
from attempts.redis import (
    create_student_session,
    get_student_id,
    drop_student_session,
    start_test_session,
    get_test_ttl,
    finish_test_session,
    get_cached_questions,
    set_cached_questions,
)


@pytest.mark.django_db
class TestRedisFunctions:
    """Тесты Redis-функций"""

    @patch('attempts.redis._cache')
    def test_create_student_session(self, mock_cache):
        """Тест создания сессии студента"""
        mock_cache.set.return_value = None
        
        token = create_student_session(123)
        
        assert isinstance(token, str)
        assert len(token) > 0
        mock_cache.set.assert_called_once()

    @patch('attempts.redis._cache')
    def test_get_student_id(self, mock_cache):
        """Тест получения student_id по токену"""
        mock_cache.get.return_value = "123"
        
        student_id = get_student_id("test_token")
        
        assert student_id == 123

    @patch('attempts.redis._cache')
    def test_get_student_id_not_found(self, mock_cache):
        """Тест получения student_id когда токен не найден"""
        mock_cache.get.return_value = None
        
        student_id = get_student_id("test_token")
        
        assert student_id is None

    @patch('attempts.redis._cache')
    def test_drop_student_session(self, mock_cache):
        """Тест удаления сессии студента"""
        mock_cache.delete.return_value = None
        
        drop_student_session("test_token")
        
        mock_cache.delete.assert_called_once_with("student_session:test_token")

    @patch('attempts.redis._cache')
    def test_start_test_session_new(self, mock_cache):
        """Тест создания нового тестового окна"""
        mock_cache.ttl.return_value = -2  # Ключ не существует
        mock_cache.set.return_value = None
        
        ttl = start_test_session("token", 1)
        
        assert ttl == 9000  # TEST_TTL
        mock_cache.set.assert_called_once()

    @patch('attempts.redis._cache')
    def test_start_test_session_existing(self, mock_cache):
        """Тест получения существующего тестового окна"""
        mock_cache.ttl.return_value = 500  # Существующий ключ
        
        ttl = start_test_session("token", 1)
        
        assert ttl == 500
        mock_cache.set.assert_not_called()

    @patch('attempts.redis._cache')
    def test_get_test_ttl(self, mock_cache):
        """Тест получения оставшегося времени теста"""
        mock_cache.ttl.return_value = 500
        
        ttl = get_test_ttl("token", 1)
        
        assert ttl == 500

    @patch('attempts.redis._cache')
    def test_get_test_ttl_expired(self, mock_cache):
        """Тест получения TTL когда тест истёк"""
        mock_cache.ttl.return_value = -2
        
        ttl = get_test_ttl("token", 1)
        
        assert ttl is None

    @patch('attempts.redis._cache')
    def test_finish_test_session(self, mock_cache):
        """Тест завершения тестового окна"""
        mock_cache.delete.return_value = None
        
        finish_test_session("token", 1)
        
        mock_cache.delete.assert_called_once()

    @patch('attempts.redis._cache')
    def test_set_cached_questions(self, mock_cache):
        """Тест кеширования вопросов"""
        mock_cache.set.return_value = None
        questions = [{"id": 1, "text": "Вопрос"}]
        
        set_cached_questions(1, questions)
        
        mock_cache.set.assert_called_once()

    @patch('attempts.redis._cache')
    def test_get_cached_questions(self, mock_cache):
        """Тест получения закешированных вопросов"""
        import json
        mock_cache.get.return_value = json.dumps([{"id": 1, "text": "Вопрос"}])
        
        questions = get_cached_questions(1)
        
        assert questions == [{"id": 1, "text": "Вопрос"}]

    @patch('attempts.redis._cache')
    def test_get_cached_questions_none(self, mock_cache):
        """Тест получения кеша когда вопросы не закешированы"""
        mock_cache.get.return_value = None
        
        questions = get_cached_questions(1)
        
        assert questions is None
