"""Give every student without a registration number one in the long format (unique)."""
from django.core.management.base import BaseCommand

from apps.academics.models import StudentProfile
from apps.exams import student_admin as SAD


class Command(BaseCommand):
    help = 'Fill missing student registration numbers (long format, always unique).'

    def handle(self, *args, **opts):
        n = 0
        qs = StudentProfile.objects.select_related('user', 'college', 'program', 'admission_session').order_by('pk')
        for p in qs:
            if (p.registration_number or '').strip():
                continue
            reg = SAD.next_registration(p.college, p.program, p.admission_session)
            p.registration_number = reg
            p.save(update_fields=['registration_number'])
            p.user.registration_number = reg
            p.user.save(update_fields=['registration_number'])
            n += 1
            self.stdout.write(f'  roll {p.roll_number} -> {reg}')
        self.stdout.write(self.style.SUCCESS(f'{n} student(s) updated.'))
