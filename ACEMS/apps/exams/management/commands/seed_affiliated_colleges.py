"""Load the real colleges affiliated with the University of Poonch Rawalakot (idempotent, no demo users)."""
from django.core.management.base import BaseCommand

from apps.academics.models import College

# code, name, location, gender type
AFFILIATED = [
    ('GBDCK', 'Govt. Boys Degree College Kahuta', 'Kahuta', 'BOYS'),
    ('BDCA', 'Boys Degree College, Abbaspur', 'Abbaspur', 'BOYS'),
    ('GDCA', 'Girls Degree College, Abbaspur', 'Abbaspur', 'GIRLS'),
    ('BDCH', 'Boys Degree College, Hajira', 'Hajira', 'BOYS'),
    ('GDCH', 'Girls Degree College, Hajira', 'Hajira', 'GIRLS'),
    ('MSCH', 'Muhammadan Science College, Hajira', 'Hajira', 'COED'),
    ('GBPGCB', 'Government Boys Post Graduate College Bagh', 'Bagh', 'BOYS'),
]


class Command(BaseCommand):
    help = 'Create (or refresh) the real affiliated colleges listed in the UPR LMS campus list.'

    def handle(self, *args, **opts):
        made = 0
        for code, name, loc, gender in AFFILIATED:
            _, created = College.objects.update_or_create(
                code=code, defaults={'name': name, 'location': loc, 'gender_type': gender, 'is_active': True})
            made += created
        self.stdout.write(self.style.SUCCESS(f'{made} created, {len(AFFILIATED) - made} refreshed.'))
