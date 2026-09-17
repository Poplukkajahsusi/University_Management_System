"""
modules/teacher_menu.py

The teacher's home screen after login: broader than student_menu.py
(teachers CAN mark attendance and record marks -- that's their
actual job), but narrower than admin_menu.py (no access to fees,
library admin actions, other teachers' records, backups, etc.).

Marking attendance/recording marks isn't hard-restricted to only
the teacher's own classes -- "My Teaching Schedule" is shown as a
quick reference to help them pick the right student, but the action
itself trusts the teacher rather than blocking substitutions or
edge cases a rigid check would get wrong.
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
import teacher
import attendance
import marks
import examination
import timetable
import reports


def teacher_menu(current_user):
    """
    Run the teacher's main menu loop until they log out.

    Parameters:
        current_user (dict): The logged-in teacher's details, as
                              returned by login.login().
    """
    teacher_row = utilities.find_row(config.TEACHERS_CSV, "user_id", current_user.get("user_id", ""))
    if teacher_row is None:
        print(config.COLOR_ERROR + "No teacher record is linked to this account. Please contact the administrator." + config.COLOR_RESET)
        utilities.pause()
        return

    teacher_id = teacher_row["teacher_id"]

    try:
        while True:
            config.clear_screen()
            config.print_header(f"TEACHER MENU - {current_user.get('full_name', '')}")
            print(config.COLOR_PROMPT + """
  1. View My Profile
  2. Update Contact Number
  3. My Teaching Schedule
  4. Mark Attendance
  5. View Student Attendance
  6. Class Attendance Report
  7. Record Marks
  8. View Student Marks
  9. Exam Statistics
 10. Logout
""" + config.COLOR_RESET)

            choice = utilities.get_valid_choice("Enter your choice (1-10): ", [str(n) for n in range(1, 11)])

            if choice == "10":
                print(config.COLOR_SUCCESS + "\nLogging out..." + config.COLOR_RESET)
                return
            elif choice == "1":
                _view_profile(teacher_id)
            elif choice == "2":
                _update_contact_number(teacher_id)
            elif choice == "3":
                _view_schedule(teacher_id)
            elif choice == "4":
                _mark_attendance(teacher_id)
            elif choice == "5":
                _view_student_attendance()
            elif choice == "6":
                _class_attendance_report()
            elif choice == "7":
                _record_marks(teacher_id)
            elif choice == "8":
                _view_student_marks()
            elif choice == "9":
                _exam_statistics()
            utilities.pause()

    except (KeyboardInterrupt, EOFError):
        print(config.COLOR_WARNING + "\n\nReturning to main menu..." + config.COLOR_RESET)
    except Exception as error:
        print(config.COLOR_ERROR + f"\nAn unexpected error occurred: {error}" + config.COLOR_RESET)


def _view_profile(teacher_id):
    profile = teacher.get_teacher_by_id(teacher_id)
    if profile is None:
        print(config.COLOR_ERROR + "Profile not found." + config.COLOR_RESET)
        return
    for key, value in profile.items():
        print(f"  {key:<15}: {value}")


def _update_contact_number(teacher_id):
    new_number = utilities.get_valid_phone("New contact number (10 digits): ")
    teacher.update_teacher_profile(teacher_id, {"contact_number": new_number})


def _view_schedule(teacher_id):
    schedule = timetable.get_schedule_for_teacher(teacher_id)
    headers = ["Day", "Period", "Time", "Subject", "Department/Course", "Room"]
    rows = [[s["day_of_week"], s["period"], s["time_slot"], s["subject"], f"{s['department']}/{s['course']}", s["room"]] for s in schedule]
    utilities.print_table(headers, rows)


def _mark_attendance(teacher_id):
    print(config.COLOR_INFO + "Your schedule (for reference):" + config.COLOR_RESET)
    _view_schedule(teacher_id)
    print()

    student_id = utilities.get_non_empty_input("Student ID: ")
    date_str = utilities.get_valid_date("Date (YYYY-MM-DD): ")
    status = utilities.get_valid_choice("Status (present/absent/leave): ", ["present", "absent", "leave"])
    remarks = utilities.get_non_empty_input("Remarks (or '-' for none): ")
    attendance.mark_attendance(student_id, date_str, status, teacher_id, "" if remarks == "-" else remarks)


def _view_student_attendance():
    student_id = utilities.get_non_empty_input("Student ID: ")
    records = attendance.get_attendance_by_student(student_id)
    headers = ["Date", "Status", "Marked By", "Remarks"]
    rows = [[r["date"], r["status"], r["marked_by"], r["remarks"]] for r in records]
    utilities.print_table(headers, rows)
    percentage = attendance.calculate_attendance_percentage(student_id)
    print(config.COLOR_INFO + f"\nOverall attendance: {percentage}%" + config.COLOR_RESET)


def _class_attendance_report():
    department = utilities.get_non_empty_input("Department: ")
    course = utilities.get_non_empty_input("Course: ")
    semester = utilities.get_non_empty_input("Semester: ")
    print(config.COLOR_INFO + reports.generate_class_attendance_report(department, course, semester) + config.COLOR_RESET)


def _record_marks(teacher_id):
    student_id = utilities.get_non_empty_input("Student ID: ")
    subject = utilities.get_non_empty_input("Subject: ")
    exam_type = utilities.get_non_empty_input("Exam type (e.g. Final): ")
    max_marks = utilities.get_valid_number("Max marks: ", number_type=float, min_value=1)
    marks_obtained = utilities.get_valid_number("Marks obtained: ", number_type=float, min_value=0, max_value=max_marks)
    credits = utilities.get_valid_number("Credits: ", number_type=int, min_value=1)
    exam_date = utilities.get_valid_date("Exam date (YYYY-MM-DD): ")
    marks.record_marks(student_id, subject, exam_type, marks_obtained, max_marks, teacher_id, exam_date, credits)


def _view_student_marks():
    student_id = utilities.get_non_empty_input("Student ID: ")
    records = marks.get_marks_by_student(student_id)
    headers = ["Subject", "Exam Type", "Marks", "Max", "Credits"]
    rows = [[r["subject"], r["exam_type"], r["marks_obtained"], r["max_marks"], r.get("credits", "")] for r in records]
    utilities.print_table(headers, rows)
    sgpa = marks.calculate_sgpa(student_id)
    if sgpa is not None:
        print(config.COLOR_INFO + f"\nSGPA: {sgpa}" + config.COLOR_RESET)


def _exam_statistics():
    subject = utilities.get_non_empty_input("Subject: ")
    exam_type = utilities.get_non_empty_input("Exam type: ")
    stats = examination.get_exam_statistics(subject, exam_type)
    if stats:
        for key, value in stats.items():
            print(f"  {key:<20}: {value}")
    else:
        print(config.COLOR_WARNING + "No results found for that exam." + config.COLOR_RESET)


# =============================================================================
# SELF-TEST (runs only when this file is executed directly, not on import)
# =============================================================================
if __name__ == "__main__":
    teachers = teacher.get_all_teachers()
    if not teachers:
        print(config.COLOR_WARNING + "No teachers found. Run signup.py first." + config.COLOR_RESET)
    else:
        test_teacher = teachers[0]
        fake_login = {"user_id": test_teacher["user_id"], "full_name": test_teacher["full_name"], "role": config.ROLE_TEACHER}
        teacher_menu(fake_login)
