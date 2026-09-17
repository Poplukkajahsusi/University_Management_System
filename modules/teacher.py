"""
modules/teacher.py

Core teacher data operations: look up, list, search, and update
teacher records. signup.py already handles *creating* a teacher
profile, this module covers everything that happens afterward.

Mirrors student.py's design: returns data rather than printing it,
so display and menu interaction stay in teacher_menu.py / admin_menu.py.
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


# Same reasoning as student.py's EDITABLE_FIELDS: full_name stays out
# because it's duplicated in users.csv, and date_of_birth/joining_date
# are historical facts, not editable settings.
EDITABLE_FIELDS = {"department", "subject", "designation", "qualification", "contact_number"}


def get_teacher_by_id(teacher_id):
    """
    Look up one teacher's full profile: their teachers.csv row,
    merged with account fields (username, email, status) from
    users.csv.

    Parameters:
        teacher_id (str): e.g. "TCH0001".

    Returns:
        dict | None: The merged profile, or None if no such teacher exists.
    """
    teacher_row = utilities.find_row(config.TEACHERS_CSV, "teacher_id", teacher_id)
    if teacher_row is None:
        return None

    account_row = utilities.find_row(config.USERS_CSV, "user_id", teacher_row.get("user_id", ""))

    profile = dict(teacher_row)
    if account_row:
        profile["username"] = account_row.get("username")
        profile["email"] = account_row.get("email")
        profile["status"] = account_row.get("status")
    return profile


def get_all_teachers():
    """
    Return every teacher's profile, merged with their account status.

    Returns:
        list[dict]: One merged profile dict per teacher.
    """
    teacher_rows = utilities.read_csv(config.TEACHERS_CSV)
    users = utilities.read_csv(config.USERS_CSV)
    users_by_id = {user["user_id"]: user for user in users}

    profiles = []
    for teacher_row in teacher_rows:
        profile = dict(teacher_row)
        account_row = users_by_id.get(teacher_row.get("user_id"))
        if account_row:
            profile["username"] = account_row.get("username")
            profile["email"] = account_row.get("email")
            profile["status"] = account_row.get("status")
        profiles.append(profile)
    return profiles


def search_teachers(query):
    """
    Search teachers by ID, name, department, or subject
    (case-insensitive, partial match).

    Parameters:
        query (str): Text to search for.

    Returns:
        list[dict]: Matching teacher profiles.
    """
    query = query.strip().lower()
    if not query:
        return []

    searchable_fields = ("teacher_id", "full_name", "department", "subject")
    matches = []
    for profile in get_all_teachers():
        for field in searchable_fields:
            if query in str(profile.get(field, "")).lower():
                matches.append(profile)
                break
    return matches


def update_teacher_profile(teacher_id, updates):
    """
    Update one or more editable fields on a teacher's record.

    Parameters:
        teacher_id (str): e.g. "TCH0001".
        updates (dict): Field/value pairs to change. Only keys in
                         EDITABLE_FIELDS are applied; anything else
                         is silently ignored.

    Returns:
        bool: True if the teacher was found and the update was
              saved, False otherwise.
    """
    teachers = utilities.read_csv(config.TEACHERS_CSV)
    found = False

    for row in teachers:
        if row.get("teacher_id") == teacher_id:
            for field, value in updates.items():
                if field in EDITABLE_FIELDS:
                    row[field] = value
            found = True
            break

    if not found:
        print(config.COLOR_ERROR + f"No teacher found with ID {teacher_id}." + config.COLOR_RESET)
        return False

    fieldnames = [
        "teacher_id", "user_id", "full_name", "date_of_birth", "department",
        "subject", "designation", "qualification", "contact_number", "joining_date",
    ]
    if utilities.write_csv(config.TEACHERS_CSV, fieldnames, teachers):
        print(config.COLOR_SUCCESS + f"Teacher {teacher_id} updated successfully." + config.COLOR_RESET)
        return True

    print(config.COLOR_ERROR + f"Could not save changes for {teacher_id}." + config.COLOR_RESET)
    return False


def deactivate_teacher(teacher_id):
    """
    Soft-delete a teacher: mark their account inactive in users.csv
    rather than removing rows from teachers.csv.

    Same reasoning as student.py's deactivate_student() -- and even
    more references to protect here, since teacher_id shows up in
    attendance.csv (marked_by), marks.csv (recorded_by), and
    timetable.csv.

    Note: does NOT check departments.csv's hod column. If this
    teacher is currently listed as a department's HOD, that field
    keeps pointing at a now-inactive teacher_id until an admin
    updates it manually -- a deliberate scope cut, since resolving
    it needs admin_menu.py's write access to departments.csv, which
    doesn't exist yet.

    Parameters:
        teacher_id (str): e.g. "TCH0001".

    Returns:
        bool: True if deactivated successfully, False otherwise.
    """
    teacher_row = utilities.find_row(config.TEACHERS_CSV, "teacher_id", teacher_id)
    if teacher_row is None:
        print(config.COLOR_ERROR + f"No teacher found with ID {teacher_id}." + config.COLOR_RESET)
        return False

    users = utilities.read_csv(config.USERS_CSV)
    found = False
    for row in users:
        if row.get("user_id") == teacher_row.get("user_id"):
            row["status"] = "inactive"
            found = True
            break

    if not found:
        print(config.COLOR_ERROR + f"No linked account found for teacher {teacher_id}." + config.COLOR_RESET)
        return False

    user_fieldnames = ["user_id", "username", "password", "role", "full_name", "email", "status", "created_date"]
    if utilities.write_csv(config.USERS_CSV, user_fieldnames, users):
        print(config.COLOR_SUCCESS + f"Teacher {teacher_id}'s account has been deactivated." + config.COLOR_RESET)
        return True

    print(config.COLOR_ERROR + f"Could not deactivate {teacher_id}." + config.COLOR_RESET)
    return False


# =============================================================================
# SELF-TEST (runs only when this file is executed directly, not on import)
# =============================================================================
if __name__ == "__main__":
    print(config.COLOR_INFO + "All teachers:" + config.COLOR_RESET)
    all_teachers = get_all_teachers()
    if all_teachers:
        headers = ["Teacher ID", "Name", "Department", "Subject", "Status"]
        rows = [
            [t["teacher_id"], t["full_name"], t["department"], t["subject"], t.get("status", "?")]
            for t in all_teachers
        ]
        utilities.print_table(headers, rows)
    else:
        print(config.COLOR_WARNING + "No teachers found. Run signup.py first to create one." + config.COLOR_RESET)
