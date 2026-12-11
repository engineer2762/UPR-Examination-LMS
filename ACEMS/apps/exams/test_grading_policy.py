"""UPR Grading System & Promotion Criteria (policy section 12 / 12.1)."""
from decimal import Decimal
from fractions import Fraction
from types import SimpleNamespace
from unittest import mock

from django.test import SimpleTestCase

from apps.exams import services as S

D = Decimal

# The policy table, transcribed row by row from the UPR Grading System page (marks % -> grade point).
LEFT = ['2.0', '2.0', '2.0', '2.1', '2.1', '2.1', '2.2', '2.2', '2.2', '2.3', '2.3', '2.3', '2.4', '2.4', '2.4',
        '2.5', '2.5', '2.5', '2.6', '2.6', '2.6', '2.7', '2.7', '2.7', '2.8', '2.8', '2.8', '2.9', '2.9', '2.9']   # 50.0 .. 64.5
RIGHT = ['3.0', '3.0', '3.0', '3.1', '3.1', '3.1', '3.2', '3.2', '3.2', '3.3', '3.3', '3.3', '3.4', '3.4', '3.4',
         '3.5', '3.5', '3.5', '3.6', '3.6', '3.6', '3.7', '3.7', '3.7', '3.8', '3.8', '3.8', '3.9', '3.9', '3.9']  # 65.0 .. 79.5
POLICY_TABLE = ([(Fraction(50) + Fraction(i, 2), 'C', D(gp)) for i, gp in enumerate(LEFT)]
                + [(Fraction(65) + Fraction(i, 2), 'B', D(gp)) for i, gp in enumerate(RIGHT)])


class GradeTableTests(SimpleTestCase):
    def test_every_row_of_the_policy_table(self):
        self.assertEqual(len(POLICY_TABLE), 60)
        for pct, letter, gp in POLICY_TABLE:
            self.assertEqual(S.grade_for(pct), (letter, gp), f'{float(pct)}%')
            self.assertEqual(S.grade_for(float(pct)), (letter, gp), f'float {float(pct)}%')

    def test_table_ends(self):
        for pct in (D('0'), D('25'), D('49.9'), D('49.99')):
            self.assertEqual(S.grade_for(pct), ('F', D('0.0')))
        self.assertEqual(S.grade_for(80), ('A', D('4.0')))
        self.assertEqual(S.grade_for(80.0), ('A', D('4.0')))
        self.assertEqual(S.grade_for(100), ('A', D('4.0')))

    def test_values_between_the_printed_half_percent_steps(self):
        # A mark takes the grade point of the step it has reached, never the next one up.
        self.assertEqual(S.grade_for(D('51.49')), ('C', D('2.0')))
        self.assertEqual(S.grade_for(D('51.5')), ('C', D('2.1')))
        self.assertEqual(S.grade_for(D('64.99')), ('C', D('2.9')))
        self.assertEqual(S.grade_for(D('65.0')), ('B', D('3.0')))
        self.assertEqual(S.grade_for(D('79.99')), ('B', D('3.9')))
        self.assertEqual(S.grade_for(D('50.0')), ('C', D('2.0')))

    def test_boundary_is_exact_not_rounded(self):
        # 49.996% displays as 50.0 when rounded to one decimal but is below the pass mark.
        self.assertEqual(S.grade_for(Fraction(49996, 1000)), ('F', D('0.0')))

    def test_grade_points_never_exceed_four(self):
        top = max(gp for _, _, gp in POLICY_TABLE)
        self.assertLess(top, D('4.0'))


def _student(degree='BS', sem=1, prior_cgpa=None, prior_credits=0, standing=None, relegation_used=False,
             cleared_backlog=False):
    rr = SimpleNamespace(prior_cgpa=None if prior_cgpa is None else D(prior_cgpa), prior_credits=prior_credits,
                         prior_standing=standing or S.STANDING_GOOD, relegation_used=relegation_used,
                         cleared_backlog=cleared_backlog)
    return SimpleNamespace(program=SimpleNamespace(degree_type=degree, code='X'),
                           current_semester=SimpleNamespace(number=sem), result=rr)


def _offs(*specs):
    """specs: (credit_hours, pct). Returns (offerings, course_result stub)."""
    offs = [SimpleNamespace(id=i, course=SimpleNamespace(code=f'C{i}', title=f'Course {i}', credit_hours=cr))
            for i, (cr, _) in enumerate(specs)]
    pcts = {o.id: pct for o, (_, pct) in zip(offs, specs)}

    def fake(student, off, cache=None):
        pct = pcts[off.id]
        letter, gp = S.grade_for(pct)
        return {'total': 100, 'obt': float(pct), 'pct': round(float(pct), 1), 'grade': letter,
                'points': float(gp), 'passed': letter != 'F'}
    return offs, fake


