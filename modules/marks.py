"""
modules/marks.py

Recording and querying individual student marks under a
UGC/CBCS-style credit system.

This module handles:
    1. Recording/updating individual student marks
    2. Grade and grade-point calculation
    3. Percentage calculation
    4. Credit-weighted SGPA calculation
    5. Detailed student result views
    6. Result summaries

Important:
    - SGPA = sum(credits × grade point) / sum(credits)
    - The grading scale below is a configurable CBCS-style default.
      Individual universities may use different grade boundaries.
    - Existing marks.csv rows without a "credits" value automatically
      use DEFAULT_CREDITS so older data continues to work.

Expected marks.csv columns:

    marks_id, student_id, subject, exam_type, marks_obtained,
    max_marks, exam_date, recorded_by, credits
"""

import os
import sys

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_ROOT_DIR = os.path.dirname(_THIS_DIR)

for _path in (_ROOT_DIR, _THIS_DIR):
    if _path not in sys.path:
        sys.path.append(_path)

import config
import utilities


# =============================================================================
# CSV STRUCTURE
# =============================================================================

MARKS_FIELDNAMES = [
    "marks_id",
    "student_id",
    "subject",
    "exam_type",
    "marks_obtained",
    "max_marks",
    "exam_date",
    "recorded_by",
    "credits",
]


# =============================================================================
# GRADING CONFIGURATION
# =============================================================================

# Common CBCS-style 10-point grading scale.
#
# These are project defaults, not a universal mandatory UGC scale.
# Individual universities may define different grade boundaries.

GRADE_SCALE = [
    (90, "O", 10),
    (80, "A+", 9),
    (70, "A", 8),
    (60, "B+", 7),
    (50, "B", 6),
    (40, "C", 5),
    (0, "F", 0),
]

# Default credit value for existing records where credits are blank.
DEFAULT_CREDITS = 4

# Common project-level passing percentage.
PASS_PERCENTAGE = 40.0


# =============================================================================
# VALIDATION HELPERS
# =============================================================================

def _student_exists(student_id):
    """
    Check whether a student exists in students.csv.

    Returns:
        bool: True if the student exists, otherwise False.
    """
    return utilities.find_row(
        config.STUDENTS_CSV,
        "student_id",
        student_id
    ) is not None


def _teacher_exists(teacher_id):
    """
    Check whether a teacher exists in teachers.csv.

    Returns:
        bool: True if the teacher exists, otherwise False.
    """
    return utilities.find_row(
        config.TEACHERS_CSV,
        "teacher_id",
        teacher_id
    ) is not None


def _validate_exam_date(exam_date):
    """
    Validate an exam date using YYYY-MM-DD format.

    Returns:
        bool: True if valid, otherwise False.
    """
    try:
        from datetime import datetime
        datetime.strptime(exam_date, "%Y-%m-%d")
        return True
    except (ValueError, TypeError):
        return False


# =============================================================================
# GRADING
# =============================================================================

def get_grade(percentage):
    """
    Map a percentage to the project's CBCS-style grade and grade point.

    Parameters:
        percentage (float): Percentage from 0 to 100.

    Returns:
        tuple[str, int]:
            Example: ("A+", 9)
    """
    try:
        percentage = float(percentage)
    except (ValueError, TypeError):
        return "F", 0

    for minimum, grade, points in GRADE_SCALE:
        if percentage >= minimum:
            return grade, points

    return "F", 0


# =============================================================================
# RECORD MARKS
# =============================================================================

