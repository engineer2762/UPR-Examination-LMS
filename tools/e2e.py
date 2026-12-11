"""End-to-end browser test: real UI clicks -> real database writes.
Runs against a THROWAWAY database (never touches db.sqlite3):  python tools/e2e.py"""
import os, subprocess, sys, time, signal, sqlite3, shutil, tempfile
from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
PORT = 8766
BASE = f'http://127.0.0.1:{PORT}'
DB = os.path.join(tempfile.gettempdir(), 'upr_e2e.sqlite3')
ENV = dict(os.environ, SQLITE_PATH=DB)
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
results = []


def check(name, cond, extra=''):
    results.append((name, bool(cond)))
    print(('PASS ' if cond else 'FAIL ') + name + (f'  [{extra}]' if extra and not cond else ''))


def q(sql, *a):
    c = sqlite3.connect(DB)
    try:
        return c.execute(sql, a).fetchall()
    finally:
        c.close()


def login(browser, user):
    ctx = browser.new_context()
    offline_routes(ctx)
    page = ctx.new_page()
    page.errors = []
    page.on('pageerror', lambda e: page.errors.append(str(e)))
    page.goto(BASE + '/login/')
    page.fill('input[name=username]', user)
    page.fill('input[name=password]', PW)
    page.click('button[type=submit]')
    page.wait_for_load_state('load')
    return ctx, page


def modal_click(page, text):
    page.click(f'.modal.show .modal-footer button:has-text("{text}")')
    page.wait_for_load_state('load')
    page.wait_for_timeout(400)


