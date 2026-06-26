import random
import logging
from typing import Optional

from django.db.models import Prefetch

from quizzes.models import AnswerOption, MatchingPair, Question, Test
from attempts.redis import get_cached_questions, set_cached_questions

logger = logging.getLogger(__name__)


def _load_all_questions(test: Test) -> list[dict]:
    """Загружает все вопросы теста из БД и возвращает их как список словарей."""
    questions = (
        Question.objects
        .filter(test=test)
        .prefetch_related(
            Prefetch("answer_options", queryset=AnswerOption.objects.all()),
            Prefetch("matching_pairs", queryset=MatchingPair.objects.all()),
            "images",
        )
        .order_by("id")
    )

    result = []
    for q in questions:
        item: dict = {
            "id": q.id,
            "text": q.text,
            "type": q.type,
            "images": [img.image.url for img in q.images.all()],
        }

        if q.type in ("single", "multiple"):
            options = list(q.answer_options.all())
            item["options"] = [{"id": o.id, "text": o.text} for o in options]

        elif q.type == "matching":
            pairs = list(q.matching_pairs.all())
            right_items = [p.right_side for p in pairs]
            item["left_items"] = [{"pair_id": p.id, "text": p.left_side} for p in pairs]
            item["right_items"] = right_items

        result.append(item)

    return result


def get_question_pool(test: Test) -> list[dict]:
    """Возвращает полный пул вопросов теста (с Redis-кешем)."""
    cached = get_cached_questions(test.id)
    if cached is not None:
        logger.debug(f"Вопросы получены из кеша: test_id={test.id}, количество={len(cached)}")
        return cached

    pool = _load_all_questions(test)
    if pool:
        set_cached_questions(test.id, pool)
        logger.info(f"Вопросы загружены из БД и закешированы: test_id={test.id}, количество={len(pool)}")
    return pool


def serialize_test(test: Test, question_ids_snapshot: Optional[list[int]] = None) -> dict:
    """Возвращает словарь, который уходит во фронтенд как questions_json."""
    pool = get_question_pool(test)

    if question_ids_snapshot:
        logger.debug(f"Восстановление snapshot: test_id={test.id}, количество вопросов={len(question_ids_snapshot)}")
        pool_by_id = {q["id"]: q for q in pool}
        selected = [pool_by_id[qid] for qid in question_ids_snapshot if qid in pool_by_id]
    else:
        count = min(test.questions_count, len(pool))
        selected = random.sample(pool, count) if pool else []
        logger.info(f"Выбраны случайные вопросы: test_id={test.id}, количество={len(selected)}")

    return {
        "questions": selected,
        "selected_ids": [q["id"] for q in selected],
    }