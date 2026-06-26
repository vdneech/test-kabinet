import json
import time
import logging

from django.conf import settings
from django.db import transaction, IntegrityError
from django.db.models import Prefetch
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_GET, require_POST, require_http_methods

logger = logging.getLogger(__name__)

from quizzes.models import Test, Question
from students.models import Faculty, Group, Student

from .decorators import COOKIE_NAME, student_required
from .models import StudentAnswer, StudentMatchingAnswer, TestAttempt
from attempts.redis import (
    create_student_session,
    drop_student_session,
    finish_test_session,
    get_test_ttl,
    start_test_session,
)
from .serializers import serialize_test, get_question_pool


def _build_auth_tree() -> dict:
    """
    Дерево {faculty_id: {course_number: {group_id: {name, students: [...], tests: [...]}}}}
    """
    groups = (
        Group.objects
        .select_related("faculty", "course")
        .prefetch_related(
            "students",
            Prefetch("tests", queryset=Test.objects.all())
        )
        .all()
    )

    tree: dict = {}
    for group in groups:
        faculty_node = tree.setdefault(str(group.faculty_id), {})
        course_node = faculty_node.setdefault(str(group.course.number), {})
        course_node[str(group.id)] = {
            "name": group.name,
            "students": [
                {
                    "id": s.id,
                    "name": f"{s.last_name} {s.first_name} {s.middle_name or ''}".strip(),
                }
                for s in group.students.all()
            ],
            "tests": [
                {"id": t.id, "name": t.discipline.name}
                for t in group.tests.all()
            ],
        }
    return tree




@require_http_methods(["GET", "POST"])
@csrf_protect
def login_view(request):
    if request.method == "POST":
        student_id = request.POST.get("student")
        group_id = request.POST.get("group")
        test_id = request.POST.get("test")
        logger.info(f"Попытка входа: student_id={student_id}, group_id={group_id}, test_id={test_id}")

        student = (
            Student.objects
            .select_related("group", "group__course", "group__faculty")
            .filter(pk=student_id, group_id=group_id)
            .first()
        )
        if not student:
            logger.warning(f"Студент не найден: student_id={student_id}, group_id={group_id}")
            return render(request, "attempts/login.html", {
                "error": "Не удалось найти студента. Проверьте выбранные данные и попробуйте снова.",
                "faculties": Faculty.objects.all(),
                "auth_data_json": json.dumps(_build_auth_tree(), ensure_ascii=False),
            })

        token = create_student_session(student.id)
        logger.info(f"Успешный вход: student_id={student.id}, token={token[:8]}...")
        response = redirect("attempts:quiz", test_id=test_id)
        response.set_cookie(
            COOKIE_NAME,
            token,
            max_age=settings.SESSION_COOKIE_TTL,
            httponly=True,
            samesite="Lax",
            secure=not settings.DEBUG,
        )

        response.set_cookie(
            "test_id",
            test_id,
            max_age=settings.SESSION_COOKIE_TTL,
            httponly=True,
            samesite="Lax",
            secure=not settings.DEBUG,
        )
        return response

    return render(request, "attempts/login.html", {
        "faculties": Faculty.objects.all(),
        "auth_data_json": json.dumps(_build_auth_tree(), ensure_ascii=False),
    })


def logout_view(request):
    token = request.COOKIES.get(COOKIE_NAME)
    if token:
        logger.info(f"Выход студента: token={token[:8]}...")
        drop_student_session(token)
    response = redirect("attempts:login")
    response.delete_cookie(COOKIE_NAME)
    response.delete_cookie("test_id")
    return response




