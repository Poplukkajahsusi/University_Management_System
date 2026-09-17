"""
modules/timetable.py

Weekly class schedule management: add/update/delete slots, and
lookups by class (department+course+semester) or by teacher.

add_timetable_slot() and update_timetable_slot() both run conflict
checks first -- unlike attendance.py/marks.py's upsert pattern, a
new timetable slot isn't "correcting" an existing one, it's either
a genuine addition or a genuine scheduling clash. Three kinds of
clash are checked: the same teacher double-booked, the same class
double-booked, and the same room double-booked, all at the same
day + period.

Unlike student.py/teacher.py, delete_timetable_slot() is a real
hard delete, not a soft one. Nothing else in the file map
references timetable_id as a foreign key, so there's no orphaning
risk the way there would be for student_id or teacher_id.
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


TIMETABLE_FIELDNAMES = [
    "timetable_id", "department", "course", "semester", "day_of_week",
    "period", "time_slot", "subject", "teacher_id", "room",
]

DAY_ORDER = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

EDITABLE_FIELDS = {"time_slot", "subject", "teacher_id", "room", "period", "day_of_week"}


def _check_conflicts(day_of_week, period, department, course, semester, teacher_id, room, exclude_id=None):
    """
    Check whether a proposed slot clashes with an existing one at
    the same day and period: the same teacher, the same class
    (department+course+semester), or the same room.

    Parameters:
        exclude_id (str | None): A timetable_id to ignore -- used
            when updating a slot, so it doesn't conflict with itself.

    Returns:
        list[str]: Human-readable conflict descriptions. Empty if
                    there are no conflicts.
    """
    records = utilities.read_csv(config.TIMETABLE_CSV)
    conflicts = []

    for record in records:
        if record.get("timetable_id") == exclude_id:
            continue
        if record.get("day_of_week") != day_of_week or record.get("period") != str(period):
            continue

        if record.get("teacher_id") == teacher_id:
            conflicts.append(f"Teacher {teacher_id} is already scheduled for {record.get('subject')} "
                              f"({record.get('department')}/{record.get('course')}) at this time.")
        if (record.get("department") == department
                and record.get("course") == course
                and record.get("semester") == str(semester)):
            conflicts.append(f"This class already has {record.get('subject')} scheduled at this time.")
        if room and record.get("room") == room:
            conflicts.append(f"Room {room} is already booked for {record.get('subject')} at this time.")

    return conflicts


def add_timetable_slot(department, course, semester, day_of_week, period, time_slot, subject, teacher_id, room):
    """
    Add a new timetable slot, after checking it doesn't conflict
    with an existing one.

    Returns:
        str | None: The new timetable_id, or None if there was a
                     conflict or the save failed.
    """
    if day_of_week not in DAY_ORDER:
        print(config.COLOR_ERROR + f"day_of_week must be one of: {', '.join(DAY_ORDER)}" + config.COLOR_RESET)
        return None

    conflicts = _check_conflicts(day_of_week, period, department, course, semester, teacher_id, room)
    if conflicts:
        for conflict in conflicts:
            print(config.COLOR_ERROR + conflict + config.COLOR_RESET)
        return None

    new_id = utilities.generate_next_id(config.TIMETABLE_CSV, "timetable_id", "TIM", 4)
    new_row = {
        "timetable_id": new_id,
        "department": department,
        "course": course,
        "semester": semester,
        "day_of_week": day_of_week,
        "period": period,
        "time_slot": time_slot,
        "subject": subject,
        "teacher_id": teacher_id,
        "room": room,
    }

    if utilities.append_csv_row(config.TIMETABLE_CSV, TIMETABLE_FIELDNAMES, new_row):
        print(config.COLOR_SUCCESS + f"Slot added: {subject} on {day_of_week}, period {period} ({new_id})." + config.COLOR_RESET)
        return new_id

    print(config.COLOR_ERROR + "Could not save the new timetable slot." + config.COLOR_RESET)
    return None


def update_timetable_slot(timetable_id, updates):
    """
    Update an existing slot's editable fields, after checking the
    updated version doesn't create a new conflict.

    Parameters:
        timetable_id (str): e.g. "TIM0001".
        updates (dict): Field/value pairs to change. Only keys in
                         EDITABLE_FIELDS are applied.

    Returns:
        bool: True if updated successfully, False otherwise.
    """
    records = utilities.read_csv(config.TIMETABLE_CSV)
    target = None
    for record in records:
        if record.get("timetable_id") == timetable_id:
            target = record
            break

    if target is None:
        print(config.COLOR_ERROR + f"No timetable slot found with ID {timetable_id}." + config.COLOR_RESET)
        return False

    merged = dict(target)
    for field, value in updates.items():
        if field in EDITABLE_FIELDS:
            merged[field] = value

    conflicts = _check_conflicts(
        merged["day_of_week"], merged["period"], merged["department"],
        merged["course"], merged["semester"], merged["teacher_id"], merged["room"],
        exclude_id=timetable_id,
    )
    if conflicts:
        for conflict in conflicts:
            print(config.COLOR_ERROR + conflict + config.COLOR_RESET)
        return False

    target.update({field: value for field, value in updates.items() if field in EDITABLE_FIELDS})

    if utilities.write_csv(config.TIMETABLE_CSV, TIMETABLE_FIELDNAMES, records):
        print(config.COLOR_SUCCESS + f"Slot {timetable_id} updated." + config.COLOR_RESET)
        return True

    print(config.COLOR_ERROR + f"Could not save changes to {timetable_id}." + config.COLOR_RESET)
    return False


def delete_timetable_slot(timetable_id):
    """
    Permanently remove a timetable slot. A real hard delete --
    nothing else in the database references timetable_id, so unlike
    student.py/teacher.py's deactivate functions, there's no
    orphaning risk here.

    Parameters:
        timetable_id (str): e.g. "TIM0001".

    Returns:
        bool: True if deleted successfully, False otherwise.
    """
    records = utilities.read_csv(config.TIMETABLE_CSV)
    remaining = [record for record in records if record.get("timetable_id") != timetable_id]

    if len(remaining) == len(records):
        print(config.COLOR_ERROR + f"No timetable slot found with ID {timetable_id}." + config.COLOR_RESET)
        return False

    if utilities.write_csv(config.TIMETABLE_CSV, TIMETABLE_FIELDNAMES, remaining):
        print(config.COLOR_SUCCESS + f"Slot {timetable_id} deleted." + config.COLOR_RESET)
        return True

    print(config.COLOR_ERROR + f"Could not delete {timetable_id}." + config.COLOR_RESET)
    return False


def get_schedule_for_class(department, course, semester):
    """
    Return a class's full weekly schedule, ordered Monday through
    Sunday and by period within each day.

    Parameters:
        department (str), course (str), semester (str | int)

    Returns:
        list[dict]: Matching slots, in weekly order.
    """
    records = utilities.read_csv(config.TIMETABLE_CSV)
    matches = [
        record for record in records
        if record.get("department") == department
        and record.get("course") == course
        and record.get("semester") == str(semester)
    ]
    return _sort_by_day_and_period(matches)


def get_schedule_for_teacher(teacher_id):
    """
    Return a teacher's full weekly teaching schedule, ordered Monday
    through Sunday and by period within each day.

    Parameters:
        teacher_id (str): e.g. "TCH0001".

    Returns:
        list[dict]: Matching slots, in weekly order.
    """
    records = utilities.read_csv(config.TIMETABLE_CSV)
    matches = [record for record in records if record.get("teacher_id") == teacher_id]
    return _sort_by_day_and_period(matches)


def _sort_by_day_and_period(records):
    """Sort timetable rows into proper weekly order (not alphabetical)."""
    def sort_key(record):
        day_index = DAY_ORDER.index(record["day_of_week"]) if record.get("day_of_week") in DAY_ORDER else 99
        try:
            period_number = int(record.get("period", 0))
        except ValueError:
            period_number = 0
        return (day_index, period_number)

    return sorted(records, key=sort_key)


# =============================================================================
# SELF-TEST (runs only when this file is executed directly, not on import)
# =============================================================================
if __name__ == "__main__":
    import teacher

    teachers = teacher.get_all_teachers()
    test_teacher_id = teachers[0]["teacher_id"] if teachers else "TCH0001"

    print(config.COLOR_INFO + "Adding a sample timetable slot..." + config.COLOR_RESET)
    slot_id = add_timetable_slot(
        "Computer Science", "B.Tech Computer Science", 1,
        "Monday", 1, "09:00-09:45", "Data Structures", test_teacher_id, "Room 204",
    )

    if slot_id:
        print(config.COLOR_INFO + "\nTrying to double-book the same teacher at the same time..." + config.COLOR_RESET)
        add_timetable_slot(
            "Commerce", "B.Com", 1,
            "Monday", 1, "09:00-09:45", "Accounting", test_teacher_id, "Room 101",
        )

        print(config.COLOR_INFO + "\nSchedule for Computer Science / B.Tech Computer Science / Semester 1:" + config.COLOR_RESET)
        schedule = get_schedule_for_class("Computer Science", "B.Tech Computer Science", 1)
        headers = ["Day", "Period", "Time", "Subject", "Room"]
        rows = [[s["day_of_week"], s["period"], s["time_slot"], s["subject"], s["room"]] for s in schedule]
        utilities.print_table(headers, rows)
