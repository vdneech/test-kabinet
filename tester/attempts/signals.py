import logging
from django.db.models.signals import post_save, pre_delete
from django.dispatch import receiver

from .models import TestAttempt, StudentAnswer, StudentMatchingAnswer

logger = logging.getLogger(__name__)


@receiver(post_save, sender=TestAttempt)
def log_test_attempt_save(sender, instance, created, **kwargs):
    if created:
        logger.info(f"Создана попытка прохождения теста: id={instance.id}, student_id={instance.student_id}, test_id={instance.test_id}")
    else:
        logger.debug(f"Обновлена попытка прохождения теста: id={instance.id}, is_finished={instance.is_finished}")


@receiver(pre_delete, sender=TestAttempt)
def log_test_attempt_delete(sender, instance, **kwargs):
    logger.warning(f"Удалена попытка прохождения теста: id={instance.id}, student_id={instance.student_id}, test_id={instance.test_id}")


@receiver(post_save, sender=StudentAnswer)
def log_student_answer_save(sender, instance, created, **kwargs):
    if created:
        logger.debug(f"Сохранён ответ студента: attempt_id={instance.attempt_id}, question_id={instance.question_id}, option_id={instance.selected_option_id}")


@receiver(post_save, sender=StudentMatchingAnswer)
def log_student_matching_answer_save(sender, instance, created, **kwargs):
    if created:
        logger.debug(f"Сохранён ответ на соответствие: attempt_id={instance.attempt_id}, question_id={instance.question_id}, left_pair_id={instance.left_pair_id}")
