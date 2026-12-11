"""Validation for uploaded documents (admission papers, notice attachments)."""
import os
import re

MAX_DOC_BYTES = 3 * 1024 * 1024
MAGIC = {
    'pdf': (b'%PDF', 'application/pdf'),
    'jpg': (b'\xff\xd8\xff', 'image/jpeg'),
    'jpeg': (b'\xff\xd8\xff', 'image/jpeg'),
    'png': (b'\x89PNG\r\n\x1a\n', 'image/png'),
}


class UploadError(ValueError):
    """Message is safe to show to the user."""


def check_upload(f, max_bytes=MAX_DOC_BYTES):
    """Return (content_type, safe_display_name). Accepts only real PDF / JPEG / PNG files."""
    if f is None:
        raise UploadError('Choose a file to upload.')
    if f.size > max_bytes:
        raise UploadError(f'Files must be {max_bytes // (1024 * 1024)} MB or smaller.')
    if f.size == 0:
        raise UploadError('The file is empty.')
    name = os.path.basename(f.name or 'file')
    ext = name.rsplit('.', 1)[-1].lower() if '.' in name else ''
    if ext not in MAGIC:
        raise UploadError('Only PDF, JPG or PNG files are allowed.')
    f.seek(0)
    head = f.read(8)
    f.seek(0)
    sig, ctype = MAGIC[ext]
    if not head.startswith(sig):
        raise UploadError('The file content does not match its type. Upload a real PDF, JPG or PNG.')
    safe = re.sub(r'[^A-Za-z0-9._ -]+', '_', name)[:100] or 'file'
    return ctype, safe
