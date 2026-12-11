"""
WSGI config for UPR Affiliated Colleges Examination & LMS project.
"""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'upr_core.settings')

application = get_wsgi_application()
