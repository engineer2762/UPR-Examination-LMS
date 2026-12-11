"""Copy the application photograph to the profile photo of admitted students who have none."""
from django.core.management.base import BaseCommand

from apps.academics.models import AdmissionApplication
from apps.exams import student_admin as SAD


class Command(BaseCommand):
    help = 'Set the profile photo of admitted students from their admission application photograph.'

    def handle(self, *args, **opts):
        n = 0
        for a in AdmissionApplication.objects.filter(student__isnull=False).select_related('student__user'):
            u = a.student.user
            if u.profile_photo:
                continue
            if SAD.attach_application_photo(a.student, a):
                n += 1
                self.stdout.write(f'  roll {a.student.roll_number}: photo set')
        self.stdout.write(self.style.SUCCESS(f'{n} student(s) updated.'))
