"""Convert every existing profile photo to the standard square JPEG.

    python manage.py normalize_profile_photos

Photos uploaded before the photo update may be PNG / WebP / non-square. Roll number slip PDFs
embed JPEG only, so run this once. Photos that are already JPEG are left untouched.
"""
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from PIL import Image

from apps.accounts.photos import PhotoError, process_profile_photo


class Command(BaseCommand):
    help = 'Convert existing profile photos to square JPEG.'

    def handle(self, *args, **opts):
        done = skipped = failed = 0
        for user in get_user_model().objects.exclude(profile_photo=''):
            field = user.profile_photo
            try:
                with field.open('rb') as fh:
                    fmt = Image.open(fh).format
                if fmt == 'JPEG':
                    skipped += 1
                    continue
                field.open('rb')
                processed = process_profile_photo(field.file, user.username)
                old = field.name
                field.close()
                user.profile_photo.save(processed.name, processed, save=False)
                user.save(update_fields=['profile_photo'])
                user.profile_photo.storage.delete(old)
                done += 1
            except (PhotoError, OSError, ValueError) as exc:
                failed += 1
                self.stderr.write(f'{user.username}: {exc}')
        self.stdout.write(self.style.SUCCESS(f'Converted {done}, already JPEG {skipped}, failed {failed}.'))
