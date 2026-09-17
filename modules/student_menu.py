"""
modules/student_menu.py

The student's home screen after login: view-only access to their
own attendance, marks, fees, and timetable, plus limited self-service
(library self-checkout, updating their own contact number).

Deliberately narrower than admin_menu.py in two ways that matter:
  1. Fee payment is view-only here. Nothing stops a student from
     typing in a fake "I paid this" the way admin_menu.py's flow
     does -- there's no actual payment verification behind it, so
     letting a student self-record a payment would be a real
     integrity hole. Recording a payment stays an admin action.
  2. Profile self-editing is limited to contact_number only, even
     though student.update_student_profile() (and EDITABLE_FIELDS)
     also allow department/course/semester -- those stay
     administrative changes, not something a student can grant
     themselves through this menu.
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


# Unlike student.EDITABLE_FIELDS (used by admin_menu.py), a student
# can only change their own contact number through this menu --
# department/course/semester stay administrative changes.
STUDENT_SELF_EDITABLE_FIELDS = {"contact_number"}


def student_menu(current_user):
    """
    Run the student's main menu loop until they log out.

    Parameters:
        current_user (dict): The logged-in student's details, as
                              returned by login.login().
    """
    student_row = utilities.find_row(config.STUDENTS_CSV, "user_id", current_user.get("user_id", ""))
    if student_row is None:
        print(config.COLOR_ERROR + "No student record is linked to this account. Please contact the administrator." + config.COLOR_RESET)
        utilities.pause()
        return

    student_id = student_row["student_id"]

    try:
        while True:
            config.clear_screen()
            config.print_header(f"STUDENT MENU - {current_user.get('full_name', '')}")
            print(config.COLOR_PROMPT + """
  1. View My Profile
  2. Update Contact Number
  3. View My Attendance
  4. View My Marks & SGPA
  5. View My Fees
  6. View My Timetable
  7. Library
  8. Logout
""" + config.COLOR_RESET)

            choice = utilities.get_valid_choice("Enter your choice (1-8): ", [str(n) for n in range(1, 9)])

            if choice == "8":
                print(config.COLOR_SUCCESS + "\nLogging out..." + config.COLOR_RESET)
                return
            elif choice == "1":
                _view_profile(student_id)
            elif choice == "2":
                _update_contact_number(student_id)
            elif choice == "3":
                _view_attendance(student_id)
            elif choice == "4":
                _view_marks(student_id)
            elif choice == "5":
                _view_fees(student_id)
            elif choice == "6":
                _view_timetable(student_row)
            elif choice == "7":
                _library_menu(student_id)
            utilities.pause()

    except (KeyboardInterrupt, EOFError):
        print(config.COLOR_WARNING + "\n\nReturning to main menu..." + config.COLOR_RESET)
    except Exception as error:
        print(config.COLOR_ERROR + f"\nAn unexpected error occurred: {error}" + config.COLOR_RESET)


def _view_profile(student_id):
    profile = student.get_student_by_id(student_id)
    if profile is None:
        print(config.COLOR_ERROR + "Profile not found." + config.COLOR_RESET)
        return
    for key, value in profile.items():
        print(f"  {key:<15}: {value}")


def _update_contact_number(student_id):
    new_number = utilities.get_valid_phone("New contact number (10 digits): ")
    student.update_student_profile(student_id, {"contact_number": new_number})


def _view_attendance(student_id):
    records = attendance.get_attendance_by_student(student_id)
    headers = ["Date", "Status", "Remarks"]
    rows = [[r["date"], r["status"], r["remarks"]] for r in records]
    utilities.print_table(headers, rows)
    percentage = attendance.calculate_attendance_percentage(student_id)
    print(config.COLOR_INFO + f"\nOverall attendance: {percentage}%" + config.COLOR_RESET)
    if percentage < attendance.LOW_ATTENDANCE_THRESHOLD:
        print(config.COLOR_WARNING + f"This is below the {attendance.LOW_ATTENDANCE_THRESHOLD}% requirement." + config.COLOR_RESET)


def _view_marks(student_id):
    records = marks.get_marks_by_student(student_id)
    headers = ["Subject", "Exam Type", "Marks", "Max", "Grade"]
    rows = []
    for r in records:
        try:
            percentage = (float(r["marks_obtained"]) / float(r["max_marks"])) * 100
            grade, _ = marks.get_grade(percentage)
        except (ValueError, ZeroDivisionError):
            grade = "-"
        rows.append([r["subject"], r["exam_type"], r["marks_obtained"], r["max_marks"], grade])
    utilities.print_table(headers, rows)
    sgpa = marks.calculate_sgpa(student_id)
    if sgpa is not None:
        print(config.COLOR_INFO + f"\nSGPA: {sgpa}" + config.COLOR_RESET)


def _view_fees(student_id):
    records = fee.get_fees_by_student(student_id)
    headers = ["Fee ID", "Type", "Due", "Paid", "Status"]
    rows = [[r["fee_id"], r["fee_type"], r["amount_due"], r["amount_paid"], r["status"]] for r in records]
    utilities.print_table(headers, rows)
    total_due = fee.get_total_due(student_id)
    print(config.COLOR_INFO + f"\nTotal outstanding: {total_due}" + config.COLOR_RESET)
    print(config.COLOR_WARNING + "To make a payment, please contact the accounts office." + config.COLOR_RESET)


def _view_timetable(student_row):
    schedule = timetable.get_schedule_for_class(
        student_row.get("department", ""), student_row.get("course", ""), student_row.get("semester", "")
    )
    headers = ["Day", "Period", "Time", "Subject", "Teacher", "Room"]
    rows = []
    for s in schedule:
        teacher_profile = teacher.get_teacher_by_id(s.get("teacher_id", ""))
        teacher_name = teacher_profile["full_name"] if teacher_profile else s.get("teacher_id", "")
        rows.append([s["day_of_week"], s["period"], s["time_slot"], s["subject"], teacher_name, s["room"]])
    utilities.print_table(headers, rows)


def _library_menu(student_id):
    while True:
        config.clear_screen()
        config.print_header("LIBRARY")
        print(config.COLOR_PROMPT + """
  1. Search Books
  2. Issue a Book to Myself
  3. Return a Book
  4. View Books I Currently Have
  5. Back