def main():
    if os.path.exists(DB):
        os.remove(DB)
    subprocess.check_call([sys.executable, 'manage.py', 'migrate', '-v', '0'], cwd=ROOT, env=ENV)
    subprocess.check_call([sys.executable, 'manage.py', 'seed_demo'], cwd=ROOT, env=ENV, stdout=subprocess.DEVNULL)
    srv = subprocess.Popen([sys.executable, 'manage.py', 'runserver', str(PORT), '--noreload'], cwd=ROOT, env=ENV,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    try:
        time.sleep(4)
        with sync_playwright() as p:
            b = p.chromium.launch()
            # ---------------- University admin ----------------
            ctx, pg = login(b, 'controller.upr')
            pg.goto(BASE + '/templates/super_admin/colleges.html')
            pg.click('#addBtn')
            pg.fill('.modal.show input[name=name]', 'E2E Test College')
            pg.fill('.modal.show input[name=code]', 'E2E')
            pg.fill('.modal.show input[name=loc]', 'Rawalakot')
            pg.fill('.modal.show textarea[name=programs], .modal.show input[name=programs]', 'BS Computer Science')
            modal_click(pg, 'Save')
            check('SA: college created and persisted in DB', q("select count(*) from academics_college where code='E2E'")[0][0] == 1)
            check('SA: new college visible in table after reload', 'E2E Test College' in pg.content())
            pg.goto(BASE + '/templates/super_admin/colleges.html')
            pg.click('#addBtn')
            pg.fill('.modal.show input[name=name]', 'Dup')
            pg.fill('.modal.show input[name=code]', 'E2E')
            pg.fill('.modal.show input[name=loc]', 'X')
            pg.click('.modal.show .modal-footer button:has-text("Save")')
            pg.wait_for_timeout(600)
            check('SA: duplicate college code rejected with message', 'already exists' in pg.content())
            check('SA: duplicate not stored', q("select count(*) from academics_college where code='E2E'")[0][0] == 1)
            # central lock through the marks-control page
            pg.goto(BASE + '/templates/super_admin/marks_control.html')
            pg.wait_for_selector('#T1 tbody tr')
            before = q("select count(*) from exams_courselock where is_locked=1 and central=1")[0][0]
            pg.click('#T1 [data-act=lock]:not([disabled]) >> nth=0')
            pg.wait_for_selector('.modal.show')
            modal_click(pg, 'Lock')
            after = q("select count(*) from exams_courselock where is_locked=1 and central=1")[0][0]
            check('SA: central lock persisted', after == before + 1, f'{before}->{after}')
            check('SA: no JS errors', not pg.errors, str(pg.errors))
            ctx.close()

            # ---------------- Teacher marks ----------------
            ctx, pg = login(b, 't01')
            pg.goto(BASE + '/templates/teacher/marks_entry.html?course=CS-301')
            pg.wait_for_selector('input.mk-v')
            inputs = pg.query_selector_all('input.mk-v')
            for i, el in enumerate(inputs):
                el.fill(str(5 + (i % 4)))
            pg.click('#saveDraft')
            pg.wait_for_load_state('load'); pg.wait_for_timeout(500)
            n = q("""select count(*) from exams_marksentry e join exams_markssheet s on s.id=e.sheet_id
                     join academics_courseoffering o on o.id=s.offering_id join academics_course c on c.id=o.course_id
                     where c.code='CS-301' and s.component='Quiz' and e.obtained is not null""")[0][0]
            check('Teacher: draft marks saved to DB', n == len(inputs), f'{n}/{len(inputs)}')
            pg.reload(); pg.wait_for_selector('input.mk-v')
            vals = [e.input_value() for e in pg.query_selector_all('input.mk-v')]
            check('Teacher: draft marks reload from DB', all(v != '' for v in vals), str(vals))
            pg.fill('input.mk-v >> nth=0', '99')
            pg.click('#saveDraft'); pg.wait_for_timeout(600)
            check('Teacher: out-of-range marks rejected (client)', q("select count(*) from exams_marksentry where obtained=99")[0][0] == 0)
            pg.reload(); pg.wait_for_selector('input.mk-v')
            pg.click('a[data-tab=submission]')
            pg.click('#submit'); pg.wait_for_selector('.modal.show')
            modal_click(pg, 'Submit marks')
            st = q("""select s.status from exams_markssheet s join academics_courseoffering o on o.id=s.offering_id
                      join academics_course c on c.id=o.course_id where c.code='CS-301' and s.component='Quiz'""")[0][0]
            check('Teacher: submit persisted', st == 'Submitted', st)
            pg.goto(BASE + '/templates/teacher/marks_entry.html?course=CS-502')
            pg.wait_for_selector('input.mk-v')
            check('Teacher: centrally locked course is read-only', pg.query_selector('input.mk-v').is_disabled())
            check('Teacher: no JS errors', not pg.errors, str(pg.errors))
            ctx.close()

            # ---------------- College admin ----------------
            ctx, pg = login(b, 'pvdc.admin')
            pg.goto(BASE + '/templates/college_admin/teachers.html')
            pg.click('#addBtn')
            pg.fill('.modal.show input[name=name]', 'E2E Teacher')
            pg.fill('.modal.show input[name=id]', 'e2e.t')
            pg.fill('.modal.show input[name=email]', 'e2e@x.pk')
            pg.fill('.modal.show input[name=dept]', 'Computer Science')
            modal_click(pg, 'Save')
            r = q("select college_code, role from accounts_customuser where username='e2e.t'")
            check('CA: teacher created inside own college only', r == [('PVDC', 'TEACHER')], str(r))
            check('CA: no JS errors', not pg.errors, str(pg.errors))
            ctx.close()

            # ---------------- Student ----------------
            pend = q("""select u.username from academics_studentprofile p join accounts_customuser u on u.id=p.user_id
                        where p.college_id=(select id from academics_college where code='PVDC') and p.status='ACTIVE'
                        and not exists(select 1 from academics_studentenrollment e where e.student_id=p.id)
                        and not exists(select 1 from exams_penalty x where x.student_id=p.id) limit 1""")
            if pend:
                ctx, pg = login(b, pend[0][0])
                pg.goto(BASE + '/templates/student/registration.html')
                pg.wait_for_selector('#regForm')
                boxes = pg.query_selector_all('#regForm input[type=checkbox]:not(:disabled)')
                chk = pg.query_selector('#confirmDetails, #regForm input[type=checkbox][id*=onfirm]')
                for bx in boxes:
                    if bx != chk:
                        bx.check()
                if chk:
                    chk.check()
                pg.click('#regForm button[type=submit]')
                pg.wait_for_selector('.modal.show')
                modal_click(pg, 'Submit Registration')
                n = q("select count(*) from academics_studentenrollment e join academics_studentprofile p on p.id=e.student_id join accounts_customuser u on u.id=p.user_id where u.username=?", pend[0][0])[0][0]
                check('Student: course registration persisted', n >= 1, f'{pend[0][0]} -> {n}')
                check('Student: no JS errors', not pg.errors, str(pg.errors))
                ctx.close()
            ctx, pg = login(b, 'PVDC-BSCS-25-001')
            pg.goto(BASE + '/templates/student/password.html')
            pg.fill('#pwOld', PW); pg.fill('#pwNew', 'N3w!Passw0rd#x'); pg.fill('#pwNew2', 'N3w!Passw0rd#x')
            pg.click('#pwForm button[type=submit]'); pg.wait_for_timeout(800)
            ctx.close()
            ctx2 = b.new_context(); offline_routes(ctx2); p2 = ctx2.new_page()
            p2.goto(BASE + '/login/'); p2.fill('input[name=username]', 'PVDC-BSCS-25-001'); p2.fill('input[name=password]', 'N3w!Passw0rd#x')
            p2.click('button[type=submit]'); p2.wait_for_load_state('load')
            check('Student: password changed - new password logs in', '/login' not in p2.url, p2.url)
            ctx2.close()
            # ---------------- Security via browser ----------------
            ctx, pg = login(b, 'PVDC-BSCS-26-001') if False else login(b, 'pvdc.admin')
            r = pg.goto(BASE + '/templates/super_admin/dashboard.html')
            check('Security: college admin blocked from super-admin page', r.status == 403)
            ctx.close()
            b.close()
    finally:
        os.killpg(os.getpgid(srv.pid), signal.SIGTERM)
    bad = [n for n, ok in results if not ok]
    print(f'\n{len(results) - len(bad)}/{len(results)} e2e checks passed')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
