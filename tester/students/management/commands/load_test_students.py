import random
from django.core.management.base import BaseCommand
from django.db import transaction
from faker import Faker
from students.models import Student, Group, Faculty, Course


class Command(BaseCommand):
    help = "Загружает около 500 случайных студентов и учебные группы в базу данных"

    def handle(self, *args, **options):
        fake = Faker("ru_RU")

        self.stdout.write(self.style.WARNING("Начало загрузки данных..."))

        with transaction.atomic():

            group_names = set()
            while len(group_names) < 20:
                part1 = f"{random.randint(1, 9)}{random.randint(1, 9)}"
                part2 = f"{random.randint(1, 9)}{random.randint(1, 9)}"
                group_names.add(f"{part1}-{part2}")


            groups = []
            for name in group_names:
                course = random.randint(1, 5)
                fac, created = Faculty.objects.get_or_create(name=fake.text(max_nb_chars=50))
                course, created = Course.objects.get_or_create(number=course)
                group, created = Group.objects.get_or_create(
                    name=name,
                    faculty=fac,
                    course=course,
                )
                groups.append(group)

            self.stdout.write(f"Создано/проверено групп: {len(groups)}")

            students_to_create = []
            total_students = 500

            for _ in range(total_students):
                gender = random.choice(["male", "female"])

                if gender == "male":
                    first_name = fake.first_name_male()
                    middle_name = fake.middle_name_male()
                    last_name = fake.last_name_male()
                else:
                    first_name = fake.first_name_female()
                    middle_name = fake.middle_name_female()
                    last_name = fake.last_name_female()

                selected_group = random.choice(groups)

                student = Student(
                    first_name=first_name,
                    middle_name=middle_name,
                    last_name=last_name,
                    group=selected_group
                )
                students_to_create.append(student)

            Student.objects.bulk_create(students_to_create)

        self.stdout.write(
            self.style.SUCCESS(f"Успешно загружено {total_students} студентов!")
        )