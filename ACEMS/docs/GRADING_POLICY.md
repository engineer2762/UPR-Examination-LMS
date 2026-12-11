# UPR Grading System & Promotion Criteria - how ACEMS implements it

Source: UPR policy section 12 (Grading System) and 12.1 (Promotion Criteria). Code: `apps/exams/services.py`.

## Grade points (12)
| Marks % | Grade point | Letter |
|---|---|---|
| below 50 | 0.0 | F |
| 50.0 - 64.9 | 2.0, +0.1 for every further 1.5% | C |
| 65.0 - 79.9 | continues the same rule (3.0 ... 3.9) | B |
| 80.0 and above | 4.0 | A |

`grade_for()` uses exact fractions, so 51.5, 65.0 and 80.0 never land on the wrong side because of float error.
A course fails only when its exact percentage is below 50 (49.996% fails even though it rounds to 50.0).

## GPA / CGPA
* GPA  = sum(credit hours x grade point) / total semester credit hours
* CGPA = same over every course taken in all semesters. Earlier semesters come from `ResultRecord.prior_cgpa` / `prior_credits`.
* Both are rounded half-up to 2 decimals. Failed courses count with 0.0 points.

## Graduation (12.1 i)
Final-semester students need CGPA >= 2.00 (Bachelors) or 2.50 (Masters: MPhil, PhD), compared on the printed 2-decimal value. Otherwise the result is `Failed`.

## Probation ladder (12.1 ii, Table 1)
Required CGPA: semester 1 and 2 -> 1.70, semester 3 -> 1.90, semester 4 onwards -> 2.00.

Below the required CGPA: Good Standing -> **1st Probation** -> **Last Probation** -> **Relegated** (repeat the semester with the junior session, once only) -> **Dropped**.
Reaching the required CGPA at any step returns the student to Good Standing.
Graduate programs: 1st Probation -> Last Probation -> Dropped (no relegation).

* Probation students are promoted. Relegated and Dropped students get result status `Failed` (not promoted).
* The standing carried into a semester is stored on `ResultRecord.prior_standing` / `relegation_used`.
  Call `services.carry_forward(student)` once when a semester is closed out (it stores CGPA, credits and standing for the next semester; call it once per semester).

## Open points
* Table 2 (graduate required CGPA per semester) was not in the supplied pages: `GRADUATE_REQUIRED_CGPA` in `services.py` is empty, so graduate probation is not evaluated yet; only the 2.5 graduation CGPA applies.
* A relegated student must reach CGPA 2.00 to come out of relegation (Table 1, semester-4 remark): `RELEGATION_EXIT_CGPA`.
* The policy's 12.1 text says "Last Probation" where Table 1 says "2nd Probation"; they are treated as the same step.
