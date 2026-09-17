"""
modules/reports.py

Formatted, printable reports pulling together data from every other
module. Unlike student.py/teacher.py/attendance.py and the rest,
which deliberately return raw data and leave formatting to the
caller, this module's whole job IS the formatting -- a "report" is
inherently presentation, not just data access. Each function builds
and returns a formatted string; printing it (or saving it, or
showing it in a menu) is left to whoever calls it.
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
import student
import teacher
import attendance
import marks
import fee
import library
import timetable


def _rule(character="-"):
    """A separator line matching config.SCREEN_WIDTH, for visual consistency."""
    return character * config.SCREEN_WIDTH


def generate_student_report_card(student_id):
    """
    Build a full report card for one student: profile, attendance,
    marks/SGPA, and fee status, all in one formatted block.

    Parameters:
        student_id (str): e.g. "STU0001".

    Returns:
        str | None: The formatted report, or None if no such student exists.
    """
    profile = student.get_student_by_id(student_id)
    if profile is None:
        print(config.COLOR_ERROR + f"No student found with ID {student_id}." + config.COLOR_RESET)
        return None

    lines = [_rule("="), "STUDENT REPORT CARD".center(config.SCREEN_WIDTH), _rule("=")]
    lines.append(f"Name       : {profile.get('full_name')}")
    lines.append(f"Student ID : {profile.get('student_id')}")
    lines.append(f"Department : {profile.get('department')}")
    lines.append(f"Course     : {profile.get('course')}")
    lines.append(f"Semester   : {profile.get('semester')}")
    lines.append(f"Status     : {profile.get('status', 'unknown')}")
    lines.append(_rule())

    attendance_percentage = attendance.calculate_attendance_percentage(student_id)
    lines.append(f"Attendance : {attendance_percentage}%")
    lines.append(_rule())

    lines.append("Marks:")
    marks_records = marks.get_marks_by_student(student_id)
    if marks_records:
        for record in marks_records:
            obtained = float(record.get("marks_obtained", 0))
            maximum = float(record.get("max_marks", 0))
            percentage = (obtained / maximum * 100) if maximum else 0
            grade, _ = marks.get_grade(percentage)
            lines.append(f"  {record['subject']:<25} {record['marks_obtained']}/{record['max_marks']}  ({grade})")
        sgpa = marks.calculate_sgpa(student_id)
        lines.append(f"\nSGPA: {sgpa}")
    else:
        lines.append("  No marks recorded yet.")
    lines.append(_rule())

    total_due = fee.get_total_due(student_id)
    lines.append(f"Outstanding fees: {total_due}")
    lines.append(_rule("="))

    return "\n".join(lines)


def generate_class_attendance_report(department, course, semester):
    """
    Build an attendance summary for every student in a class,
    sorted lowest attendance first, flagging anyone below
    attendance.LOW_ATTENDANCE_THRESHOLD. (Case-Insensitive)
    """
    # Convert inputs to lowercase for safe matching
    dept_search = str(department).strip().lower()
    course_search = str(course).strip().lower()
    sem_search = str(semester).strip()

    class_students = [
        s for s in student.get_all_students()
        if str(s.get("department", "")).strip().lower() == dept_search
        and str(s.get("course", "")).strip().lower() == course_search
        and str(s.get("semester", "")).strip() == sem_search
    ]

    lines = [_rule("="), "CLASS ATTENDANCE REPORT".center(config.SCREEN_WIDTH), _rule("=")]
    # Use the user's original input for the title, but make it look nice
    lines.append(f"{str(department).title()} / {str(course).upper()} / Semester {semester}")
    lines.append(_rule())

    if not class_students:
        lines.append("No students found for this class.")
        lines.append(_rule("="))
        return "\n".join(lines)

    summary = []
    for entry in class_students:
        percentage = attendance.calculate_attendance_percentage(entry["student_id"])
        summary.append((entry["full_name"], entry["student_id"], percentage))
    summary.sort(key=lambda row: row[2])

    for name, student_id, percentage in summary:
        flag = " (LOW)" if percentage < attendance.LOW_ATTENDANCE_THRESHOLD else ""
        lines.append(f"  {name:<25} {student_id:<10} {percentage}%{flag}")

    lines.append(_rule("="))
    return "\n".join(lines)


def generate_fee_collection_report():
    """
    Build an institution-wide fee summary: total due, total
    collected, total outstanding, and every currently overdue record.

    Returns:
        str: The formatted report.
    """
    all_fees = utilities.read_csv(config.FEES_CSV)

    total_due = sum(float(f.get("amount_due", 0) or 0) for f in all_fees)
    total_paid = sum(float(f.get("amount_paid", 0) or 0) for f in all_fees)
    overdue_records = fee.get_overdue_fees()

    lines = [_rule("="), "FEE COLLECTION REPORT".center(config.SCREEN_WIDTH), _rule("=")]
    lines.append(f"Total billed     : {total_due}")
    lines.append(f"Total collected  : {total_paid}")
    lines.append(f"Total outstanding: {round(total_due - total_paid, 2)}")
    lines.append(_rule())
    lines.append(f"Overdue accounts: {len(overdue_records)}")
    for record in overdue_records:
        balance = float(record.get("amount_due", 0)) - float(record.get("amount_paid", 0) or 0)
        lines.append(f"  {record['student_id']:<10} {record['fee_type']:<20} balance: {balance}, due {record['due_date']}")
    lines.append(_rule("="))
    return "\n".join(lines)


def generate_library_report():
    """
    Build a snapshot of library activity: total copies, how many are
    currently issued, and every overdue copy.

    Returns:
        str: The formatted report.
    """
    all_copies = utilities.read_csv(config.LIBRARY_CSV)
    issued = [c for c in all_copies if c.get("status") == "issued"]
    overdue = library.get_overdue_books()

    lines = [_rule("="), "LIBRARY REPORT".center(config.SCREEN_WIDTH), _rule("=")]
    lines.append(f"Total copies in catalog: {len(all_copies)}")
    lines.append(f"Currently issued       : {len(issued)}")
    lines.append(f"Currently overdue      : {len(overdue)}")
    lines.append(_rule())
    for record in overdue:
        lines.append(f"  {record['title']:<30} -> {record['issued_to']}, due {record['due_date']}")
    lines.append(_rule("="))
    return "\n".join(lines)


def generate_teacher_schedule_report(teacher_id):
    """
    Build a teacher's profile summary plus their full weekly
    teaching schedule.

    Parameters:
        teacher_id (str): e.g. "TCH0001".

    Returns:
        str | None: The formatted report, or None if no such teacher exists.
    """
    profile = teacher.get_teacher_by_id(teacher_id)
    if profile is None:
        print(config.COLOR_ERROR + f"No teacher found with ID {teacher_id}." + config.COLOR_RESET)
        return None

    lines = [_rule("="), "TEACHER SCHEDULE REPORT".center(config.SCREEN_WIDTH), _rule("=")]
    lines.append(f"Name        : {profile.get('full_name')}")
    lines.append(f"Teacher ID  : {profile.get('teacher_id')}")
    lines.append(f"Department  : {profile.get('department')}")
    lines.append(f"Designation : {profile.get('designation')}")
    lines.append(_rule())

    schedule = timetable.get_schedule_for_teacher(teacher_id)
    if schedule:
        for slot in schedule:
            lines.append(f"  {slot['day_of_week']:<10} P{slot['period']} {slot['time_slot']:<15} "
                          f"{slot['subject']:<20} ({slot['department']}/{slot['course']}) Room {slot['room']}")
    else:
        lines.append("  No classes scheduled yet.")
    lines.append(_rule("="))
    return "\n".join(lines)


# =============================================================================
# SELF-TEST (runs only when this file is executed directly, not on import)
# =============================================================================
if __name__ == "__main__":
    students = student.get_all_students()
    if not students:
        print(config.COLOR_WARNING + "No students found. Run signup.py first." + config.COLOR_RESET)
    else:
        test_student = students[0]
        report = generate_student_report_card(test_student["student_id"])
        if report:
            print(config.COLOR_INFO + report + config.COLOR_RESET)

        print()
        print(config.COLOR_INFO + generate_fee_collection_report() + config.COLOR_RESET)

        print()
        print(config.COLOR_INFO + generate_library_report() + config.COLOR_RESET)