def record(student, *specs):
    offs, fake = _offs(*specs)
    with mock.patch.object(S, 'course_result', fake):
        return S.build_record(student, None, offs)


def status(student, *specs):
    offs, fake = _offs(*specs)
    with mock.patch.object(S, 'course_result', fake):
        rec = S.build_record(student, None, offs)
        return S.compute_dmc_status(student, rec, None, offs), rec


class GpaCgpaTests(SimpleTestCase):
    def test_gpa_is_credit_weighted(self):
        # 3cr@85% (4.0) + 3cr@72% (3.4) + 1cr@50% (2.0) = (12 + 10.2 + 2) / 7 = 3.4571
        rec = record(_student(), (3, 85), (3, 72), (1, 50))
        self.assertEqual(rec['gpa'], '3.46')
        self.assertEqual(rec['cgpa'], '3.46')

    def test_failed_course_counts_zero_points_in_gpa(self):
        # 3cr@80% (4.0) + 3cr@40% (F, 0.0) -> 12 / 6 = 2.00
        rec = record(_student(), (3, 80), (3, 40))
        self.assertEqual(rec['gpa'], '2.00')

    def test_cgpa_includes_earlier_semesters(self):
        # prior 3.00 over 60 credits, this semester 24.2 points over 7 credits: (180 + 24.2) / 67 = 3.0478
        rec = record(_student(sem=2, prior_cgpa='3.00', prior_credits=60), (3, 85), (3, 72), (1, 50))
        self.assertEqual(rec['gpa'], '3.46')
        self.assertEqual(rec['cgpa'], '3.05')

    def test_rounding_is_half_up(self):
        # (2.0 + 2.0 + 2.0 + 2.1) / 4 = 2.025 -> 2.03 (float/banker's rounding would give 2.02)
        rec = record(_student(), (1, 50), (1, 50), (1, 50), (1, 51.5))
        self.assertEqual(rec['gpa'], '2.03')

    def test_incomplete_semester_has_no_standing(self):
        offs, fake = _offs((3, 70), (3, 70))
        with mock.patch.object(S, 'course_result', lambda st, o, c=None: None if o.id == 1 else fake(st, o)):
            rec = S.build_record(_student(), None, offs)
        self.assertFalse(rec['complete'])
        self.assertIsNone(rec['standing'])


class GraduationTests(SimpleTestCase):
    def test_bachelors_need_cgpa_2_00(self):
        # final semester of BS (8): all courses passed
        st, rec = status(_student('BS', 8), (3, 50), (3, 50))      # GPA = CGPA = 2.00
        self.assertEqual(rec['cgpa'], '2.00')
        self.assertEqual(st, 'Passed')

    def test_bachelors_below_2_00_do_not_graduate(self):
        st, rec = status(_student('BS', 8, prior_cgpa='1.98', prior_credits=60), (3, 50))
        self.assertEqual(rec['cgpa'], '1.98')
        self.assertEqual(st, 'Failed')

    def test_graduation_cgpa_is_judged_on_the_printed_two_decimals(self):
        # (1.99*3 + 2.0*3) / 6 = 1.995 -> prints 2.00
        st, rec = status(_student('BS', 8, prior_cgpa='1.99', prior_credits=3), (3, 50))
        self.assertEqual(rec['cgpa'], '2.00')
        self.assertEqual(st, 'Passed')

    def test_cleared_backlog_gives_failed_passed(self):
        st, _ = status(_student('BS', 8, cleared_backlog=True), (3, 70))
        self.assertEqual(st, 'Failed-Passed')

    def test_failed_course_in_final_semester_is_failed(self):
        st, _ = status(_student('BS', 8, prior_cgpa='3.50', prior_credits=100), (3, 40), (3, 95))
        self.assertEqual(st, 'Failed')

    def test_masters_threshold_is_2_5(self):
        self.assertEqual(S.graduation_min_cgpa(_student('MPhil', 4)), D('2.50'))
        self.assertEqual(S.graduation_min_cgpa(_student('BS', 8)), D('2.00'))
        self.assertEqual(S.graduation_min_cgpa(_student('PHARMD', 10)), D('2.00'))


class RequiredCgpaTests(SimpleTestCase):
    def test_table_1_thresholds(self):
        expected = {1: '1.70', 2: '1.70', 3: '1.90', 4: '2.00', 5: '2.00', 6: '2.00', 7: '2.00', 8: '2.00'}
        for sem, req in expected.items():
            self.assertEqual(S.required_cgpa(_student('BS', sem)), D(req), f'semester {sem}')

    def test_relegated_student_must_reach_2_00(self):
        self.assertEqual(S.required_cgpa(_student('BS', 3), relegated=True), D('2.00'))

    def test_graduate_thresholds_are_not_invented(self):
        self.assertIsNone(S.required_cgpa(_student('MPhil', 1)))


