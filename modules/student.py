"""
modules/student.py

Core student data operations: look up, list, search, and update
student records. signup.py already handles *creating* a student
profile -- this module covers everything that happens afterward.

Deliberately returns data rather than printing it directly. Display
and menu interaction belong to student_menu.py / admin_menu.py, not
here, this keeps the data layer reusable by any caller, not just
one specific menu screen.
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


# Fields that can be changed after signup. full_name is deliberately
# excluded -- it's duplicated in users.csv for convenience, and
# editing it here without also updating that row would let the two
# fall out of sync. date_of_birth and admission_date are historical
# facts, not editable settings.
EDITABLE_FIELDS = {"department", "course", "semester", "contact_number"}


def get_student_by_id(student_id):
    """
    Look up one student's full profile: their students.csv row,
    merged with account fields (username, email, status) from
    users.csv.

    Parameters:
        student_id (str): e.g. "STU0001".

    Returns:
        dict | None: The merged profile, or None if no such student exists.
    """
    student_row = utilities.find_row(config.STUDENTS_CSV, "student_id", student_id)
    if student_row is None:
        return None

    account_row = utilities.find_row(config.USERS_CSV, "user_id", student_row.get("user_id", ""))

    profile = dict(student_row)
    if account_row:
        profile["username"] = account_row.get("username")
        profile["email"] = account_row.get("email")
        profile["status"] = account_row.get("status")
    return profile


def get_all_students():
    """
    Return every student's profile, merged with their account status.

    Returns:
        list[dict]: One merged profile dict per student.
    """
    student_rows = utilities.read_csv(config.STUDENTS_CSV)
    users = utilities.read_csv(config.USERS_CSV)
    users_by_id = {user["user_id"]: user for user in users}

    profiles = []
    for student_row in student_rows:
        profile = dict(student_row)
        account_row = users_by_id.get(student_row.get("user_id"))
        if account_row:
            profile["username"] = account_row.get("username")
            profile["email"] = account_row.get("email")
            profile["status"] = account_row.get("status")
        profiles.append(profile)
    return profiles


def search_students(query):
    """
    Search students by ID, name, department, or course
    (case-insensitive, partial match).

    Parameters:
        query (str): Text to search for.

    Returns:
        list[dict]: Matching student profiles.
    """
    query = query.strip().lower()
    if not query:
        return []

    searchable_fields = ("student_id", "full_name", "department", "course")
    matches = []
    for profile in get_all_students():
        for field in searchable_fields:
            if query in str(profile.get(field, "")).lower():
                matches.append(profile)
                break
    return matches


def update_student_profile(student_id, updates):
    """
    Update one or more editable fields on a student's record.

    Parameters:
        student_id (str): e.g. "STU0001".
        updates (dict): Field/value pairs to change. Only keys in
                         EDITABLE_FIELDS are applied; anything else
                         is silently ignored.

    Returns:
        bool: True if the student was found and the update was
              saved, False otherwise.
    """
    students = utilities.read_csv(config.STUDENTS_CSV)
    found = False

    for row in students:
        if row.get("student_id") == student_id:
            for field, value in updates.items():
                if field in EDITABLE_FIELDS:
                    row[field] = value
            found = True
            break

    if not found:
        print(config.COLOR_ERROR + f"No student found with ID {student_id}." + config.COLOR_RESET)
        return False

    fieldnames = [
        "student_id", "user_id", "full_name", "date_of_birth",
        "department", "course", "semester", "contact_number", "admission_date",
    ]
    if utilities.write_csv(config.STUDENTS_CSV, fieldnames, students):
        print(config.COLOR_SUCCESS + f"Student {student_id} updated successfully." + config.COLOR_RESET)
        return True

    print(config.COLOR_ERROR + f"Could not save changes for {student_id}." + config.COLOR_RESET)
    return False


def deactivate_student(student_id):
    """
    Soft-delete a student: mark their account inactive in users.csv
    rather than removing rows from students.csv.

    Deliberately not a hard delete -- attendance, marks, and fee
    records all reference student_id, so removing the row outright
    would orphan every one of those. Deactivating preserves history
    while blocking future logins.

    Parameters:
        student_id (str): e.g. "STU0001".

    Returns:
        bool: True if deactivated successfully, False otherwise.
    """
    student_row = utilities.find_row(config.STUDENTS_CSV, "student_id", student_id)
    if student_row is None:
        print(config.COLOR_ERROR + f"No student found with ID {student_id}." + config.COLOR_RESET)
        return False

    users = utilities.read_csv(config.USERS_CSV)
    found = False
    for row in users:
        if row.get("user_id") == student_row.get("user_id"):
            row["status"] = "inactive"
            found = True
            break

    if not found:
        print(config.COLOR_ERROR + f"No linked account found for student {student_id}." + config.COLOR_RESET)
        return False

    user_fieldnames = ["user_id", "username", "password", "role", "full_name", "email", "status", "created_date"]
    if utilities.write_csv(config.USERS_CSV, user_fieldnames, users):
        print(config.COLOR_SUCCESS + f"Student {student_id}'s account has been deactivated." + config.COLOR_RESET)
        return True

    print(config.COLOR_ERROR + f"Could not deactivate {student_id}." + config.COLOR_RESET)
    return False


# =============================================================================
# SELF-TEST (runs only when this file is executed directly, not on import)
# =============================================================================
if __name__ == "__main__":
    print(config.COLOR_INFO + "All students:" + config.COLOR_RESET)
    all_students = get_all_students()
    if all_students:
        headers = ["Student ID", "Name", "Department", "Course", "Status"]
        rows = [
            [s["student_id"], s["full_name"], s["department"], s["course"], s.get("status", "?")]
            for s in all_students
        ]
        utilities.print_table(headers, rows)
    else:
        print(config.COLOR_WARNING + "No students found. Run signup.py first to create one." + config.COLOR_RESET)
