# Тестирование проекта Tester

## Обзор

Проект покрыт тестами для всех трёх основных приложений:
- `students` - модели студентов, групп, курсов и отделений
- `quizzes` - модели тестов, вопросов, вариантов ответов и соответствий
- `attempts` - модели попыток прохождения тестов, ответы студентов, Redis-функции и декораторы

## Установка зависимостей

Для запуска тестов необходимо установить дополнительные зависимости:

```bash
pip install -r requirements.txt
```

В requirements.txt уже добавлены:
- `pytest==8.3.4` - фреймворк для тестирования
- `pytest-django==4.9.0` - интеграция pytest с Django
- `pytest-cov==6.0.0` - генерация отчётов о покрытии кода тестами

## Запуск тестов

### Запуск всех тестов

```bash
pytest
```

### Запуск тестов для конкретного приложения

```bash
# Тесты приложения students
pytest students/tests/

# Тесты приложения quizzes
pytest quizzes/tests/

# Тесты приложения attempts
pytest attempts/tests/
```

### Запуск конкретного тестового файла

```bash
pytest students/tests/test_models.py
```

### Запуск конкретного теста

```bash
pytest students/tests/test_models.py::TestStudentModel::test_create_student
```

### Запуск с выводом покрытия кода

```bash
pytest --cov=. --cov-report=html
```

После выполнения команды будет создана директория `htmlcov/` с HTML-отчётом о покрытии кода.

### Запуск с подробным выводом

```bash
pytest -v
```

## Структура тестов

### students/tests/

- `test_models.py` - тесты всех моделей приложения students
  - TestFacultyModel - тесты модели Faculty
  - TestCourseModel - тесты модели Course
  - TestGroupModel - тесты модели Group
  - TestStudentModel - тесты модели Student

### quizzes/tests/

- `test_models.py` - тесты всех моделей приложения quizzes
  - TestDisciplineModel - тесты модели Discipline
  - TestTestModel - тесты модели Test
  - TestQuestionModel - тесты модели Question
  - TestAnswerOptionModel - тесты модели AnswerOption
  - TestMatchingPairModel - тесты модели MatchingPair
  - TestQuestionImageModel - тесты модели QuestionImage
- `test_views.py` - тесты views приложения quizzes
  - TestQuizzesViews - тесты run_test_view и submit_test_view

### attempts/tests/

- `test_models.py` - тесты всех моделей приложения attempts
  - TestTestAttemptModel - тесты модели TestAttempt
  - TestStudentAnswerModel - тесты модели StudentAnswer
  - TestStudentMatchingAnswerModel - тесты модели StudentMatchingAnswer
- `test_redis.py` - тесты Redis-функций (с моками)
  - TestRedisFunctions - тесты всех функций из attempts/redis.py
- `test_decorators.py` - тесты декораторов
  - TestStudentRequiredDecorator - тесты декоратора student_required

## Логирование

Проект использует русскоязычное логирование. Логи записываются в:
- Консоль (stdout)
- Файл `logs/django.log`

### Уровни логирования

- `DEBUG` - детальная информация для отладки
- `INFO` - информационные сообщения о важных событиях
- `WARNING` - предупреждения о потенциальных проблемах
- `ERROR` - сообщения об ошибках

### Конфигурация логирования

Конфигурация находится в `tester/settings.py` в секции `LOGGING`.

### Примеры логов

- Создание сессии студента: `Создана сессия студента: student_id=123, token=abc123...`
- Успешный вход: `Успешный вход: student_id=123, token=abc123...`
- Открытие теста: `Открытие теста: student_id=123, test_id=456`
- Сохранение ответа: `Сохранение ответа: student_id=123, test_id=456`
- Завершение теста: `Завершение теста: student_id=123, test_id=456`

## CI/CD

Для интеграции с CI/CD можно использовать следующую команду:

```bash
pytest --cov=. --cov-report=xml --junitxml=test-results.xml
```

Это создаст:
- XML-отчёт о покрытии для Codecov/SonarQube
- XML-отчёт о результатах тестов для Jenkins/GitHub Actions

## Примечания

- Все тесты используют `@pytest.mark.django_db` для доступа к базе данных
- Тесты Redis-функций используют моки (unittest.mock.patch) для изоляции от реального Redis
- Тесты покрывают основные сценарии использования, но могут быть расширены
