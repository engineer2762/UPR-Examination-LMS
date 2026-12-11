"""Private (never publicly served) file storage for admission documents and notice attachments.

Files live outside MEDIA_ROOT and are only reachable through permission-checked views.
The location is read from settings on every access so tests/deployments can change it.
"""
import os

from django.conf import settings
from django.core.files.storage import FileSystemStorage


class PrivateStorage(FileSystemStorage):
    @property
    def base_location(self):
        return settings.PRIVATE_MEDIA_ROOT

    @property
    def location(self):
        return os.path.abspath(self.base_location)


def get_private_storage():
    return PrivateStorage()
