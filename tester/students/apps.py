from django.apps import AppConfig


class StudentsConfig(AppConfig):
    name = 'students'
    verbose_name = 'Студенты'

    def ready(self):
        import students.signals