@require_GET
@student_required
def quiz_view(request, test_id):
    """
    Отдаёт страницу теста.

    Логика:
      1. Если студент уже завершил тест — сразу редиректим на страницу результата.
      2. Если у студента есть незавершённая попытка с зафиксированным набором вопросов —
         восстанавливаем ровно тот же набор (snapshot).
      3. Если попытки нет — создаём её, выбираем 50 случайных вопросов, сохраняем snapshot.
      4. Стартуем (идемпотентно) Redis-окно на 150 минут.
    """
    logger.info(f"Открытие теста: student_id={request.student.id}, test_id={test_id}")
    test = get_object_or_404(Test.objects.select_related("discipline"), pk=test_id)

    attempt = TestAttempt.objects.filter(student=request.student, test_id=test_id).first()

    if attempt and attempt.is_finished:
        logger.info(f"Тест уже завершён: student_id={request.student.id}, test_id={test_id}")
        return redirect("attempts:test_result", test_id=test_id)

    snapshot_ids = attempt.get_question_ids() if attempt else []
    pool = get_question_pool(test)
    print(f"[DEBUG] pool size: {len(pool)}, test_id: {test_id}")
    payload = serialize_test(test, question_ids_snapshot=snapshot_ids or None)
    print(f"[DEBUG] payload questions: {len(payload['questions'])}")
    payload = serialize_test(test, question_ids_snapshot=snapshot_ids or None)

    if not attempt:
        logger.info(f"Создание новой попытки: student_id={request.student.id}, test_id={test_id}")
        new_attempt = TestAttempt(student=request.student, test_id=test_id)
        new_attempt.set_question_ids(payload["selected_ids"])
        try:
            new_attempt.save()
        except IntegrityError:
            logger.warning(f"Попытка уже существует: student_id={request.student.id}, test_id={test_id}")
            attempt = TestAttempt.objects.get(student=request.student, test_id=test_id)
            if attempt.is_finished:
                return redirect("attempts:test_result", test_id=test_id)
            payload = serialize_test(test, question_ids_snapshot=attempt.get_question_ids())
    elif not snapshot_ids:
        attempt.set_question_ids(payload["selected_ids"])
        attempt.save(update_fields=["question_ids_snapshot"])

    ttl = start_test_session(request.session_token, test_id, test.time_limit)
    deadline_ts = int(time.time()) + ttl

    saved_answers = {}
    if attempt:
        for ans in attempt.answers.all():
            if ans.question_id not in saved_answers:
                saved_answers[ans.question_id] = {"option_ids": []}
            saved_answers[ans.question_id]["option_ids"].append(ans.selected_option_id)

        for ans in attempt.matching_answers.all():
            if ans.question_id not in saved_answers:
                saved_answers[ans.question_id] = {"pairs": []}
            saved_answers[ans.question_id]["pairs"].append({
                "left_pair_id": ans.left_pair_id,
                "right_side": ans.chosen_right_side
            })

    payload["test_id"] = test.id
    payload["deadline_ts"] = deadline_ts

    return render(request, "attempts/quiz.html", {
        "test_suite": test,
        "test_title": test.discipline.name if test.discipline else "Тест",
        "questions_count": len(payload["questions"]),
        "questions_json": payload,
        "saved_answers_json": saved_answers,
        "deadline_ts": deadline_ts,
    })



@require_GET
@student_required
def test_result_view(request, test_id):
    """
    Отдаёт HTML-страницу с результатом тестирования для данного студента.
    Доступна только после завершения попытки.
    """
    test = get_object_or_404(Test.objects.select_related("discipline"), pk=test_id)
    attempt = TestAttempt.objects.filter(
        student=request.student, test_id=test_id, is_finished=True
    ).first()

    if not attempt:
        return redirect("attempts:quiz", test_id=test_id)

    result = _grade_attempt(attempt)

    return render(request, "attempts/result.html", {
        "test": test,
        "test_title": test.discipline.name if test.discipline else "Тест",
        "attempt": attempt,
        "result": result,
        "student": request.student,
    })



@require_GET
@student_required(json_response=True)
def test_status_view(request, test_id):
    """Лёгкий опрос остатка времени — для восстановления таймера после reload."""
    ttl = get_test_ttl(request.session_token, test_id)
    if ttl is None:
        return JsonResponse({"active": False, "remaining_seconds": 0})
    return JsonResponse({"active": True, "remaining_seconds": ttl})



def _get_or_create_attempt(student, test_id):
    try:
        attempt, _ = TestAttempt.objects.get_or_create(
            student=student, test_id=test_id,
            defaults={"started_at": timezone.now()},
        )
    except IntegrityError:
        attempt = TestAttempt.objects.get(student=student, test_id=test_id)
    return attempt


