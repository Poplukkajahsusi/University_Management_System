"""
modules/attendance.py

Attendance marking and reporting for students. A teacher marks one
status per student per day; querying and percentage calculations
read that history back out.

mark_attendance() is an upsert: marking the same student on the same
date twice updates that day's record instead of creating a
contradictory second row for the same day.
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


VALID_STATUSES = {"present", "absent", "leave"}

# Percentage below which a student is flagged as low-attendance.
# 75% mirrors the usual CBSE minimum attendance requirement.
LOW_ATTENDANCE_THRESHOLD = 75.0


def mark_attendance(student_id, date_str, status, marked_by, remarks=""):
    """
    Record a student's attendance for a given date. If a record for
    that student on that date already exists, it's updated in place
    rather than duplicated.

    Parameters:
        student_id (str): e.g. "STU0001".
        date_str (str): YYYY-MM-DD.
        status (str): "present", "absent", or "leave".
        marked_by (str): teacher_id of whoever is marking it.
        remarks (str): Optional note, e.g. "Medical leave".

    Returns:
        bool: True if saved successfully, False otherwise.
    """
    status = status.strip().lower()
    if status not in VALID_STATUSES:
        print(config.COLOR_ERROR + f"Status must be one of: {', '.join(VALID_STATUSES)}" + config.COLOR_RESET)
        return False

    records = utilities.read_csv(config.ATTENDANCE_CSV)
    fieldnames = ["attendance_id", "student_id", "date", "status", "marked_by", "remarks"]

    for record in records:
        if record.get("student_id") == student_id and record.get("date") == date_str:
            record["status"] = status
            record["marked_by"] = marked_by
            record["remarks"] = remarks
            if utilities.write_csv(config.ATTENDANCE_CSV, fieldnames, records):
                print(config.COLOR_SUCCESS + f"Attendance for {student_id} on {date_str} updated to '{status}'." + config.COLOR_RESET)
                return True
            return False

    new_id = utilities.generate_next_id(config.ATTENDANCE_CSV, "attendance_id", "ATT", 5)
    new_record = {
        "attendance_id": new_id,
        "student_id": student_id,
        "date": date_str,
        "status": status,
        "marked_by": marked_by,
        "remarks": remarks,
    }
    if utilities.append_csv_row(config.ATTENDANCE_CSV, fieldnames, new_record):
        print(config.COLOR_SUCCESS + f"Attendance marked: {student_id} - {status} on {date_str}." + config.COLOR_RESET)
        return True

    print(config.COLOR_ERROR + f"Could not save attendance for {student_id}." + config.COLOR_RESET)
    return False


def get_attendance_by_student(student_id):
    """
    Return a student's full attendance history, oldest first.

    Parameters:
        student_id (str): e.g. "STU0001".

    Returns:
        list[dict]: Matching attendance records, sorted by date.
    """
    records = utilities.read_csv(config.ATTENDANCE_CSV)
    matches = [record for record in records if record.get("student_id") == student_id]
    return sorted(matches, key=lambda record: record.get("date", ""))


def get_attendance_by_date(date_str):
    """
    Return every student's attendance record for one specific day.

    Parameters:
        date_str (str): YYYY-MM-DD.

    Returns:
        list[dict]: Matching attendance records.
    """
    records = utilities.read_csv(config.ATTENDANCE_CSV)
    return [record for record in records if record.get("date") == date_str]


def calculate_attendance_percentage(student_id):
    """
    Calculate a student's attendance percentage.

    Convention: percentage = present days / total marked days, where
    total marked days includes present + absent + leave. Leave days
    count against the percentage the same way absences do -- this
    matches how most institutions apply a flat minimum-attendance
    rule regardless of reason.

    Parameters:
        student_id (str): e.g. "STU0001".

    Returns:
        float: Percentage from 0.0 to 100.0. Returns 0.0 if the
               student has no attendance records at all.
    """
    records = get_attendance_by_student(student_id)
    if not records:
        return 0.0

    present_count = sum(1 for record in records if record.get("status") == "present")
    return round((present_count / len(records)) * 100, 2)


def get_low_attendance_students(threshold=LOW_ATTENDANCE_THRESHOLD):
    """
    Find every student whose attendance percentage is below a
    threshold.

    Parameters:
        threshold (float): Cutoff percentage (default 75.0).

    Returns:
        list[dict]: [{"student_id": ..., "percentage": ...}, ...]
                     for every student below the threshold who has
                     at least one attendance record.
    """
    records = utilities.read_csv(config.ATTENDANCE_CSV)
    student_ids = {record.get("student_id") for record in records}

    flagged = []
    for student_id in student_ids:
        percentage = calculate_attendance_percentage(student_id)
        if percentage < threshold:
            flagged.append({"student_id": student_id, "percentage": percentage})

    return sorted(flagged, key=lambda entry: entry["percentage"])


# =============================================================================
# SELF-TEST (runs only when this file is executed directly, not on import)
# =============================================================================
if __name__ == "__main__":
    import student
    import teacher

    students = student.get_all_students()
    teachers = teacher.get_all_teachers()

    if not students:
        print(config.COLOR_WARNING + "No students found. Run signup.py first." + config.COLOR_RESET)
    else:
        test_student = students[0]
        test_teacher_id = teachers[0]["teacher_id"] if teachers else "TCH0001"

        print(config.COLOR_INFO + f"Marking test attendance for {test_student['full_name']}..." + config.COLOR_RESET)
        mark_attendance(test_student["student_id"], "2026-08-11", "present", test_teacher_id, "Self-test entry")

        print(config.COLOR_INFO + f"\nAttendance history for {test_student['full_name']}:" + config.COLOR_RESET)
        headers = ["Date", "Status", "Marked By", "Remarks"]
        history = get_attendance_by_student(test_student["student_id"])
        rows = [[r["date"], r["status"], r["marked_by"], r["remarks"]] for r in history]
        utilities.print_table(headers, rows)

        percentage = calculate_attendance_percentage(test_student["student_id"])
        print(config.COLOR_INFO + f"\nAttendance percentage: {percentage}%" + config.COLOR_RESET)