def record_marks(
    student_id,
    subject,
    exam_type,
    marks_obtained,
    max_marks,
    recorded_by,
    exam_date,
    credits=DEFAULT_CREDITS
):
    """
    Record or update a student's marks.

    The combination of:
        student_id + subject + exam_type

    acts as the upsert key.

    Parameters:
        student_id (str): Student ID, e.g. STU0001.
        subject (str): Subject name.
        exam_type (str): e.g. Mid Semester, Final.
        marks_obtained (float): Marks achieved.
        max_marks (float): Maximum marks.
        recorded_by (str): Teacher ID.
        exam_date (str): YYYY-MM-DD.
        credits (int/float): Credit value for the subject.

    Returns:
        bool: True if saved successfully, otherwise False.
    """

    # -------------------------------------------------------------------------
    # Basic text validation
    # -------------------------------------------------------------------------

    if not str(student_id).strip():
        print(
            config.COLOR_ERROR +
            "Student ID cannot be empty." +
            config.COLOR_RESET
        )
        return False

    if not str(subject).strip():
        print(
            config.COLOR_ERROR +
            "Subject cannot be empty." +
            config.COLOR_RESET
        )
        return False

    if not str(exam_type).strip():
        print(
            config.COLOR_ERROR +
            "Exam type cannot be empty." +
            config.COLOR_RESET
        )
        return False

    # -------------------------------------------------------------------------
    # Student validation
    # -------------------------------------------------------------------------

    if not _student_exists(student_id):
        print(
            config.COLOR_ERROR +
            f"No student found with ID {student_id}." +
            config.COLOR_RESET
        )
        return False

    # -------------------------------------------------------------------------
    # Teacher validation
    # -------------------------------------------------------------------------

    if not _teacher_exists(recorded_by):
        print(
            config.COLOR_ERROR +
            f"No teacher found with ID {recorded_by}." +
            config.COLOR_RESET
        )
        return False

    # -------------------------------------------------------------------------
    # Date validation
    # -------------------------------------------------------------------------

    if not _validate_exam_date(exam_date):
        print(
            config.COLOR_ERROR +
            "Exam date must be a valid date in YYYY-MM-DD format." +
            config.COLOR_RESET
        )
        return False

    # -------------------------------------------------------------------------
    # Numeric validation
    # -------------------------------------------------------------------------

    try:
        marks_obtained = float(marks_obtained)
        max_marks = float(max_marks)
        credits = float(credits)
    except (ValueError, TypeError):
        print(
            config.COLOR_ERROR +
            "Marks, maximum marks, and credits must be numeric." +
            config.COLOR_RESET
        )
        return False

    if max_marks <= 0:
        print(
            config.COLOR_ERROR +
            "Maximum marks must be greater than zero." +
            config.COLOR_RESET
        )
        return False

    if marks_obtained < 0 or marks_obtained > max_marks:
        print(
            config.COLOR_ERROR +
            f"Marks obtained must be between 0 and {max_marks}." +
            config.COLOR_RESET
        )
        return False

    if credits <= 0:
        print(
            config.COLOR_ERROR +
            "Credits must be greater than zero." +
            config.COLOR_RESET
        )
        return False

    # -------------------------------------------------------------------------
    # Read existing records
    # -------------------------------------------------------------------------

    records = utilities.read_csv(config.MARKS_CSV)

    # -------------------------------------------------------------------------
    # Update existing record
    # -------------------------------------------------------------------------

    for record in records:
        if (
            record.get("student_id") == student_id
            and record.get("subject", "").strip().lower()
                == str(subject).strip().lower()
            and record.get("exam_type", "").strip().lower()
                == str(exam_type).strip().lower()
        ):
            record["marks_obtained"] = marks_obtained
            record["max_marks"] = max_marks
            record["exam_date"] = exam_date
            record["recorded_by"] = recorded_by
            record["credits"] = credits

            if utilities.write_csv(
                config.MARKS_CSV,
                MARKS_FIELDNAMES,
                records
            ):
                print(
                    config.COLOR_SUCCESS +
                    f"Marks updated: {student_id} - "
                    f"{subject} ({exam_type})." +
                    config.COLOR_RESET
                )
                return True

            return False

    # -------------------------------------------------------------------------
    # Create new record
    # -------------------------------------------------------------------------

    new_id = utilities.generate_next_id(
        config.MARKS_CSV,
        "marks_id",
        "MRK",
        5
    )

    new_record = {
        "marks_id": new_id,
        "student_id": student_id,
        "subject": subject,
        "exam_type": exam_type,
        "marks_obtained": marks_obtained,
        "max_marks": max_marks,
        "exam_date": exam_date,
        "recorded_by": recorded_by,
        "credits": credits,
    }

    if utilities.append_csv_row(
        config.MARKS_CSV,
        MARKS_FIELDNAMES,
        new_record
    ):
        print(
            config.COLOR_SUCCESS +
            f"Marks recorded: {student_id} - "
            f"{subject} ({exam_type})." +
            config.COLOR_RESET
        )
        return True

    print(
        config.COLOR_ERROR +
        f"Could not save marks for {student_id}." +
        config.COLOR_RESET
    )
    return False