def _save_answer(attempt, question, body) -> dict:
    """
    Сохраняет ответ на ОДИН вопрос (upsert).
    Бросает ValueError при некорректных данных.
    """
    answer_type = body.get("type") or question.type

    if answer_type in ("single", "multiple"):
        option_ids = body.get("option_ids")
        if option_ids is None and body.get("option_id") is not None:
            option_ids = [body["option_id"]]
        if not isinstance(option_ids, list) or not option_ids:
            raise ValueError("Не выбран вариант ответа.")

        try:
            option_ids = {int(oid) for oid in option_ids}
        except (TypeError, ValueError):
            raise ValueError("Некорректный формат варианта ответа.")

        valid_options = list(question.answer_options.all())
        valid_ids = {o.id for o in valid_options}
        if not option_ids.issubset(valid_ids):
            raise ValueError("Передан вариант ответа из другого вопроса.")
        if answer_type == "single" and len(option_ids) > 1:
            raise ValueError("Для этого вопроса допустим только один вариант ответа.")

        with transaction.atomic():
            StudentAnswer.objects.filter(attempt=attempt, question=question).delete()
            StudentAnswer.objects.bulk_create([
                StudentAnswer(attempt=attempt, question=question, selected_option_id=oid)
                for oid in option_ids
            ])

        correct_ids = {o.id for o in valid_options if o.is_correct}
        return {
            "is_correct": correct_ids == option_ids,
            "correct_option_ids": sorted(correct_ids),
        }

    elif answer_type == "matching":
        pairs = body.get("pairs")
        if not isinstance(pairs, list) or not pairs:
            raise ValueError("Не переданы пары соответствия.")

        valid_pairs = list(question.matching_pairs.all())
        valid_pair_ids = {p.id for p in valid_pairs}

        rows = []
        given_map = {}
        for item in pairs:
            try:
                left_pair_id = int(item.get("left_pair_id"))
            except (TypeError, ValueError):
                raise ValueError("Некорректные данные пары соответствия.")
            chosen_right_side = (item.get("right_side") or "").strip()
            if left_pair_id not in valid_pair_ids or not chosen_right_side:
                raise ValueError("Некорректные данные пары соответствия.")
            rows.append(StudentMatchingAnswer(
                attempt=attempt, question=question,
                left_pair_id=left_pair_id, chosen_right_side=chosen_right_side,
            ))
            given_map[left_pair_id] = chosen_right_side

        with transaction.atomic():
            StudentMatchingAnswer.objects.filter(attempt=attempt, question=question).delete()
            StudentMatchingAnswer.objects.bulk_create(rows)

        correct_map = {p.id: p.right_side for p in valid_pairs}
        return {
            "is_correct": given_map == correct_map,
            "correct_pairs": correct_map,
        }

    raise ValueError("Неизвестный тип вопроса.")


@require_POST
@student_required(json_response=True)
def submit_answer_view(request, test_id):
    """
    Принимает ОДИН ответ на ОДИН вопрос (instant-режим).
    """
    logger.info(f"Сохранение ответа: student_id={request.student.id}, test_id={test_id}")
    ttl = get_test_ttl(request.session_token, test_id)
    if ttl is None:
        logger.warning(f"Время на тест истекло: student_id={request.student.id}, test_id={test_id}")
        return JsonResponse({"detail": "Время на тест истекло."}, status=410)

    try:
        body = json.loads(request.body)
    except (json.JSONDecodeError, TypeError):
        return JsonResponse({"detail": "Некорректный JSON."}, status=400)

    question = (
        Question.objects
        .filter(pk=body.get("question_id"), test_id=test_id)
        .prefetch_related("answer_options", "matching_pairs")
        .first()
    )
    if not question:
        return JsonResponse({"detail": "Вопрос не найден в этом тесте."}, status=404)

    attempt = _get_or_create_attempt(request.student, test_id)
    if attempt.is_finished:
        return JsonResponse({"detail": "Тест уже завершён, изменить ответы нельзя."}, status=409)

    try:
        info = _save_answer(attempt, question, body)
    except ValueError as exc:
        return JsonResponse({"detail": str(exc)}, status=400)

    return JsonResponse({"detail": "Ответ сохранён.", **info}, status=200)


