"""
modules/signup.py

Handles new account creation for students and teachers.

Admin accounts are deliberately NOT offered here -- self-service
signup letting someone choose "admin" would be a serious security
hole, so new admin accounts (if ever needed) should be created by an
existing admin through admin_menu.py, not through this public flow.

Every signup writes to TWO files: a new row in users.csv (the
account) and a matching new row in students.csv or teachers.csv
(the profile), linked by user_id.
"""

import os
import sys

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_ROOT_DIR = os.path.dirname(_THIS_DIR)
for _path in (_ROOT_DIR, _THIS_DIR):
    if _path not in sys.path:
        sys.path.append(_path)

from datetime import date

try:
    from getpass import getpass
except ImportError:
    getpass = None

import config
import utilities


def _read_password(prompt):
    """
    Read a password with the input masked, if the environment
    supports it. Same behaviour as login.py's version -- kept local
    here rather than imported across modules, since it's an 8-line
    fallback wrapper, not shared state or logic worth coupling two
    modules over.

    Parameters:
        prompt (str): The text shown to the user.

    Returns:
        str: The entered password.
    """
    if getpass is not None:
        try:
            return getpass(prompt)
        except Exception:
            print(config.COLOR_WARNING + "(Masked input unavailable here -- password will be visible.)" + config.COLOR_RESET)
    return input(prompt)


def _select_department():
    """
    Show departments.csv as a numbered list and let the user pick
    one, instead of free-typing a name that might not match.

    Returns:
        str: The chosen department name.
    """
    departments = utilities.read_csv(config.DEPARTMENTS_CSV)
    if not departments:
        return utilities.get_non_empty_input("\nDepartment: ")

    print(config.COLOR_INFO + "\nAvailable departments:" + config.COLOR_RESET)
    for index, department in enumerate(departments, start=1):
        print(f"  {index}. {department['department_name']}")

    choice = utilities.get_valid_number(
        "\nSelect a department (number): ", number_type=int, min_value=1, max_value=len(departments)
    )
    return departments[choice - 1]["department_name"]


def _select_course():
    """
    Show courses.csv as a numbered list and let the user pick one.

    Returns:
        str: The chosen course name.
    """
    courses = utilities.read_csv(config.COURSES_CSV)
    if not courses:
        return utilities.get_non_empty_input("\nCourse: ")

    print(config.COLOR_INFO + "\nAvailable courses:" + config.COLOR_RESET)
    for index, course in enumerate(courses, start=1):
        print(f"  {index}. {course['course_name']}")

    choice = utilities.get_valid_number(
        "\nSelect a course (number): ", number_type=int, min_value=1, max_value=len(courses)
    )
    return courses[choice - 1]["course_name"]


def _create_account(role):
    """
    Collect and validate account-level fields, generate a new
    user_id, and write the row to users.csv.

    Parameters:
        role (str): config.ROLE_STUDENT or config.ROLE_TEACHER.

    Returns:
        dict | None: The new users.csv row, or None if it couldn't be saved.
    """
    print(config.COLOR_INFO + "\n--- Account Details ---" + config.COLOR_RESET)

    while True:
        username = utilities.get_non_empty_input("Choose a username: ")
        if utilities.is_duplicate(config.USERS_CSV, "username", username):
            print(config.COLOR_ERROR + "That username is already taken." + config.COLOR_RESET)
            continue
        break

    while True:
        password = _read_password("Choose a password: ")
        confirm_password = _read_password("Confirm password: ")
        if not password:
            print(config.COLOR_ERROR + "Password cannot be empty." + config.COLOR_RESET)
        elif password != confirm_password:
            print(config.COLOR_ERROR + "Passwords do not match." + config.COLOR_RESET)
        else:
            break

    while True:
        email = utilities.get_valid_email("Email address: ")
        if utilities.is_duplicate(config.USERS_CSV, "email", email):
            print(config.COLOR_ERROR + "That email is already registered." + config.COLOR_RESET)
            continue
        break

    full_name = utilities.get_non_empty_input("Full name: ")
    new_user_id = utilities.generate_next_id(config.USERS_CSV, "user_id", "U", 4)

    user_row = {
        "user_id": new_user_id,
        "username": username,
        "password": password,
        "role": role,
        "full_name": full_name,
        "email": email,
        "status": "active",
        "created_date": date.today().isoformat(),
    }
    user_fieldnames = ["user_id", "username", "password", "role", "full_name", "email", "status", "created_date"]

    if not utilities.append_csv_row(config.USERS_CSV, user_fieldnames, user_row):
        print(config.COLOR_ERROR + "Could not save the new account. Please try again later." + config.COLOR_RESET)
        return None
    return user_row