class StandingLadderTests(SimpleTestCase):
    G, P1, LP, R, X = (S.STANDING_GOOD, S.STANDING_PROBATION_1, S.STANDING_LAST_PROBATION,
                       S.STANDING_RELEGATED, S.STANDING_DROPPED)

    def test_ladder_for_undergraduates(self):
        n = S.next_standing
        self.assertEqual(n(self.G, False, False), self.P1)       # falls below the threshold
        self.assertEqual(n(self.P1, False, False), self.LP)      # not achieved in the next semester
        self.assertEqual(n(self.LP, False, False), self.R)       # not out of Last Probation -> relegated
        self.assertEqual(n(self.R, True, False), self.X)         # still short after repeating -> dropped

    def test_reaching_the_threshold_clears_probation(self):
        for prior in (self.G, self.P1, self.LP, self.R):
            self.assertEqual(S.next_standing(prior, False, True), self.G)

    def test_relegation_only_once(self):
        self.assertEqual(S.next_standing(self.LP, True, False), self.X)

    def test_graduate_programs_have_no_relegation(self):
        self.assertEqual(S.next_standing(self.G, False, False, graduate=True), self.P1)
        self.assertEqual(S.next_standing(self.P1, False, False, graduate=True), self.LP)
        self.assertEqual(S.next_standing(self.LP, False, False, graduate=True), self.X)

    def test_semester_1_below_1_70_is_first_probation_and_1_70_is_fine(self):
        # a failed 3-credit course drags GPA down: 3cr@50 (2.0) + 3cr@0 (0.0) = 1.00
        rec = record(_student('BS', 1), (3, 50), (3, 10))
        self.assertEqual(rec['standing'], self.P1)
        self.assertEqual(rec['requiredCgpa'], '1.70')
        # just below 1.70 after combining with earlier credits
        rec = record(_student('BS', 1, prior_cgpa='1.70', prior_credits=10), (3, 50), (1, 10))
        # (17.0 + 6.0 + 0) / 14 = 1.642 -> below
        self.assertEqual(rec['standing'], self.P1)
        rec = record(_student('BS', 1, prior_cgpa='1.70', prior_credits=10), (3, 50), (1, 50))
        # (17.0 + 6.0 + 2.0)/14 = 1.7857 -> 1.79, at/above 1.70
        self.assertEqual(rec['standing'], self.G)

    def test_semester_3_threshold_is_1_90(self):
        rec = record(_student('BS', 3, prior_cgpa='1.85', prior_credits=40), (3, 50))   # (74+6)/43 = 1.86
        self.assertEqual(rec['cgpa'], '1.86')
        self.assertEqual(rec['standing'], self.P1)
        rec = record(_student('BS', 3, prior_cgpa='1.95', prior_credits=40), (3, 50))   # (78+6)/43 = 1.95
        self.assertEqual(rec['standing'], self.G)

    def test_semester_4_onwards_threshold_is_2_00(self):
        rec = record(_student('BS', 5, prior_cgpa='1.99', prior_credits=100), (3, 50))   # 1.99
        self.assertEqual(rec['standing'], self.P1)
        self.assertEqual(rec['requiredCgpa'], '2.00')

    def test_prior_probation_escalates_through_build_record(self):
        low = [(3, 50), (3, 10)]     # GPA 1.00
        self.assertEqual(record(_student('BS', 2, standing=self.P1), *low)['standing'], self.LP)
        self.assertEqual(record(_student('BS', 3, standing=self.LP), *low)['standing'], self.R)
        self.assertEqual(record(_student('BS', 3, standing=self.LP, relegation_used=True), *low)['standing'], self.X)
        self.assertEqual(record(_student('BS', 3, standing=self.R, relegation_used=True), *low)['standing'], self.X)

    def test_relegated_student_back_to_good_standing_at_2_00(self):
        rec = record(_student('BS', 3, standing=self.R, relegation_used=True), (3, 50), (3, 50))   # 2.00
        self.assertEqual(rec['standing'], self.G)
        rec = record(_student('BS', 3, standing=self.R, relegation_used=True), (3, 60), (3, 52))   # 2.6, 2.1 -> 2.35
        self.assertEqual(rec['standing'], self.G)

    def test_graduate_programs_do_not_evaluate_probation_without_table_2(self):
        rec = record(_student('MPhil', 1), (3, 50), (3, 10))
        self.assertIsNone(rec['standing'])


