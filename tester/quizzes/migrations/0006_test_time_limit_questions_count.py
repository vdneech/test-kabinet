from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('quizzes', '0005_remove_test_groups_test_groups'),
    ]

    operations = [
        migrations.AddField(
            model_name='test',
            name='time_limit',
            field=models.PositiveSmallIntegerField(default=150, help_text='Время на прохождение теста в минутах', verbose_name='Лимит времени (минуты)'),
        ),
        migrations.AddField(
            model_name='test',
            name='questions_count',
            field=models.PositiveSmallIntegerField(default=50, help_text='Количество вопросов в тесте (не может превышать общее количество вопросов)', verbose_name='Количество вопросов'),
        ),
    ]
