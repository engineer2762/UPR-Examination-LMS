"""
ASGI config for UPR Affiliated Colleges Examination & LMS project.
"""

import os

from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'upr_core.settings')

application = get_asgi_application()
