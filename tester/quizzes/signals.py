import logging
from django.db.models.signals import post_save, pre_delete
from django.dispatch import receiver

from .models import Discipline, Test, Question, AnswerOption, MatchingPair, QuestionImage

logger = logging.getLogger(__name__)


@receiver(post_save, sender=Discipline)
def log_discipline_save(sender, instance, created, **kwargs):
    if created:
        logger.info(f"Создана дисциплина: id={instance.id}, name={instance.name}")
    else:
        logger.debug(f"Обновлена дисциплина: id={instance.id}, name={instance.name}")


@receiver(pre_delete, sender=Discipline)
def log_discipline_delete(sender, instance, **kwargs):
    logger.warning(f"Удалена дисциплина: id={instance.id}, name={instance.name}")


@receiver(post_save, sender=Test)
def log_test_save(sender, instance, created, **kwargs):
    if created:
        logger.info(f"Создан тест: id={instance.id}, discipline_id={instance.discipline_id}")
    else:
        logger.debug(f"Обновлён тест: id={instance.id}")


@receiver(pre_delete, sender=Test)
def log_test_delete(sender, instance, **kwargs):
    logger.warning(f"Удалён тест: id={instance.id}, discipline_id={instance.discipline_id}")


@receiver(post_save, sender=Question)
def log_question_save(sender, instance, created, **kwargs):
    if created:
        logger.info(f"Создан вопрос: id={instance.id}, test_id={instance.test_id}, type={instance.type}")
    else:
        logger.debug(f"Обновлён вопрос: id={instance.id}")


@receiver(pre_delete, sender=Question)
def log_question_delete(sender, instance, **kwargs):
    logger.warning(f"Удалён вопрос: id={instance.id}, test_id={instance.test_id}")


@receiver(post_save, sender=AnswerOption)
def log_answer_option_save(sender, instance, created, **kwargs):
    if created:
        logger.debug(f"Создан вариант ответа: id={instance.id}, question_id={instance.question_id}")


@receiver(post_save, sender=MatchingPair)
def log_matching_pair_save(sender, instance, created, **kwargs):
    if created:
        logger.debug(f"Создана пара соответствия: id={instance.id}, question_id={instance.question_id}")


@receiver(post_save, sender=QuestionImage)
def log_question_image_save(sender, instance, created, **kwargs):
    if created:
        logger.debug(f"Создано изображение вопроса: id={instance.id}, question_id={instance.question_id}")
