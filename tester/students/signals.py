import logging
from django.db.models.signals import post_save, pre_delete
from django.dispatch import receiver

from .models import Student, Group, Faculty, Course

logger = logging.getLogger(__name__)


@receiver(post_save, sender=Student)
def log_student_save(sender, instance, created, **kwargs):
    if created:
        logger.info(f"Создан студент: id={instance.id}, name={instance.first_name} {instance.last_name}, group_id={instance.group_id}")
    else:
        logger.debug(f"Обновлён студент: id={instance.id}")


@receiver(pre_delete, sender=Student)
def log_student_delete(sender, instance, **kwargs):
    logger.warning(f"Удалён студент: id={instance.id}, name={instance.first_name} {instance.last_name}")


@receiver(post_save, sender=Group)
def log_group_save(sender, instance, created, **kwargs):
    if created:
        logger.info(f"Создана группа: id={instance.id}, name={instance.name}, course_id={instance.course_id}, faculty_id={instance.faculty_id}")
    else:
        logger.debug(f"Обновлена группа: id={instance.id}, name={instance.name}")


@receiver(pre_delete, sender=Group)
def log_group_delete(sender, instance, **kwargs):
    logger.warning(f"Удалена группа: id={instance.id}, name={instance.name}")


@receiver(post_save, sender=Faculty)
def log_faculty_save(sender, instance, created, **kwargs):
    if created:
        logger.info(f"Создано отделение: id={instance.id}, name={instance.name}")
    else:
        logger.debug(f"Обновлено отделение: id={instance.id}, name={instance.name}")


@receiver(pre_delete, sender=Faculty)
def log_faculty_delete(sender, instance, **kwargs):
    logger.warning(f"Удалено отделение: id={instance.id}, name={instance.name}")


@receiver(post_save, sender=Course)
def log_course_save(sender, instance, created, **kwargs):
    if created:
        logger.info(f"Создан курс: id={instance.id}, number={instance.number}")
    else:
        logger.debug(f"Обновлён курс: id={instance.id}, number={instance.number}")


@receiver(pre_delete, sender=Course)
def log_course_delete(sender, instance, **kwargs):
    logger.warning(f"Удалён курс: id={instance.id}, number={instance.number}")