@require_POST
@student_required(json_response=True)
def submit_test_view(request, test_id):
    """
    Принимает ответы на ВЕСЬ тест или их часть (bulk-режим / автосохранение).
    """
    ttl = get_test_ttl(request.session_token, test_id)
    if ttl is None:
        return JsonResponse({"detail": "Время на тест истекло."}, status=410)

    try:
        body = json.loads(request.body)
    except (json.JSONDecodeError, TypeError):
        return JsonResponse({"detail": "Некорректный JSON."}, status=400)

    answers = body.get("answers")
    if not isinstance(answers, list):
        return JsonResponse({"detail": "Ожидался список answers."}, status=400)

    question_ids = [a.get("question_id") for a in answers]
    questions = {
        q.id: q for q in
        Question.objects.filter(test_id=test_id, id__in=question_ids)
        .prefetch_related("answer_options", "matching_pairs")
    }

    attempt = _get_or_create_attempt(request.student, test_id)
    if attempt.is_finished:
        return JsonResponse({"detail": "Тест уже завершён, изменить ответы нельзя."}, status=409)

    errors = []
    with transaction.atomic():
        for item in answers:
            question = questions.get(item.get("question_id"))
            if not question:
                errors.append({"question_id": item.get("question_id"), "error": "Вопрос не найден."})
                continue
            try:
                _save_answer(attempt, question, item)
            except ValueError as exc:
                errors.append({"question_id": question.id, "error": str(exc)})

    status_code = 207 if errors else 200
    return JsonResponse({"detail": "Ответы обработаны.", "errors": errors}, status=status_code)



def _grade_attempt(attempt) -> dict:
    """
    Подсчитывает результат по сохранённым ответам.
    Учитывает только вопросы из зафиксированного snapshot студента.
    """
    snapshot_ids = attempt.get_question_ids()

    qs = attempt.test.questions.prefetch_related("answer_options", "matching_pairs")
    if snapshot_ids:
        qs = qs.filter(id__in=snapshot_ids)
    questions = list(qs)

    single_multi: dict[int, set] = {}
    for ans in attempt.answers.select_related("question"):
        single_multi.setdefault(ans.question_id, set()).add(ans.selected_option_id)

    matching: dict[int, dict] = {}
    for ans in attempt.matching_answers.select_related("question"):
        matching.setdefault(ans.question_id, {})[ans.left_pair_id] = ans.chosen_right_side

    correct_count = 0
    details = []
    for question in questions:
        if question.type in ("single", "multiple"):
            correct_ids = {o.id for o in question.answer_options.all() if o.is_correct}
            given_ids = single_multi.get(question.id, set())
            is_correct = bool(correct_ids) and correct_ids == given_ids
        else:
            pairs = list(question.matching_pairs.all())
            given_map = matching.get(question.id, {})
            is_correct = bool(pairs) and all(
                given_map.get(p.id) == p.right_side for p in pairs
            ) and len(given_map) == len(pairs)

        correct_count += int(is_correct)
        details.append({"question_id": question.id, "is_correct": is_correct})

    total = len(questions)
    return {
        "correct": correct_count,
        "total": total,
        "percentage": round(correct_count / total * 100, 1) if total else 0,
        "details": details,
    }


@require_POST
@student_required(json_response=True)
def finish_test_view(request, test_id):
    """
    Завершает попытку, считает результат по сохранённым ответам,
    возвращает JSON с результатом и URL страницы результата.
    """
    logger.info(f"Завершение теста: student_id={request.student.id}, test_id={test_id}")
    attempt = TestAttempt.objects.filter(student=request.student, test_id=test_id).first()
    if not attempt:
        logger.warning(f"Попытка не найдена: student_id={request.student.id}, test_id={test_id}")
        return JsonResponse({"detail": "Попытка не найдена. Тест ещё не был начат."}, status=404)

    if not attempt.is_finished:
        result = _grade_attempt(attempt)
        attempt.is_finished = True
        attempt.finished_at = timezone.now()
        attempt.score = result["correct"]
        attempt.save(update_fields=["is_finished", "finished_at", "score"])
    else:
        result = _grade_attempt(attempt)

    finish_test_session(request.session_token, test_id)

    from django.urls import reverse
    result["result_url"] = reverse("attempts:test_result", kwargs={"test_id": test_id})
    return JsonResponse(result, status=200)
