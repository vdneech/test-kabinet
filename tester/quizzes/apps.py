from django.apps import AppConfig


class QuizzesConfig(AppConfig):
    name = 'quizzes'
    verbose_name = 'Система тестирования'

    def ready(self):
        import quizzes.signals