# =============================================================================
# RETRIEVAL
# =============================================================================

def get_marks_by_student(student_id, exam_type=None):
    """
    Return a student's marks records.

    Parameters:
        student_id (str): Student ID.
        exam_type (str | None): Optional exam filter.

    Returns:
        list[dict]: Matching records.
    """

    records = utilities.read_csv(config.MARKS_CSV)

    matches = [
        record
        for record in records
        if record.get("student_id") == student_id
    ]

    if exam_type:
        matches = [
            record
            for record in matches
            if record.get("exam_type", "").strip().lower()
            == exam_type.strip().lower()
        ]

    return matches


# =============================================================================
# DETAILED RESULT
# =============================================================================

def get_detailed_results(student_id, exam_type="Final"):
    """
    Return a student's marks with calculated percentage, grade,
    grade point, and credits.

    Returns:
        list[dict]: Detailed result records.
    """

    records = get_marks_by_student(student_id, exam_type)

    detailed = []

    for record in records:
        try:
            obtained = float(record.get("marks_obtained", 0))
            maximum = float(record.get("max_marks", 0))

            if maximum <= 0:
                continue

            percentage = round(
                (obtained / maximum) * 100,
                2
            )

            grade, grade_point = get_grade(percentage)

            try:
                credits = float(
                    record.get("credits") or DEFAULT_CREDITS
                )
            except (ValueError, TypeError):
                credits = DEFAULT_CREDITS

            result = dict(record)

            result["percentage"] = percentage
            result["grade"] = grade
            result["grade_point"] = grade_point
            result["credits"] = credits

            detailed.append(result)

        except (ValueError, TypeError):
            continue

    return detailed


# =============================================================================
# PERCENTAGE
# =============================================================================

def calculate_percentage(student_id, exam_type="Final"):
    """
    Calculate the student's overall percentage for an exam.

    This is a simple average of subject percentages.

    Returns:
        float | None: Percentage from 0 to 100.
    """

    records = get_marks_by_student(student_id, exam_type)

    percentages = []

    for record in records:
        try:
            obtained = float(record.get("marks_obtained", 0))
            maximum = float(record.get("max_marks", 0))

            if maximum > 0:
                percentages.append(
                    (obtained / maximum) * 100
                )

        except (ValueError, TypeError):
            continue

    if not percentages:
        return None

    return round(
        sum(percentages) / len(percentages),
        2
    )


# =============================================================================
# SGPA
# =============================================================================

def calculate_sgpa(student_id, exam_type="Final"):
    """
    Calculate SGPA using:

        SGPA =
        sum(credits × grade point) / sum(credits)

    Missing/blank credits use DEFAULT_CREDITS.

    Returns:
        float | None: SGPA out of 10.
    """

    records = get_marks_by_student(
        student_id,
        exam_type
    )

    total_credit_points = 0.0
    total_credits = 0.0

    for record in records:

        try:
            obtained = float(
                record.get("marks_obtained", 0)
            )

            maximum = float(
                record.get("max_marks", 0)
            )

            credits_text = record.get("credits")

            if credits_text is None or str(
                credits_text
            ).strip() == "":
                credits = DEFAULT_CREDITS
            else:
                credits = float(credits_text)

            if maximum <= 0 or credits <= 0:
                continue

            percentage = (
                obtained / maximum
            ) * 100

            _, grade_point = get_grade(
                percentage
            )

            total_credit_points += (
                credits * grade_point
            )

            total_credits += credits

        except (ValueError, TypeError):
            continue

    if total_credits == 0:
        return None

    return round(
        total_credit_points / total_credits,
        2
    )