""" + config.COLOR_RESET)
        choice = utilities.get_valid_choice("Enter your choice (1-5): ", [str(n) for n in range(1, 6)])

        if choice == "5":
            return
        elif choice == "1":
            query = utilities.get_non_empty_input("Search term: ")
            results = library.search_books(query)
            headers = ["Copy ID", "Title", "Author", "Status"]
            rows = [[r["copy_id"], r["title"], r["author"], r["status"]] for r in results]
            utilities.print_table(headers, rows)
        elif choice == "2":
            copy_id = utilities.get_non_empty_input("Copy ID to issue: ")
            # Add future_only=True to prevent time-traveling due dates!
            due_date = utilities.get_valid_date("Return by (YYYY-MM-DD): ", future_only=True)
            library.issue_book(copy_id, student_id, due_date)
        elif choice == "3":
            copy_id = utilities.get_non_empty_input("Copy ID to return: ")
            
            # 1. Get all books currently issued to this specific student
            # (Note: if you changed this to user_id in the previous step, make sure to use that here!)
            my_books = library.get_books_issued_to(student_id) 
            
            # 2. Extract just the Copy IDs into a simple list
            my_copy_ids = [book.get("copy_id") for book in my_books]
            
            # 3. Check if the typed ID belongs to them before returning
            if copy_id not in my_copy_ids:
                print(config.COLOR_ERROR + "Action Denied: You cannot return a book that is not issued to your account." + config.COLOR_RESET)
            else:
                library.return_book(copy_id)
        elif choice == "4":
            issued = library.get_books_issued_to(student_id)
            headers = ["Copy ID", "Title", "Due"]
            rows = [[r["copy_id"], r["title"], r["due_date"]] for r in issued]
            utilities.print_table(headers, rows)
        utilities.pause()


# =============================================================================
# SELF-TEST (runs only when this file is executed directly, not on import)
# =============================================================================
if __name__ == "__main__":
    students = student.get_all_students()
    if not students:
        print(config.COLOR_WARNING + "No students found. Run signup.py first." + config.COLOR_RESET)
    else:
        test_student = students[0]
        fake_login = {"user_id": test_student["user_id"], "full_name": test_student["full_name"], "role": config.ROLE_STUDENT}
        student_menu(fake_login)
