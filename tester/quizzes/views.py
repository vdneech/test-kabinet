import json
import logging
from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from .models import Test, Question

logger = logging.getLogger(__name__)


def run_test_view(request, test_id):
    """
    Отображение страницы теста и передача всех вопросов со связанными опциями
    в формате JSON для фронтенда.
    """
    logger.info(f"Запуск теста: test_id={test_id}")
    # Оптимизируем запросы: сразу тянем вопросы, картинки, варианты ответов и пары соответствий
    test_suite = get_object_or_404(
        Test.objects.select_related('discipline').prefetch_related(
            'questions__images',
            'questions__answer_options',
            'questions__matching_pairs'
        ),
        id=test_id
    )

    questions_list = []
    for index, q in enumerate(test_suite.questions.all(), start=1):
        q_data = {
            "id": q.id,
            "number": index,
            "text": q.text,
            "type": q.type,
            "images": [img.image.url for img in q.images.all()],
            "answer_options": [],
            "matching_pairs": {}
        }

        if q.type in [Question.QuestionType.SINGLE, Question.QuestionType.MULTIPLE]:
            q_data["answer_options"] = [
                {"id": opt.id, "text": opt.text}
                for opt in q.answer_options.all()
            ]

        elif q.type == Question.QuestionType.MATCHING:
            pairs = q.matching_pairs.all()
            q_data["matching_pairs"] = {
                "left": [p.left_side for p in pairs],
                "right": [p.right_side for p in pairs]
            }

        questions_list.append(q_data)

    context = {
        'test_suite': test_suite,
        'test_title': str(test_suite),
        'questions_count': len(questions_list),
        'questions_json': json.dumps(questions_list, ensure_ascii=False)
    }

    return render(request, 'quizzes/run_test.html', context)


def submit_test_view(request, test_id):
    """
    Принимает ответы фронтенда в формате JSON, сверяет с реляционной БД
    и возвращает подробную статистику. Режим работы: Stateless.
    """
    logger.info(f"Отправка ответов на тест: test_id={test_id}")
    if request.method != 'POST':
        logger.warning(f"Неверный метод запроса: {request.method}")
        return JsonResponse({'error': 'Метод не поддерживается'}, status=405)

    test_suite = get_object_or_404(Test, id=test_id)

    try:
        user_data = json.loads(request.body)
        user_answers = user_data.get('answers', {})
    except json.JSONDecodeError:
        logger.error(f"Некорректный JSON в запросе: test_id={test_id}")
        return JsonResponse({'error': 'Некорректный JSON'}, status=400)

    questions = test_suite.questions.prefetch_related('answer_options', 'matching_pairs').all()

    total_questions = questions.count()
    correct_count = 0
    detailed_results = []

    for index, question in enumerate(questions, start=1):
        q_id_str = str(question.id)
        user_ans = user_answers.get(q_id_str)

        is_correct = False
        correct_info = None

        # Разбираем логику проверки под каждый тип вопроса
        if question.type == Question.QuestionType.SINGLE:
            # Ожидаем ID выбранного варианта (int или строка-число)
            correct_option = question.answer_options.filter(is_correct=True).first()
            if correct_option and user_ans and str(user_ans) == str(correct_option.id):
                is_correct = True
            correct_info = {
                "correct_option_id": correct_option.id if correct_option else None,
                "correct_option_text": correct_option.text if correct_option else ""
            }

        elif question.type == Question.QuestionType.MULTIPLE:
            # Ожидаем список ID выбранных вариантов: [12, 15]
            correct_options = question.answer_options.filter(is_correct=True)
            correct_ids = set(correct_options.values_list('id', flat=True))

            try:
                user_ids = set(int(x) for x in user_ans) if isinstance(user_ans, list) else set()
            except (ValueError, TypeError):
                user_ids = set()

            if user_ids == correct_ids and correct_ids:
                is_correct = True

            correct_info = {
                "correct_option_ids": list(correct_ids),
                "correct_options_text": [opt.text for opt in correct_options]
            }

        elif question.type == Question.QuestionType.MATCHING:
            # Ожидаем объект соответствий: {"Левая часть 1": "Правая часть 1", ...}
            db_pairs = {p.left_side: p.right_side for p in question.matching_pairs.all()}

            if isinstance(user_ans, dict) and user_ans == db_pairs:
                is_correct = True

            correct_info = {
                "correct_pairs": db_pairs
            }

        if is_correct:
            correct_count += 1

        detailed_results.append({
            'number': index,
            'question_id': question.id,
            'type': question.type,
            'is_correct': is_correct,
            'user_answer': user_ans,
            'correct_answer_data': correct_info
        })

    score_percentage = round((correct_count / total_questions) * 100, 1) if total_questions > 0 else 0
    logger.info(f"Результат теста: test_id={test_id}, правильных={correct_count}/{total_questions}, процент={score_percentage}%")

    return JsonResponse({
        'test_title': str(test_suite),
        'total_questions': total_questions,
        'correct_count': correct_count,
        'score_percentage': score_percentage,
        'details': detailed_results
    })