def _create_student_profile(user_row):
    """Collect student-specific fields and write a row to students.csv."""
    print(config.COLOR_INFO + "\n--- Student Details ---" + config.COLOR_RESET)

    date_of_birth = utilities.get_valid_date("Date of birth (YYYY-MM-DD): ")
    department = _select_department()
    course = _select_course()
    semester = utilities.get_valid_number("Current semester: ", number_type=int, min_value=1, max_value=12)
    contact_number = utilities.get_valid_phone("Contact number (10 digits): ")

    new_student_id = utilities.generate_next_id(config.STUDENTS_CSV, "student_id", "STU", 4)
    student_row = {
        "student_id": new_student_id,
        "user_id": user_row["user_id"],
        "full_name": user_row["full_name"],
        "date_of_birth": date_of_birth,
        "department": department,
        "course": course,
        "semester": semester,
        "contact_number": contact_number,
        "admission_date": date.today().isoformat(),
    }
    student_fieldnames = [
        "student_id", "user_id", "full_name", "date_of_birth",
        "department", "course", "semester", "contact_number", "admission_date",
    ]

    if utilities.append_csv_row(config.STUDENTS_CSV, student_fieldnames, student_row):
        print(config.COLOR_SUCCESS + f"\nStudent record created: {new_student_id}" + config.COLOR_RESET)
    else:
        print(config.COLOR_ERROR + "\nAccount was created, but the student profile could not be saved. "
              "Please contact the administrator." + config.COLOR_RESET)


def _create_teacher_profile(user_row):
    """Collect teacher-specific fields and write a row to teachers.csv."""
    print(config.COLOR_INFO + "\n--- Teacher Details ---" + config.COLOR_RESET)

    date_of_birth = utilities.get_valid_date("Date of birth (YYYY-MM-DD): ")
    department = _select_department()
    subject = utilities.get_non_empty_input("Subject taught: ")
    designation = utilities.get_non_empty_input("Designation (e.g. Assistant Professor): ")
    qualification = utilities.get_non_empty_input("Highest qualification: ")
    contact_number = utilities.get_valid_phone("Contact number (10 digits): ")

    new_teacher_id = utilities.generate_next_id(config.TEACHERS_CSV, "teacher_id", "TCH", 4)
    teacher_row = {
        "teacher_id": new_teacher_id,
        "user_id": user_row["user_id"],
        "full_name": user_row["full_name"],
        "date_of_birth": date_of_birth,
        "department": department,
        "subject": subject,
        "designation": designation,
        "qualification": qualification,
        "contact_number": contact_number,
        "joining_date": date.today().isoformat(),
    }
    teacher_fieldnames = [
        "teacher_id", "user_id", "full_name", "date_of_birth", "department",
        "subject", "designation", "qualification", "contact_number", "joining_date",
    ]

    if utilities.append_csv_row(config.TEACHERS_CSV, teacher_fieldnames, teacher_row):
        print(config.COLOR_SUCCESS + f"\nTeacher record created: {new_teacher_id}" + config.COLOR_RESET)
    else:
        print(config.COLOR_ERROR + "\nAccount was created, but the teacher profile could not be saved. "
              "Please contact the administrator." + config.COLOR_RESET)


def signup():
    """
    Run the full sign-up flow: choose a role, create the account in
    users.csv, then collect and save the role-specific profile.

    Returns:
        dict | None: The new account's details on success, or None
                      if cancelled or an error occurred.
    """
    config.clear_screen()
    config.print_header("SIGN UP")

    try:
        print(config.COLOR_PROMPT + "\nSign up as:" + config.COLOR_RESET)
        print("  1. Student")
        print("  2. Teacher")
        role_choice = utilities.get_valid_choice("\nEnter your choice (1/2): ", ["1", "2"])
        role = config.ROLE_STUDENT if role_choice == "1" else config.ROLE_TEACHER

        user_row = _create_account(role)
        if user_row is None:
            return None

        if role == config.ROLE_STUDENT:
            _create_student_profile(user_row)
        else:
            _create_teacher_profile(user_row)

        utilities.pause()
        return user_row

    except (KeyboardInterrupt, EOFError):
        print(config.COLOR_WARNING + "\nSign up cancelled." + config.COLOR_RESET)
        return None
    except Exception as error:
        print(config.COLOR_ERROR + f"\nAn unexpected error occurred during sign up: {error}" + config.COLOR_RESET)
        return None


# =============================================================================
# SELF-TEST (runs only when this file is executed directly, not on import)
# =============================================================================
if __name__ == "__main__":
    new_account = signup()
    if new_account:
        print(config.COLOR_INFO + f"\nNew account: {new_account['username']} ({new_account['role']})" + config.COLOR_RESET)
    else:
        print(config.COLOR_WARNING + "\nNo account was created." + config.COLOR_RESET)
