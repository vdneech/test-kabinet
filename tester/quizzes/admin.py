import json

from django.contrib import admin
from django.core.serializers.json import DjangoJSONEncoder
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.urls import path

from students.models import Group
from .models import AnswerOption, Discipline, MatchingPair, Question, QuestionImage, Test



def _save_test(request, test):
    """
    Принимает multipart/form-data:
      - meta_data  : JSON-строка со структурой теста (без файлов)
      - images_q_N : файлы изображений для вопроса с client_index == N
    Возвращает JsonResponse({'ok': True}) или JsonResponse({'error': '...'}, status=400/500).
    """
    try:
        raw = request.POST.get('meta_data')
        if not raw:
            return JsonResponse({'error': 'Отсутствует поле meta_data'}, status=400)

        data = json.loads(raw)
    except (ValueError, KeyError) as exc:
        return JsonResponse({'error': f'Ошибка разбора JSON: {exc}'}, status=400)

    disc_name = data.get('discipline_name', '').strip()
    if not disc_name:
        return JsonResponse({'error': 'Название дисциплины не может быть пустым'}, status=400)

    group_ids = data.get('groups')
    if group_ids is not None and isinstance(group_ids, list):
        test.groups.set(group_ids)

    discipline = test.discipline
    if discipline is None:
        discipline = Discipline.objects.create(name=disc_name)
        test.discipline = discipline
        test.save(update_fields=['discipline'])
    elif discipline.name != disc_name:
        discipline.name = disc_name
        discipline.save(update_fields=['name'])

    # ── 2. Вопросы ────────────────────────────────────────────────────────────
    questions_data = data.get('questions', [])

    for q_data in questions_data:
        q_id = q_data.get('id')
        deleted = q_data.get('_deleted', False)
        client_index = q_data.get('client_index')  # используется для привязки файлов

        # 2a. Удаление вопроса
        if deleted:
            if q_id:
                Question.objects.filter(pk=q_id, test=test).delete()
            continue

        q_text = (q_data.get('text') or '').strip()
        q_type = q_data.get('type', 'single')

        if not q_text:
            return JsonResponse({'error': 'Текст вопроса не может быть пустым'}, status=400)

        # 2b. Создание / получение вопроса
        if q_id:
            try:
                question = Question.objects.get(pk=q_id, test=test)
            except Question.DoesNotExist:
                return JsonResponse({'error': f'Вопрос id={q_id} не найден'}, status=400)
            question.text = q_text
            question.type = q_type
            question.save(update_fields=['text', 'type'])
        else:
            question = Question.objects.create(test=test, text=q_text, type=q_type)

        # 2c. Варианты ответов (single / multiple)
        if q_type in ('single', 'multiple'):
            # Сначала удаляем все пары соответствий, если они вдруг остались
            question.matching_pairs.all().delete()

            for opt_data in q_data.get('answer_options', []):
                opt_id = opt_data.get('id')
                opt_deleted = opt_data.get('_deleted', False)

                if opt_deleted:
                    if opt_id:
                        AnswerOption.objects.filter(pk=opt_id, question=question).delete()
                    continue

                opt_text = (opt_data.get('text') or '').strip()
                opt_correct = bool(opt_data.get('is_correct', False))

                if opt_id:
                    AnswerOption.objects.filter(pk=opt_id, question=question).update(
                        text=opt_text, is_correct=opt_correct
                    )
                else:
                    AnswerOption.objects.create(
                        question=question, text=opt_text, is_correct=opt_correct
                    )

        # 2d. Пары соответствия (matching)
        elif q_type == 'matching':
            # Удаляем обычные варианты ответов, если остались
            question.answer_options.all().delete()

            for pair_data in q_data.get('matching_pairs', []):
                pair_id = pair_data.get('id')
                pair_deleted = pair_data.get('_deleted', False)

                if pair_deleted:
                    if pair_id:
                        MatchingPair.objects.filter(pk=pair_id, question=question).delete()
                    continue

                left = (pair_data.get('left_side') or '').strip()
                right = (pair_data.get('right_side') or '').strip()

                if pair_id:
                    MatchingPair.objects.filter(pk=pair_id, question=question).update(
                        left_side=left, right_side=right
                    )
                else:
                    MatchingPair.objects.create(question=question, left_side=left, right_side=right)

        # 2e. Изображения
        # Сначала обрабатываем удаления уже существующих картинок
        for img_meta in q_data.get('images', []):
            if img_meta.get('_deleted') and img_meta.get('id'):
                QuestionImage.objects.filter(pk=img_meta['id'], question=question).delete()

        # Затем добавляем новые файлы (ключ images_q_{client_index})
        if client_index is not None:
            new_files = request.FILES.getlist(f'images_q_{client_index}')
            existing_count = question.images.count()
            for f in new_files:
                if existing_count >= 3:
                    break  # лимит
                QuestionImage.objects.create(question=question, image=f)
                existing_count += 1

    return JsonResponse({'ok': True})



@admin.register(Test)
class TestAdmin(admin.ModelAdmin):

    list_display = ('__str__', 'discipline', 'created_at', 'time_limit', 'questions_count')
    list_filter = ('discipline',)
    search_fields = ('discipline__name',)
    readonly_fields = ('created_at',)

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path(
                '<int:test_id>/custom-editor/',
                self.admin_site.admin_view(self.custom_editor_view),
                name='test-custom-editor',
            ),
        ]
        return custom_urls + urls

    def custom_editor_view(self, request, test_id):
        test = get_object_or_404(
            Test.objects.prefetch_related(
                'questions__answer_options',
                'questions__matching_pairs',
                'questions__images',
                'groups',
            ),
            pk=test_id,
        )

        if request.method == 'POST':
            return _save_test(request, test)

        questions_data = []
        for q in test.questions.all():
            questions_data.append({
                'id': q.id,
                'text': q.text,
                'type': q.type,
                'answer_options': [
                    {'id': opt.id, 'text': opt.text, 'is_correct': opt.is_correct}
                    for opt in q.answer_options.all()
                ],
                'matching_pairs': [
                    {'id': pair.id, 'left_side': pair.left_side, 'right_side': pair.right_side}
                    for pair in q.matching_pairs.all()
                ],
                'images': [
                    {'id': img.id, 'url': img.image.url}
                    for img in q.images.all()
                ],
            })

        context = {
            **self.admin_site.each_context(request),  # breadcrumbs, user, site header и т.д.
            'test': test,
            'questions_json': json.dumps(questions_data, cls=DjangoJSONEncoder),
            'title': f'Редактирование теста — {test.discipline}',
            'opts': self.model._meta,
            "groups": Group.objects.all(),
        }
        return render(request, 'admin/test_editor.html', context)

    def change_view(self, request, object_id, form_url='', extra_context=None):
        """Перехватываем стандартный change и редиректим на кастомный редактор."""
        from django.shortcuts import redirect
        from django.urls import reverse

        if 'custom' not in request.GET:
            return redirect(reverse('admin:test-custom-editor', args=[object_id]))

        return super().change_view(request, object_id, form_url, extra_context)


@admin.register(Discipline)
class DisciplineAdmin(admin.ModelAdmin):
    list_display = ('name',)
    search_fields = ('name',)
