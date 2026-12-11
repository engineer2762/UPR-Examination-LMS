"""Profile-photo helpers shared by every upload path.

* process_profile_photo(): validates a real JPEG / PNG / WebP image, fixes phone rotation,
  centre-crops it to a square and re-encodes it as a JPEG (max 600 x 600). Storing one
  format means the browser, the print view and the PDF slip can all use the same file.
* photo_url(): the public URL with a cache-busting version, or '' when there is no photo.
"""
import io
import re
import uuid

from django.core.files.base import ContentFile
from PIL import Image, ImageOps, UnidentifiedImageError

MAX_UPLOAD_BYTES = 5 * 1024 * 1024
MIN_SIDE = 150
OUTPUT_SIDE = 600
MAX_PIXELS = 40_000_000
BAD_IMAGE = 'Choose a valid JPEG, PNG or WebP image.'


class PhotoError(ValueError):
    """Raised with a message that is safe to show to the user."""


def process_profile_photo(upload, basename='photo'):
    if upload.size > MAX_UPLOAD_BYTES:
        raise PhotoError('Profile photos must be 5 MB or smaller.')
    try:
        upload.seek(0)
        probe = Image.open(upload)
        if probe.format not in ('JPEG', 'PNG', 'WEBP'):
            raise PhotoError(BAD_IMAGE)
        if probe.width * probe.height > MAX_PIXELS:
            raise PhotoError('That image is too large. Use a photo under 40 megapixels.')
        probe.verify()
        upload.seek(0)
        img = Image.open(upload)
        img = ImageOps.exif_transpose(img)
        if img.width < MIN_SIDE or img.height < MIN_SIDE:
            raise PhotoError(f'The photo is too small. Use at least {MIN_SIDE} x {MIN_SIDE} pixels.')
        if img.mode in ('RGBA', 'LA') or (img.mode == 'P' and 'transparency' in img.info):
            rgba = img.convert('RGBA')
            flat = Image.new('RGB', rgba.size, (255, 255, 255))
            flat.paste(rgba, mask=rgba.split()[-1])
            img = flat
        else:
            img = img.convert('RGB')
        side = min(OUTPUT_SIDE, img.width, img.height)
        img = ImageOps.fit(img, (side, side), method=Image.LANCZOS, centering=(0.5, 0.35))
    except PhotoError:
        raise
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError, Image.DecompressionBombError):
        raise PhotoError(BAD_IMAGE)
    buf = io.BytesIO()
    img.save(buf, 'JPEG', quality=88, optimize=True)
    safe = re.sub(r'[^A-Za-z0-9_-]+', '-', str(basename)).strip('-') or 'photo'
    return ContentFile(buf.getvalue(), name=f'{safe}-{uuid.uuid4().hex[:8]}.jpg')


def photo_url(user):
    """Public URL of the user's photo (with ?v= so a new upload shows immediately), or ''."""
    field = getattr(user, 'profile_photo', None)
    if not field:
        return ''
    try:
        url = field.url
        if not field.storage.exists(field.name):
            return ''
    except Exception:
        return ''
    try:
        return f'{url}?v={int(field.storage.get_modified_time(field.name).timestamp())}'
    except Exception:
        return url
