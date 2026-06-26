"""
Management command для стресс-тестирования системы тестирования.

Симулирует реальную нагрузку на базу данных:
- Создание тестовых данных (студенты, группы, тесты, вопросы)
- Симуляция прохождения тестов
- Измерение производительности
- Проверка целостности данных

Использование:
    python manage.py stress_test --students 100 --tests 10 --questions 50 --attempts 1000
"""

import logging
import time
import random
from datetime import datetime, timedelta
from django.core.management.base import BaseCommand
from django.db import transaction, connection, models
from django.db.utils import IntegrityError
from django.utils import timezone

from students.models import Student, Group, Faculty, Course
from quizzes.models import Discipline, Test, Question, AnswerOption, MatchingPair, QuestionImage
from attempts.models import TestAttempt, StudentAnswer, StudentMatchingAnswer

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Стресс-тестирование системы тестирования с реальными запросами в БД'

    def add_arguments(self, parser):
        parser.add_argument(
            '--students',
            type=int,
            default=100,
            help='Количество студентов для создания'
        )
        parser.add_argument(
            '--groups',
            type=int,
            default=10,
            help='Количество групп для создания'
        )
        parser.add_argument(
            '--tests',
            type=int,
            default=5,
            help='Количество тестов для создания'
        )
        parser.add_argument(
            '--questions',
            type=int,
            default=50,
            help='Количество вопросов в каждом тесте'
        )
        parser.add_argument(
            '--attempts',
            type=int,
            default=500,
            help='Количество попыток прохождения тестов для симуляции'
        )
        parser.add_argument(
            '--cleanup',
            action='store_true',
            help='Удалить тестовые данные после завершения'
        )
        parser.add_argument(
            '--skip-data-generation',
            action='store_true',
            help='Пропустить генерацию тестовых данных (использовать существующие)'
        )

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Начало стресс-тестирования...'))
        logger.info('Начало стресс-тестирования')
        
        start_time = time.time()
        
        # Параметры теста
        num_students = options['students']
        num_groups = options['groups']
        num_tests = options['tests']
        num_questions = options['questions']
        num_attempts = options['attempts']
        cleanup = options['cleanup']
        skip_generation = options['skip_data_generation']
        
        self.stdout.write(f'Параметры теста:')
        self.stdout.write(f'  Студентов: {num_students}')
        self.stdout.write(f'  Групп: {num_groups}')
        self.stdout.write(f'  Тестов: {num_tests}')
        self.stdout.write(f'  Вопросов на тест: {num_questions}')
        self.stdout.write(f'  Попыток: {num_attempts}')
        self.stdout.write(f'  Очистка после: {cleanup}')
        
        results = {}
        
        try:
            # Генерация тестовых данных
            if not skip_generation:
                self.stdout.write('\nГенерация тестовых данных...')
                results['data_generation'] = self.generate_test_data(
                    num_students, num_groups, num_tests, num_questions
                )
            else:
                self.stdout.write('\nПропуск генерации данных...')
                results['data_generation'] = {'skipped': True}
            
            # Стресс-тестирование: симуляция прохождения тестов
            self.stdout.write('\nСимуляция прохождения тестов...')
            results['attempts'] = self.simulate_test_attempts(num_attempts)
            
            # Проверка целостности данных
            self.stdout.write('\nПроверка целостности данных...')
            results['integrity'] = self.check_data_integrity()
            
            # Измерение производительности
            self.stdout.write('\nИзмерение производительности...')
            results['performance'] = self.measure_performance()
            
            total_time = time.time() - start_time
            
            # Вывод результатов
            self.print_results(results, total_time)
            
            # Очистка
            if cleanup:
                self.stdout.write('\nОчистка тестовых данных...')
                self.cleanup_test_data()
                self.stdout.write(self.style.SUCCESS('Очистка завершена'))
            
            self.stdout.write(self.style.SUCCESS(f'\nСтресс-тестирование завершено за {total_time:.2f} сек'))
            logger.info(f'Стресс-тестирование завершено за {total_time:.2f} сек')
            
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Ошибка: {str(e)}'))
            logger.error(f'Ошибка стресс-тестирования: {str(e)}', exc_info=True)
            raise

    def generate_test_data(self, num_students, num_groups, num_tests, num_questions):
        """Генерирует тестовые данные"""
        start_time = time.time()
        
        # Создание отделений
        self.stdout.write('  Создание отделений...')
        faculties = []
        for i in range(3):
            faculty = Faculty.objects.create(name=f'Отделение {i+1}')
            faculties.append(faculty)
        
        # Создание курсов
        self.stdout.write('  Создание курсов...')
        courses = []
        for i in range(4):
            course = Course.objects.create(number=i+1)
            courses.append(course)
        
        # Создание групп
        self.stdout.write('  Создание групп...')
        groups = []
        for i in range(num_groups):
            group = Group.objects.create(
                name=f'Г-{i+1:02d}',
                course=random.choice(courses),
                faculty=random.choice(faculties)
            )
            groups.append(group)
        
        # Создание дисциплин
        self.stdout.write('  Создание дисциплин...')
        disciplines = []
        discipline_names = ['Математика', 'Физика', 'Информатика', 'Химия', 'Биология']
        for name in discipline_names[:num_tests]:
            discipline = Discipline.objects.create(name=name)
            disciplines.append(discipline)
        
        # Создание тестов
        self.stdout.write('  Создание тестов...')
        tests = []
        for i, discipline in enumerate(disciplines):
            test = Test.objects.create(
                discipline=discipline,
                time_limit=random.randint(60, 180),
                questions_count=num_questions
            )
            test.groups.add(*random.sample(groups, min(len(groups), 3)))
            tests.append(test)
        
        # Создание вопросов
        self.stdout.write(f'  Создание вопросов ({num_questions * num_tests} шт)...')
        question_types = ['single', 'multiple', 'matching']
        for test in tests:
            for i in range(num_questions):
                q_type = random.choice(question_types)
                question = Question.objects.create(
                    text=f'Вопрос {i+1} для теста {test.id}',
                    type=q_type,
                    test=test
                )
                
                if q_type in ['single', 'multiple']:
                    # Создаём варианты ответов
                    num_options = random.randint(3, 5)
                    correct_count = 1 if q_type == 'single' else random.randint(1, num_options - 1)
                    correct_indices = random.sample(range(num_options), correct_count)
                    
                    for j in range(num_options):
                        AnswerOption.objects.create(
                            text=f'Вариант {j+1}',
                            is_correct=j in correct_indices,
                            question=question
                        )
                else:
                    # Создаём пары соответствия
                    num_pairs = random.randint(3, 5)
                    for j in range(num_pairs):
                        MatchingPair.objects.create(
                            left_side=f'Лево {j+1}',
                            right_side=f'Право {j+1}',
                            question=question
                        )
        
        # Создание студентов
        self.stdout.write(f'  Создание студентов ({num_students} шт)...')
        students = []
        first_names = ['Иван', 'Петр', 'Сергей', 'Алексей', 'Дмитрий', 'Андрей', 'Максим', 'Артём']
        last_names = ['Иванов', 'Петров', 'Сидоров', 'Козлов', 'Новиков', 'Морозов', 'Волков', 'Соколов']
        middle_names = ['Иванович', 'Петрович', 'Сергеевич', 'Алексеевич', 'Дмитриевич']
        
        for i in range(num_students):
            student = Student.objects.create(
                first_name=random.choice(first_names),
                last_name=random.choice(last_names),
                middle_name=random.choice(middle_names) if random.random() > 0.3 else None,
                group=random.choice(groups)
            )
            students.append(student)
        
        elapsed = time.time() - start_time
        
        result = {
            'faculties': len(faculties),
            'courses': len(courses),
            'groups': len(groups),
            'disciplines': len(disciplines),
            'tests': len(tests),
            'questions': Question.objects.count(),
            'students': len(students),
            'time': elapsed
        }
        
        self.stdout.write(self.style.SUCCESS(f'  Данные созданы за {elapsed:.2f} сек'))
        logger.info(f'Тестовые данные созданы: {result}')
        
        return result

    def simulate_test_attempts(self, num_attempts):
        """Симулирует прохождение тестов"""
        start_time = time.time()
        
        students = list(Student.objects.all())
        tests = list(Test.objects.all())
        
        if not students or not tests:
            self.stdout.write(self.style.WARNING('  Нет данных для симуляции'))
            return {'error': 'no_data'}
        
        successful_attempts = 0
        failed_attempts = 0
        total_questions_answered = 0
        
        self.stdout.write(f'  Симуляция {num_attempts} попыток...')
        
        for i in range(num_attempts):
            try:
                student = random.choice(students)
                test = random.choice(tests)
                
                # Создаём попытку
                attempt = TestAttempt.objects.create(
                    student=student,
                    test=test,
                    started_at=timezone.now() - timedelta(minutes=random.randint(1, 150))
                )
                
                # Получаем вопросы теста
                questions = list(test.questions.prefetch_related('answer_options', 'matching_pairs')[:50])
                question_ids = [q.id for q in questions]
                attempt.set_question_ids(question_ids)
                attempt.save(update_fields=['question_ids_snapshot'])
                
                # Симулируем ответы
                for question in questions:
                    if question.type in ['single', 'multiple']:
                        options = list(question.answer_options.all())
                        if options:
                            # Случайно выбираем правильные или неправильные ответы
                            if random.random() > 0.3:  # 70% шанс правильного ответа
                                correct_options = [o for o in options if o.is_correct]
                                if correct_options:
                                    if question.type == 'single':
                                        selected = [random.choice(correct_options)]
                                    else:
                                        selected = correct_options
                                else:
                                    selected = [random.choice(options)]
                            else:
                                selected = [random.choice(options)]
                            
                            for option in selected:
                                StudentAnswer.objects.create(
                                    attempt=attempt,
                                    question=question,
                                    selected_option=option
                                )
                                total_questions_answered += 1
                    else:
                        pairs = list(question.matching_pairs.all())
                        if pairs:
                            for pair in pairs:
                                # Случайно выбираем правильный или неправильный ответ
                                if random.random() > 0.3:
                                    chosen_right = pair.right_side
                                else:
                                    other_pairs = [p for p in pairs if p.id != pair.id]
                                    chosen_right = random.choice(other_pairs).right_side if other_pairs else pair.right_side
                                
                                StudentMatchingAnswer.objects.create(
                                    attempt=attempt,
                                    question=question,
                                    left_pair=pair,
                                    chosen_right_side=chosen_right
                                )
                                total_questions_answered += 1
                
                # Завершаем попытку
                attempt.is_finished = True
                attempt.finished_at = attempt.started_at + timedelta(minutes=random.randint(10, 120))
                attempt.score = random.randint(0, len(questions))
                attempt.save(update_fields=['is_finished', 'finished_at', 'score'])
                
                successful_attempts += 1
                
                # Прогресс
                if (i + 1) % 100 == 0:
                    self.stdout.write(f'    Обработано {i + 1}/{num_attempts} попыток...')
                    
            except Exception as e:
                failed_attempts += 1
                logger.error(f'Ошибка при симуляции попытки: {str(e)}')
        
        elapsed = time.time() - start_time
        
        result = {
            'total': num_attempts,
            'successful': successful_attempts,
            'failed': failed_attempts,
            'questions_answered': total_questions_answered,
            'time': elapsed,
            'avg_time_per_attempt': elapsed / num_attempts if num_attempts > 0 else 0
        }
        
        self.stdout.write(self.style.SUCCESS(f'  Симуляция завершена за {elapsed:.2f} сек'))
        self.stdout.write(f'  Успешно: {successful_attempts}, Ошибок: {failed_attempts}')
        logger.info(f'Симуляция попыток завершена: {result}')
        
        return result

    def check_data_integrity(self):
        """Проверяет целостность данных"""
        start_time = time.time()
        
        issues = []
        
        # Проверка уникальности попыток
        self.stdout.write('  Проверка уникальности попыток...')
        duplicate_attempts = TestAttempt.objects.values('student', 'test').annotate(
            count=models.Count('id')
        ).filter(count__gt=1)
        
        if duplicate_attempts.exists():
            issues.append(f'Найдены дубликаты попыток: {duplicate_attempts.count()}')
        
        # Проверка соответствия snapshot и реальных вопросов
        self.stdout.write('  Проверка snapshot вопросов...')
        attempts_with_snapshot = TestAttempt.objects.exclude(question_ids_snapshot='')
        for attempt in attempts_with_snapshot[:100]:  # Проверяем первые 100
            snapshot_ids = attempt.get_question_ids()
            if snapshot_ids:
                existing_count = attempt.test.questions.filter(id__in=snapshot_ids).count()
                if existing_count != len(snapshot_ids):
                    issues.append(f'Несоответствие snapshot в попытке {attempt.id}')
        
        # Проверка ответов без попытки
        self.stdout.write('  Проверка ответов без попытки...')
        orphan_answers = StudentAnswer.objects.exclude(
            attempt__in=TestAttempt.objects.all()
        ).count()
        if orphan_answers > 0:
            issues.append(f'Ответов без попытки: {orphan_answers}')
        
        # Проверка соответствия ответов вопросам
        self.stdout.write('  Проверка соответствия ответов вопросам...')
        mismatched_answers = StudentAnswer.objects.exclude(
            question__test=models.F('attempt__test')
        ).count()
        if mismatched_answers > 0:
            issues.append(f'Ответов не соответствующих тесту: {mismatched_answers}')
        
        elapsed = time.time() - start_time
        
        result = {
            'issues_found': len(issues),
            'issues': issues[:10],  # Первые 10 проблем
            'time': elapsed
        }
        
        if issues:
            self.stdout.write(self.style.WARNING(f'  Найдено проблем: {len(issues)}'))
            for issue in issues[:5]:
                self.stdout.write(f'    - {issue}')
        else:
            self.stdout.write(self.style.SUCCESS('  Проблем не найдено'))
        
        logger.info(f'Проверка целостности завершена: {result}')
        
        return result

    def measure_performance(self):
        """Измеряет производительность ключевых операций"""
        from django.db import models
        
        start_time = time.time()
        results = {}
        
        # Тест 1: Выборка студентов
        self.stdout.write('  Тест: выборка студентов...')
        t1 = time.time()
        students = list(Student.objects.select_related('group', 'group__course', 'group__faculty').all()[:100])
        results['select_students'] = time.time() - t1
        
        # Тест 2: Выборка попыток
        self.stdout.write('  Тест: выборка попыток...')
        t1 = time.time()
        attempts = list(TestAttempt.objects.select_related('student', 'test', 'test__discipline').all()[:100])
        results['select_attempts'] = time.time() - t1
        
        # Тест 3: Выборка с ответами
        self.stdout.write('  Тест: выборка с ответами...')
        t1 = time.time()
        attempt = TestAttempt.objects.prefetch_related('answers', 'matching_answers').first()
        if attempt:
            _ = list(attempt.answers.all())
            _ = list(attempt.matching_answers.all())
        results['select_with_answers'] = time.time() - t1
        
        # Тест 4: Подсчёт результатов
        self.stdout.write('  Тест: подсчёт результатов...')
        t1 = time.time()
        from attempts.views import _grade_attempt
        if attempts:
            _ = _grade_attempt(attempts[0])
        results['grade_attempt'] = time.time() - t1
        
        # Тест 5: Агрегация
        self.stdout.write('  Тест: агрегация данных...')
        t1 = time.time()
        stats = TestAttempt.objects.aggregate(
            total=models.Count('id'),
            finished=models.Count('id', filter=models.Q(is_finished=True)),
            avg_score=models.Avg('score')
        )
        results['aggregation'] = time.time() - t1
        
        # Тест 6: Сложный запрос с join
        self.stdout.write('  Тест: сложный запрос...')
        t1 = time.time()
        results_by_group = TestAttempt.objects.values(
            'student__group__name'
        ).annotate(
            attempts=models.Count('id'),
            avg_score=models.Avg('score')
        ).order_by('-attempts')
        _ = list(results_by_group[:10])
        results['complex_query'] = time.time() - t1
        
        elapsed = time.time() - start_time
        
        results['total_time'] = elapsed
        
        self.stdout.write(self.style.SUCCESS(f'  Тесты производительности завершены за {elapsed:.2f} сек'))
        for test_name, test_time in results.items():
            if test_name != 'total_time':
                self.stdout.write(f'    {test_name}: {test_time:.4f} сек')
        
        logger.info(f'Тесты производительности: {results}')
        
        return results

    def cleanup_test_data(self):
        """Удаляет тестовые данные"""
        # Удаляем в правильном порядке из-за foreign keys
        StudentMatchingAnswer.objects.all().delete()
        StudentAnswer.objects.all().delete()
        TestAttempt.objects.all().delete()
        QuestionImage.objects.all().delete()
        AnswerOption.objects.all().delete()
        MatchingPair.objects.all().delete()
        Question.objects.all().delete()
        Test.objects.all().delete()
        Student.objects.all().delete()
        Group.objects.all().delete()
        Course.objects.all().delete()
        Faculty.objects.all().delete()
        Discipline.objects.all().delete()
        
        logger.info('Тестовые данные удалены')

    def print_results(self, results, total_time):
        """Выводит результаты тестирования"""
        self.stdout.write('\n' + '=' * 60)
        self.stdout.write('РЕЗУЛЬТАТЫ СТРЕСС-ТЕСТИРОВАНИЯ')
        self.stdout.write('=' * 60)
        
        if 'data_generation' in results:
            dg = results['data_generation']
            if dg.get('skipped'):
                self.stdout.write('\nГенерация данных: ПРОПУЩЕНА')
            else:
                self.stdout.write(f'\nГенерация данных:')
                self.stdout.write(f'  Отделений: {dg["faculties"]}')
                self.stdout.write(f'  Курсов: {dg["courses"]}')
                self.stdout.write(f'  Групп: {dg["groups"]}')
                self.stdout.write(f'  Дисциплин: {dg["disciplines"]}')
                self.stdout.write(f'  Тестов: {dg["tests"]}')
                self.stdout.write(f'  Вопросов: {dg["questions"]}')
                self.stdout.write(f'  Студентов: {dg["students"]}')
                self.stdout.write(f'  Время: {dg["time"]:.2f} сек')
        
        if 'attempts' in results:
            att = results['attempts']
            if att.get('error'):
                self.stdout.write(f'\nСимуляция попыток: ОШИБКА - {att["error"]}')
            else:
                self.stdout.write(f'\nСимуляция попыток:')
                self.stdout.write(f'  Всего: {att["total"]}')
                self.stdout.write(f'  Успешно: {att["successful"]}')
                self.stdout.write(f'  Ошибок: {att["failed"]}')
                self.stdout.write(f'  Ответов на вопросы: {att["questions_answered"]}')
                self.stdout.write(f'  Время: {att["time"]:.2f} сек')
                self.stdout.write(f'  Среднее время на попытку: {att["avg_time_per_attempt"]:.4f} сек')
        
        if 'integrity' in results:
            integrity = results['integrity']
            self.stdout.write(f'\nПроверка целостности:')
            self.stdout.write(f'  Найдено проблем: {integrity["issues_found"]}')
            if integrity['issues']:
                for issue in integrity['issues']:
                    self.stdout.write(f'    - {issue}')
            self.stdout.write(f'  Время: {integrity["time"]:.2f} сек')
        
        if 'performance' in results:
            perf = results['performance']
            self.stdout.write(f'\nПроизводительность:')
            for test_name, test_time in perf.items():
                if test_name != 'total_time':
                    self.stdout.write(f'  {test_name}: {test_time:.4f} сек')
            self.stdout.write(f'  Общее время: {perf["total_time"]:.2f} сек')
        
        self.stdout.write(f'\nОбщее время тестирования: {total_time:.2f} сек')
        self.stdout.write('=' * 60)
