"""
Декоратор @student_required — проверяет кук student_session,
извлекает студента из Redis, добавляет request.student и request.session_token.

Использование:
    @student_required
    def my_view(request, ...):
        student = request.student          # объект Student
        token   = request.session_token   # строка токена

    @student_required(json_response=True)
    def api_view(request, ...):
        ...  # при ошибке авторизации → JsonResponse 401, а не redirect
"""

import functools
import logging

from django.http import JsonResponse
from django.shortcuts import redirect

from students.models import Student
from attempts.redis import get_student_id

logger = logging.getLogger(__name__)

COOKIE_NAME = "student_session"


def student_required(_func=None, *, json_response: bool = False):
    """
    Декоратор с необязательным аргументом json_response.
    Можно использовать как @student_required, так и @student_required(json_response=True).
    """

    def decorator(func):
        @functools.wraps(func)
        def wrapper(request, *args, **kwargs):
            token = request.COOKIES.get(COOKIE_NAME)
            if not token:
                logger.warning("Отсутствует токен в куках")
                return _unauthorized(json_response, request)

            student_id = get_student_id(token)
            if student_id is None:
                logger.warning(f"Токен не найден или истёк: token={token[:8]}...")
                return _unauthorized(json_response, request)

            student = (
                Student.objects
                .select_related("group", "group__course", "group__faculty")
                .filter(pk=student_id)
                .first()
            )
            if not student:
                logger.warning(f"Студент не найден в БД: student_id={student_id}")
                return _unauthorized(json_response, request)

            logger.debug(f"Успешная авторизация: student_id={student_id}")
            request.student = student
            request.session_token = token
            return func(request, *args, **kwargs)

        return wrapper

    if _func is not None:
        return decorator(_func)

    return decorator


def _unauthorized(json_response: bool, request):
    if json_response:
        return JsonResponse({"detail": "Не авторизован. Пожалуйста, войдите снова."}, status=401)
    return redirect("attempts:login")