"""Headless-browser smoke test: log in as each demo role and open every portal page.
Usage: python tools/smoke.py [base_url]   (server must be running with seeded data)"""
import sys, re, os, glob
from playwright.sync_api import sync_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8765'
ROOT = os.path.join(os.path.dirname(__file__), '..', 'frontend', 'templates')
USERS = {'super_admin': 'controller.upr', 'college_admin': 'pvdc.admin', 'teacher': 't01',
         'student': 'PVDC-BSCS-25-001'}
SKIP = {'attendance.html', 'attendance_monitoring.html', 'attendance_records.html', 'attendance_summary.html',
        'student_form.html', 'student_detail.html'}
PW = 'Upr@12345'

# In sandboxes without internet the CDN bootstrap script cannot load; serve a local copy for testing only.
import glob as _g
OFFLINE_BS = (_g.glob('/usr/local/lib/python3*/dist-packages/mkdocs/themes/mkdocs/js/bootstrap.bundle.min.js') or [None])[0]


OFFLINE_CSS = (_g.glob('/usr/local/lib/python3*/dist-packages/mkdocs/themes/mkdocs/css/bootstrap.min.css') or [None])[0]


def offline_routes(ctx):
    if OFFLINE_CSS and os.environ.get('UPR_OFFLINE', '1') == '1':
        ctx.route('**/bootstrap.min.css', lambda r: r.fulfill(path=OFFLINE_CSS, content_type='text/css') if 'cdn' in r.request.url else r.continue_())
    if OFFLINE_BS and os.environ.get('UPR_OFFLINE', '1') == '1':
        ctx.route('**/bootstrap.bundle.min.js', lambda r: r.fulfill(path=OFFLINE_BS, content_type='application/javascript') if 'cdn' in r.request.url else r.continue_())


def run():
    bad = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        for role, user in USERS.items():
            ctx = b.new_context()
            page = ctx.new_page()
            errs = []
            page.on('pageerror', lambda e: errs.append(str(e)))
            page.on('console', lambda m: errs.append('console: ' + m.text) if m.type == 'error' and 'cdn' not in m.text.lower() and 'Failed to load resource' not in m.text else None)
            page.goto(BASE + '/login/')
            page.fill('input[name=username]', user)
            page.fill('input[name=password]', PW)
            page.click('button[type=submit]')
            page.wait_for_load_state('load')
            assert '/login' not in page.url, f'login failed for {user}: {page.url}'
            files = sorted(os.path.basename(f) for f in glob.glob(os.path.join(ROOT, role, '*.html')))
            for f in files:
                if f in SKIP:
                    continue
                errs.clear()
                r = page.goto(f'{BASE}/templates/{role}/{f}')
                page.wait_for_timeout(250)
                title = page.inner_text('h1.page-title') if page.query_selector('h1.page-title') else ''
                denied = page.query_selector('.upr-main .alert-danger')
                status = r.status if r else 0
                on_page = page.url.endswith(f'/templates/{role}/{f}')
                ok = status == 200 and not errs and not denied and on_page
                print(('OK   ' if ok else 'FAIL ') + f'{role}/{f} [{status}] {title}')
                if not ok:
                    bad.append((role, f, status, list(errs)[:3], bool(denied)))
            ctx.close()
        b.close()
    print('\nFAILURES:', len(bad))
    for x in bad:
        print(' ', x)
    return len(bad)


if __name__ == '__main__':
    sys.exit(1 if run() else 0)