# =============================================================================
# RESULT SUMMARY
# =============================================================================

def get_result_summary(student_id, exam_type="Final"):
    """
    Return a complete summary of a student's result.

    Returns:
        dict | None:

        {
            student_id,
            exam_type,
            subjects,
            total_marks,
            maximum_marks,
            percentage,
            sgpa,
            passed,
            failed
        }
    """

    records = get_detailed_results(
        student_id,
        exam_type
    )

    if not records:
        return None

    total_marks = 0.0
    maximum_marks = 0.0
    passed = 0
    failed = 0

    for record in records:

        try:
            obtained = float(
                record.get("marks_obtained", 0)
            )

            maximum = float(
                record.get("max_marks", 0)
            )

            total_marks += obtained
            maximum_marks += maximum

            if record["percentage"] >= PASS_PERCENTAGE:
                passed += 1
            else:
                failed += 1

        except (ValueError, TypeError):
            continue

    if maximum_marks <= 0:
        percentage = None
    else:
        percentage = round(
            (total_marks / maximum_marks) * 100,
            2
        )

    return {
        "student_id": student_id,
        "exam_type": exam_type,
        "subjects": len(records),
        "total_marks": round(total_marks, 2),
        "maximum_marks": round(maximum_marks, 2),
        "percentage": percentage,
        "sgpa": calculate_sgpa(
            student_id,
            exam_type
        ),
        "passed": passed,
        "failed": failed,
    }


# =============================================================================
# SELF-TEST
# =============================================================================

if __name__ == "__main__":

    import student
    import teacher

    students = student.get_all_students()
    teachers = teacher.get_all_teachers()

    if not students:

        print(
            config.COLOR_WARNING +
            "No students found. Run signup.py first." +
            config.COLOR_RESET
        )

    elif not teachers:

        print(
            config.COLOR_WARNING +
            "No teachers found. Create a teacher account first." +
            config.COLOR_RESET
        )

    else:

        test_student = students[0]
        test_teacher = teachers[0]

        test_student_id = test_student["student_id"]
        test_teacher_id = test_teacher["teacher_id"]

        sample_subjects = [
            ("Data Structures", 88, 100, 4),
            ("Mathematics", 76, 100, 4),
            ("Communication Skills", 65, 100, 2),
        ]

        print(
            config.COLOR_INFO +
            f"Testing marks for {test_student['full_name']}..." +
            config.COLOR_RESET
        )

        for subject, obtained, maximum, credits in sample_subjects:

            record_marks(
                test_student_id,
                subject,
                "Final",
                obtained,
                maximum,
                test_teacher_id,
                "2026-08-11",
                credits
            )

        print(
            config.COLOR_INFO +
            f"\nDetailed result for "
            f"{test_student['full_name']}:" +
            config.COLOR_RESET
        )

        detailed = get_detailed_results(
            test_student_id,
            "Final"
        )

        headers = [
            "Subject",
            "Marks",
            "Max",
            "%",
            "Grade",
            "Points",
            "Credits",
        ]

        rows = [
            [
                r["subject"],
                r["marks_obtained"],
                r["max_marks"],
                r["percentage"],
                r["grade"],
                r["grade_point"],
                r["credits"],
            ]
            for r in detailed
        ]

        utilities.print_table(
            headers,
            rows
        )

        percentage = calculate_percentage(
            test_student_id,
            "Final"
        )

        sgpa = calculate_sgpa(
            test_student_id,
            "Final"
        )

        summary = get_result_summary(
            test_student_id,
            "Final"
        )

        print(
            config.COLOR_INFO +
            f"\nOverall percentage: {percentage}%" +
            config.COLOR_RESET
        )

        print(
            config.COLOR_INFO +
            f"SGPA (credit-weighted): {sgpa}" +
            config.COLOR_RESET
        )

        print(
            config.COLOR_INFO +
            f"Result summary: {summary}" +
            config.COLOR_RESET
        )
