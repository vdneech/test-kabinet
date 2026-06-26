# Test-Kabinet – Система тестирования студентов

Django-приложение для проведения тестирования студентов с поддержкой различных типов вопросов, Redis-кеширования и экспорта ведомостей в DOCX.

## Требования

- Python 3.11+
- Docker и Docker Compose
- Redis

## Локальная разработка

### 1. Установка виртуального окружения

```bash
python3 -m venv venv
source venv/bin/activate
```

### 2. Установка зависимостей

```bash
pip install -r tester/requirements.txt
```

### 3. Запуск через Docker Compose (рекомендуется)

```bash
docker compose -f docker-compose.dev.yml up -d --build
```

### 4. Создание суперпользователя

```bash
docker compose exec django python manage.py createsuperuser
```

### 5. Доступ к сервисам

- Веб-сервис: http://localhost:8000
- Админ-панель: http://localhost:8000/admin
- Redis: localhost:6379

## Production развертывание

### 1. Настройка переменных окружения

Скопируйте `.env.example` в `.env` и настройте параметры:

```bash
cp .env.example .env
```

### 2. Запуск через Docker Compose

```bash
docker compose -f docker-compose.production.yml up -d --build
```

### 3. Выполнение миграций

```bash
docker compose exec django python manage.py migrate
```

### 4. Создание суперпользователя

```bash
docker compose exec django python manage.py createsuperuser
```

### 5. Сбор статики

```bash
docker compose exec django python manage.py collectstatic --noinput
```

## Структура проекта

```
tester/
├── attempts/          # Приложение попыток прохождения тестов
├── quizzes/           # Приложение тестов и вопросов
├── students/          # Приложение студентов и групп
├── tester/            # Настройки проекта
├── static/            # Статические файлы
├── media/             # Медиа файлы
└── logs/              # Логи приложения
```

## Возможности

- **Типы вопросов**: одиночный выбор, множественный выбор, установление соответствия
- **Redis-кеширование**: сессии студентов, пул вопросов, тестовые окна
- **Экспорт ведомостей**: генерация DOCX для студентов и групп
- **Фильтрация**: по дате, группе, отделению
- **Логирование**: русскоязычные логи всех операций
- **Стресс-тестирование**: management command для нагрузочного тестирования

## Команды управления

### Стресс-тестирование

```bash
docker compose exec django python manage.py stress_test --students 100 --attempts 500
```

### Тесты

```bash
docker compose exec django pytest
```

### Логи

```bash
docker compose logs -f django
```

## Конфигурация

### Настройки тестов

В админке для каждого теста можно настроить:
- **Лимит времени** (в минутах) – время на прохождение теста
- **Количество вопросов** – число вопросов в тесте (не может превышать общее количество)

### Настройки Redis

- Сессии студентов: TTL из `SESSION_COOKIE_TTL` (по умолчанию 9120 сек)
- Тестовые окна: TTL из `test.time_limit` (в минутах)
- Пул вопросов: TTL 3600 сек

## Документация

- [Тестирование](TESTING.md) – инструкция по запуску тестов
- [Экспорт ведомостей](DOCUMENTS.md) – руководство по экспорту
- [Стресс-тестирование](STRESS_TEST.md) – руководство по нагрузочному тестированию

## Лицензия

MIT
