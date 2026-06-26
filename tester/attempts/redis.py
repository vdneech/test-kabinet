import json
import secrets
import time
import logging
from typing import Optional

from django.core.cache import caches
from django.conf import settings

logger = logging.getLogger(__name__)

_cache = caches["redis"]
SESSION_TTL = settings.SESSION_COOKIE_TTL
QUESTIONS_TTL = 3600


def create_student_session(student_id: int) -> str:
    """Генерирует токен, пишет его в Redis и возвращает токен."""
    token = secrets.token_urlsafe(32)
    _cache.set(f"student_session:{token}", str(student_id), timeout=SESSION_TTL)
    logger.info(f"Создана сессия студента: student_id={student_id}, token={token[:8]}...")
    return token


def get_student_id(token: str) -> Optional[int]:
    """Возвращает student_id по токену или None, если токен не найден / истёк."""
    value = _cache.get(f"student_session:{token}")
    return int(value) if value is not None else None


def drop_student_session(token: str) -> None:
    """Удаляет сессию (logout)."""
    _cache.delete(f"student_session:{token}")
    logger.info(f"Удалена сессия студента: token={token[:8]}...")


def _test_key(token: str, test_id: int) -> str:
    return f"test_session:{token}:{test_id}"


def start_test_session(token: str, test_id: int, time_limit_minutes: int) -> int:
    """
    Идемпотентный старт: если окно уже существует — возвращает оставшееся TTL,
    иначе создаёт новое окно на time_limit_minutes минут и возвращает TTL в секундах.
    """
    key = _test_key(token, test_id)
    existing_ttl = _cache.ttl(key)
    if existing_ttl and existing_ttl > 0:
        logger.debug(f"Тестовое окно уже существует: test_id={test_id}, ttl={existing_ttl}")
        return existing_ttl
    ttl_seconds = time_limit_minutes * 60
    _cache.set(key, str(int(time.time())), timeout=ttl_seconds)
    logger.info(f"Создано тестовое окно: test_id={test_id}, ttl={ttl_seconds}")
    return ttl_seconds


def get_test_ttl(token: str, test_id: int) -> Optional[int]:
    """Возвращает оставшееся время (секунды) или None, если окно не существует / истекло."""
    ttl = _cache.ttl(_test_key(token, test_id))
    if ttl is None or ttl <= 0:
        return None
    return ttl


def finish_test_session(token: str, test_id: int) -> None:
    """Удаляет тестовое окно (тест завершён)."""
    _cache.delete(_test_key(token, test_id))
    logger.info(f"Завершено тестовое окно: test_id={test_id}")


def _questions_key(test_id: int) -> str:
    return f"test_questions:{test_id}"


def get_cached_questions(test_id: int) -> Optional[list]:
    """Возвращает закешированный список вопросов или None."""
    data = _cache.get(_questions_key(test_id))
    if data is None:
        return None
    return json.loads(data)


def set_cached_questions(test_id: int, questions: list) -> None:
    """Кеширует список вопросов на QUESTIONS_TTL секунд."""
    _cache.set(_questions_key(test_id), json.dumps(questions, ensure_ascii=False), timeout=QUESTIONS_TTL)
    logger.info(f"Закешированы вопросы теста: test_id={test_id}, количество={len(questions)}")