class PromotionStatusTests(SimpleTestCase):
    def test_probation_student_is_still_promoted(self):
        st, rec = status(_student('BS', 1, prior_cgpa='1.60', prior_credits=0), (3, 50), (3, 50))   # CGPA 2.00
        self.assertEqual(st, 'Promoted')
        st, rec = status(_student('BS', 2, prior_cgpa='1.40', prior_credits=15), (3, 50))           # (21+6)/18 = 1.50
        self.assertEqual(rec['standing'], S.STANDING_PROBATION_1)
        self.assertEqual(st, 'Promoted')

    def test_relegated_student_is_not_promoted(self):
        st, rec = status(_student('BS', 3, prior_cgpa='1.50', prior_credits=40, standing=S.STANDING_LAST_PROBATION),
                         (3, 50))                                                                  # (60+6)/43 = 1.53
        self.assertEqual(rec['standing'], S.STANDING_RELEGATED)
        self.assertEqual(st, 'Failed')

    def test_dropped_student_is_not_promoted(self):
        st, rec = status(_student('BS', 5, prior_cgpa='1.50', prior_credits=40, standing=S.STANDING_RELEGATED,
                                  relegation_used=True), (3, 50))
        self.assertEqual(rec['standing'], S.STANDING_DROPPED)
        self.assertEqual(st, 'Failed')

    def test_any_failed_course_is_failed(self):
        st, _ = status(_student('BS', 2, prior_cgpa='3.80', prior_credits=40), (3, 49.9), (3, 90))
        self.assertEqual(st, 'Failed')

    def test_pass_mark_decided_on_exact_percentage(self):
        offs, _ = _offs((3, 0))
        res = {'total': 1000, 'obt': 499.6, 'pct': 50.0, 'grade': 'F', 'points': 0.0, 'passed': False}
        with mock.patch.object(S, 'course_result', lambda *a, **k: res):
            st = S.compute_dmc_status(_student('BS', 2), S.build_record(_student('BS', 2), None, offs), None, offs)
        self.assertEqual(st, 'Failed')    # displays as 50.0 but is below 50%


# ---- database-backed -------------------------------------------------------------------------
from django.core.management import call_command                       # noqa: E402
from django.test import Client, TestCase, override_settings            # noqa: E402
from django.contrib.auth import get_user_model                          # noqa: E402

from apps.academics.models import StudentProfile                        # noqa: E402
from apps.exams.models import ResultRecord                              # noqa: E402


@override_settings(PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher'])
class DatabaseIntegrationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed_demo', verbosity=0)

    def test_bootstrap_exposes_standing_and_cgpa(self):
        c = Client()
        c.force_login(get_user_model().objects.get(username='controller.upr'))
        d = c.get('/api/bootstrap/').json()
        self.assertTrue(d['results'])
        for row in d['results']:
            self.assertIn('standing', row)
            self.assertIn('reqCgpa', row)
            self.assertIn('cgpa', row)
        for st in d['students']:
            self.assertIn('standing', st['rec'])

    def test_seeded_results_use_new_scale(self):
        for st in d_students(self):
            for c in st['rec']['courses']:
                self.assertIn(c['grade'], ('A', 'B', 'C', 'F', '\u2014', 'Satisfactory'))

    def test_carry_forward_stores_cgpa_credits_and_standing(self):
        stu = next(s for s in StudentProfile.objects.all()
                   if not S.is_thesis(s) and S.build_record(s)['complete']
                   and S.build_record(s)['standing'] != S.STANDING_DROPPED)
        rec = S.build_record(stu)
        credits = sum(c['cr'] for c in rec['courses'])
        before = ResultRecord.objects.get(student=stu).prior_credits
        rr = S.carry_forward(stu)
        self.assertEqual(rr.prior_cgpa, D(rec['cgpa']))
        self.assertEqual(rr.prior_credits, before + credits)
        self.assertEqual(rr.prior_standing, rec['standing'])

    def test_carry_forward_refuses_incomplete_semester(self):
        stu = next(s for s in StudentProfile.objects.all()
                   if not S.is_thesis(s) and not S.build_record(s)['complete'])
        with self.assertRaises(ValueError):
            S.carry_forward(stu)

    def test_carry_forward_records_relegation_once(self):
        stu = next(s for s in StudentProfile.objects.all()
                   if not S.is_thesis(s) and not S.is_graduate(s) and S.build_record(s)['complete'])
        rr = ResultRecord.objects.get(student=stu)
        rr.prior_standing, rr.prior_cgpa, rr.prior_credits = S.STANDING_LAST_PROBATION, D('0.50'), 500
        rr.save()
        stu = StudentProfile.objects.get(pk=stu.pk)
        rec = S.build_record(stu)
        if rec['standing'] == S.STANDING_RELEGATED:
            rr = S.carry_forward(stu)
            self.assertEqual(rr.prior_standing, S.STANDING_RELEGATED)
            self.assertTrue(rr.relegation_used)


def d_students(case):
    c = Client()
    c.force_login(get_user_model().objects.get(username='controller.upr'))
    return c.get('/api/bootstrap/').json()['students']
