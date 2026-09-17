"""
modules/admin_menu.py

The admin's home screen after login: every management area in one
place. Each numbered option opens its own submenu, which loops
until the admin backs out of it. Every action here calls into a
data-layer module (student.py, fee.py, etc.) that already exists --
this file is purely dispatch and prompting, no business logic of
its own.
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
import examination
import marks
import fee
import library
import timetable
import reports
import graphs
import backup


def admin_menu(current_user):
    """
    Run the admin's main menu loop until they log out.

    Parameters:
        current_user (dict): The logged-in admin's details, as
                              returned by login.login().
    """
    try:
        while True:
            config.clear_screen()
            config.print_header(f"ADMIN MENU - {current_user.get('full_name', 'Administrator')}")
            print(config.COLOR_PROMPT + """
  1. Student Management
  2. Teacher Management
  3. Attendance Management
  4. Examination & Marks
  5. Fee Management
  6. Library Management
  7. Timetable Management
  8. Reports
  9. Graphs
 10. Backup & Restore
 11. Logout
""" + config.COLOR_RESET)

            choice = utilities.get_valid_choice("Enter your choice (1-11): ", [str(n) for n in range(1, 12)])

            if choice == "11":
                print(config.COLOR_SUCCESS + "\nLogging out..." + config.COLOR_RESET)
                return
            elif choice == "1":
                _student_management_menu()
            elif choice == "2":
                _teacher_management_menu()
            elif choice == "3":
                _attendance_menu(current_user)
            elif choice == "4":
                _examination_marks_menu(current_user)
            elif choice == "5":
                _fee_menu()
            elif choice == "6":
                _library_menu()
            elif choice == "7":
                _timetable_menu()
            elif choice == "8":
                _reports_menu()
            elif choice == "9":
                _graphs_menu()
            elif choice == "10":
                _backup_menu()

    except (KeyboardInterrupt, EOFError):
        print(config.COLOR_WARNING + "\n\nReturning to main menu..." + config.COLOR_RESET)
    except Exception as error:
        print(config.COLOR_ERROR + f"\nAn unexpected error occurred: {error}" + config.COLOR_RESET)


def _get_validated_value(field, prompt):
    """Pick an appropriate validator based on which field is being edited."""
    if field == "contact_number":
        return utilities.get_valid_phone(prompt)
    if field == "semester":
        return utilities.get_valid_number(prompt, number_type=int, min_value=1, max_value=12)
    return utilities.get_non_empty_input(prompt)


# =============================================================================
# STUDENT MANAGEMENT
# =============================================================================
def _student_management_menu():
    while True:
        config.clear_screen()
        config.print_header("STUDENT MANAGEMENT")
        print(config.COLOR_PROMPT + """
  1. View All Students
  2. Search Students
  3. View Student Profile
  4. Update Student Profile
  5. Deactivate Student
  6. Back
""" + config.COLOR_RESET)
        choice = utilities.get_valid_choice("Enter your choice (1-6): ", [str(n) for n in range(1, 7)])

        if choice == "6":
            return
        elif choice == "1":
            _list_students(student.get_all_students())
        elif choice == "2":
            query = utilities.get_non_empty_input("Search term: ")
            _list_students(student.search_students(query))
        elif choice == "3":
            student_id = utilities.get_non_empty_input("Student ID: ")
            _show_profile(student.get_student_by_id(student_id), student_id)
        elif choice == "4":
            _update_student_flow()
        elif choice == "5":
            _deactivate_student_flow()
        utilities.pause()


def _list_students(students_list):
    headers = ["Student ID", "Name", "Department", "Course", "Sem", "Status"]
    rows = [[s["student_id"], s["full_name"], s["department"], s["course"], s.get("semester", ""), s.get("status", "?")] for s in students_list]
    utilities.print_table(headers, rows)


def _show_profile(profile, record_id):
    if profile is None:
        print(config.COLOR_ERROR + f"No record found with ID {record_id}." + config.COLOR_RESET)
        return
    for key, value in profile.items():
        print(f"  {key:<15}: {value}")


def _update_student_flow():
    student_id = utilities.get_non_empty_input("Student ID to update: ")
    profile = student.get_student_by_id(student_id)
    if profile is None:
        print(config.COLOR_ERROR + f"No student found with ID {student_id}." + config.COLOR_RESET)
        return

    fields = sorted(student.EDITABLE_FIELDS)
    print(config.COLOR_INFO + "Editable fields:" + config.COLOR_RESET)
    for index, field in enumerate(fields, start=1):
        print(f"  {index}. {field} (current: {profile.get(field)})")

    choice = utilities.get_valid_number("Which field to update (number): ", number_type=int, min_value=1, max_value=len(fields))
    field = fields[choice - 1]
    new_value = _get_validated_value(field, f"New value for {field}: ")
    student.update_student_profile(student_id, {field: new_value})


def _deactivate_student_flow():
    student_id = utilities.get_non_empty_input("Student ID to deactivate: ")
    confirm = utilities.get_valid_choice(f"Deactivate {student_id}? This blocks their login. (yes/no): ", ["yes", "no"])
    if confirm == "yes":
        student.deactivate_student(student_id)
    else:
        print(config.COLOR_WARNING + "Cancelled." + config.COLOR_RESET)


# =============================================================================
# TEACHER MANAGEMENT
# =============================================================================
def _teacher_management_menu():
    while True:
        config.clear_screen()
        config.print_header("TEACHER MANAGEMENT")
        print(config.COLOR_PROMPT + """
  1. View All Teachers
  2. Search Teachers
  3. View Teacher Profile
  4. Update Teacher Profile
  5. Deactivate Teacher
  6. Back
""" + config.COLOR_RESET)
        choice = utilities.get_valid_choice("Enter your choice (1-6): ", [str(n) for n in range(1, 7)])

        if choice == "6":
            return
        elif choice == "1":
            _list_teachers(teacher.get_all_teachers())
        elif choice == "2":
            query = utilities.get_non_empty_input("Search term: ")
            _list_teachers(teacher.search_teachers(query))
        elif choice == "3":
            teacher_id = utilities.get_non_empty_input("Teacher ID: ")
            _show_profile(teacher.get_teacher_by_id(teacher_id), teacher_id)
        elif choice == "4":
            _update_teacher_flow()
        elif choice == "5":
            _deactivate_teacher_flow()
        utilities.pause()


def _list_teachers(teachers_list):
    headers = ["Teacher ID", "Name", "Department", "Subject", "Designation", "Status"]
    rows = [[t["teacher_id"], t["full_name"], t["department"], t["subject"], t.get("designation", ""), t.get("status", "?")] for t in teachers_list]
    utilities.print_table(headers, rows)


def _update_teacher_flow():
    teacher_id = utilities.get_non_empty_input("Teacher ID to update: ")
    profile = teacher.get_teacher_by_id(teacher_id)
    if profile is None:
        print(config.COLOR_ERROR + f"No teacher found with ID {teacher_id}." + config.COLOR_RESET)
        return

    fields = sorted(teacher.EDITABLE_FIELDS)
    print(config.COLOR_INFO + "Editable fields:" + config.COLOR_RESET)
    for index, field in enumerate(fields, start=1):
        print(f"  {index}. {field} (current: {profile.get(field)})")

    choice = utilities.get_valid_number("Which field to update (number): ", number_type=int, min_value=1, max_value=len(fields))
    field = fields[choice - 1]
    new_value = _get_validated_value(field, f"New value for {field}: ")
    teacher.update_teacher_profile(teacher_id, {field: new_value})


def _deactivate_teacher_flow():
    teacher_id = utilities.get_non_empty_input("Teacher ID to deactivate: ")
    confirm = utilities.get_valid_choice(f"Deactivate {teacher_id}? This blocks their login. (yes/no): ", ["yes", "no"])
    if confirm == "yes":
        teacher.deactivate_teacher(teacher_id)
    else:
        print(config.COLOR_WARNING + "Cancelled." + config.COLOR_RESET)


# =============================================================================
# ATTENDANCE
# =============================================================================
def _attendance_menu(current_user):
    while True:
        config.clear_screen()
        config.print_header("ATTENDANCE MANAGEMENT")
        print(config.COLOR_PROMPT + """
  1. Mark Attendance
  2. View Attendance by Student
  3. View Attendance by Date
  4. View Low Attendance Students
  5. Back
""" + config.COLOR_RESET)
        choice = utilities.get_valid_choice("Enter your choice (1-5): ", [str(n) for n in range(1, 6)])

        if choice == "5":
            return
        elif choice == "1":
            student_id = utilities.get_non_empty_input("Student ID: ")
            date_str = utilities.get_valid_date("Date (YYYY-MM-DD): ")
            status = utilities.get_valid_choice("Status (present/absent/leave): ", ["present", "absent", "leave"])
            remarks = utilities.get_non_empty_input("Remarks (or '-' for none): ")
            marked_by = current_user.get("user_id", "ADMIN")
            attendance.mark_attendance(student_id, date_str, status, marked_by, "" if remarks == "-" else remarks)
        elif choice == "2":
            student_id = utilities.get_non_empty_input("Student ID: ")
            records = attendance.get_attendance_by_student(student_id)
            headers = ["Date", "Status", "Marked By", "Remarks"]
            rows = [[r["date"], r["status"], r["marked_by"], r["remarks"]] for r in records]
            utilities.print_table(headers, rows)
        elif choice == "3":
            date_str = utilities.get_valid_date("Date (YYYY-MM-DD): ")
            records = attendance.get_attendance_by_date(date_str)
            headers = ["Student ID", "Status", "Marked By"]
            rows = [[r["student_id"], r["status"], r["marked_by"]] for r in records]
            utilities.print_table(headers, rows)
        elif choice == "4":
            flagged = attendance.get_low_attendance_students()
            headers = ["Student ID", "Attendance %"]
            rows = [[entry["student_id"], entry["percentage"]] for entry in flagged]
            utilities.print_table(headers, rows)
        utilities.pause()


# =============================================================================
# EXAMINATION & MARKS
# =============================================================================
def _examination_marks_menu(current_user):
    while True:
        config.clear_screen()
        config.print_header("EXAMINATION & MARKS")
        print(config.COLOR_PROMPT + """
  1. Record Marks
  2. View Student Marks
  3. View Exam List
  4. View Exam Statistics
  5. Back
""" + config.COLOR_RESET)
        choice = utilities.get_valid_choice("Enter your choice (1-5): ", [str(n) for n in range(1, 6)])

        if choice == "5":
            return
        elif choice == "1":
            student_id = utilities.get_non_empty_input("Student ID: ")
            subject = utilities.get_non_empty_input("Subject: ")
            exam_type = utilities.get_non_empty_input("Exam type (e.g. Final): ")
            max_marks = utilities.get_valid_number("Max marks: ", number_type=float, min_value=1)
            marks_obtained = utilities.get_valid_number("Marks obtained: ", number_type=float, min_value=0, max_value=max_marks)
            credits = utilities.get_valid_number("Credits: ", number_type=int, min_value=1)
            exam_date = utilities.get_valid_date("Exam date (YYYY-MM-DD): ")
            recorded_by = current_user.get("user_id", "ADMIN")
            marks.record_marks(student_id, subject, exam_type, marks_obtained, max_marks, recorded_by, exam_date, credits)
        elif choice == "2":
            student_id = utilities.get_non_empty_input("Student ID: ")
            records = marks.get_marks_by_student(student_id)
            headers = ["Subject", "Exam Type", "Marks", "Max", "Credits"]
            rows = [[r["subject"], r["exam_type"], r["marks_obtained"], r["max_marks"], r.get("credits", "")] for r in records]
            utilities.print_table(headers, rows)
            sgpa = marks.calculate_sgpa(student_id)
            if sgpa is not None:
                print(config.COLOR_INFO + f"\nSGPA: {sgpa}" + config.COLOR_RESET)
        elif choice == "3":
            exams = examination.get_exam_list()
            headers = ["Subject", "Exam Type", "Date"]
            rows = [[e["subject"], e["exam_type"], e["exam_date"]] for e in exams]
            utilities.print_table(headers, rows)
        elif choice == "4":
            subject = utilities.get_non_empty_input("Subject: ")
            exam_type = utilities.get_non_empty_input("Exam type: ")
            stats = examination.get_exam_statistics(subject, exam_type)
            if stats:
                for key, value in stats.items():
                    print(f"  {key:<20}: {value}")
            else:
                print(config.COLOR_WARNING + "No results found for that exam." + config.COLOR_RESET)
        utilities.pause()


# =============================================================================
# FEE MANAGEMENT
# =============================================================================
def _fee_menu():
    while True:
        config.clear_screen()
        config.print_header("FEE MANAGEMENT")
        print(config.COLOR_PROMPT + """
  1. Generate Semester Fee
  2. Record Payment
  3. View Student Fees
  4. View Overdue Fees
  5. Back
""" + config.COLOR_RESET)
        choice = utilities.get_valid_choice("Enter your choice (1-5): ", [str(n) for n in range(1, 6)])

        if choice == "5":
            return
        elif choice == "1":
            student_id = utilities.get_non_empty_input("Student ID: ")
            due_date = utilities.get_valid_date("Due date (YYYY-MM-DD): ")
            fee.generate_semester_fee(student_id, due_date)
        elif choice == "2":
            fee_id = utilities.get_non_empty_input("Fee ID: ")
            amount = utilities.get_valid_number("Payment amount: ", number_type=float, min_value=0.01)
            mode = utilities.get_non_empty_input("Payment mode (Cash/Online/Cheque): ")
            fee.record_payment(fee_id, amount, mode)
        elif choice == "3":
            student_id = utilities.get_non_empty_input("Student ID: ")
            records = fee.get_fees_by_student(student_id)
            headers = ["Fee ID", "Type", "Due", "Paid", "Status"]
            rows = [[r["fee_id"], r["fee_type"], r["amount_due"], r["amount_paid"], r["status"]] for r in records]
            utilities.print_table(headers, rows)
        elif choice == "4":
            records = fee.get_overdue_fees()
            headers = ["Student ID", "Type", "Due", "Paid"]
            rows = [[r["student_id"], r["fee_type"], r["amount_due"], r["amount_paid"]] for r in records]
            utilities.print_table(headers, rows)
        utilities.pause()


# =============================================================================
# LIBRARY MANAGEMENT
# =============================================================================
def _library_menu():
    while True:
        config.clear_screen()
        config.print_header("LIBRARY MANAGEMENT")
        print(config.COLOR_PROMPT + """
  1. Add Book
  2. Search Books
  3. Issue Book
  4. Return Book
  5. View Overdue Books
  6. Back
""" + config.COLOR_RESET)
        choice = utilities.get_valid_choice("Enter your choice (1-6): ", [str(n) for n in range(1, 7)])

        if choice == "6":
            return
        elif choice == "1":
            isbn = utilities.get_non_empty_input("ISBN: ")
            title = utilities.get_non_empty_input("Title: ")
            author = utilities.get_non_empty_input("Author: ")
            category = utilities.get_non_empty_input("Category: ")
            library.add_book(isbn, title, author, category)
        elif choice == "2":
            query = utilities.get_non_empty_input("Search term: ")
            results = library.search_books(query)
            headers = ["Copy ID", "Title", "Author", "Status"]
            rows = [[r["copy_id"], r["title"], r["author"], r["status"]] for r in results]
            utilities.print_table(headers, rows)
        elif choice == "3":
            copy_id = utilities.get_non_empty_input("Copy ID: ")
            student_id = utilities.get_non_empty_input("Student ID: ")
            # Enforce future dates here too
            due_date = utilities.get_valid_date("Due date (YYYY-MM-DD): ", future_only=True)
            library.issue_book(copy_id, student_id, due_date)
        elif choice == "4":
            copy_id = utilities.get_non_empty_input("Copy ID: ")
            library.return_book(copy_id)
        elif choice == "5":
            records = library.get_overdue_books()
            headers = ["Copy ID", "Title", "Issued To", "Due"]
            rows = [[r["copy_id"], r["title"], r["issued_to"], r["due_date"]] for r in records]
            utilities.print_table(headers, rows)
        utilities.pause()


# =============================================================================
# TIMETABLE MANAGEMENT
# =============================================================================
def _timetable_menu():
    while True:
        config.clear_screen()
        config.print_header("TIMETABLE MANAGEMENT")
        print(config.COLOR_PROMPT + """
  1. Add Timetable Slot
  2. View Class Schedule
  3. View Teacher Schedule
  4. Delete Slot
  5. Back
""" + config.COLOR_RESET)
        choice = utilities.get_valid_choice("Enter your choice (1-5): ", [str(n) for n in range(1, 6)])

        if choice == "5":
            return
        elif choice == "1":
            department = utilities.get_non_empty_input("Department: ")
            course = utilities.get_non_empty_input("Course: ")
            semester = utilities.get_valid_number("Semester: ", number_type=int, min_value=1, max_value=12)
            day_of_week = utilities.get_valid_choice(f"Day ({'/'.join(timetable.DAY_ORDER)}): ", timetable.DAY_ORDER)
            period = utilities.get_valid_number("Period: ", number_type=int, min_value=1, max_value=12)
            time_slot = utilities.get_non_empty_input("Time slot (e.g. 09:00-09:45): ")
            subject = utilities.get_non_empty_input("Subject: ")
            teacher_id = utilities.get_non_empty_input("Teacher ID: ")
            room = utilities.get_non_empty_input("Room: ")
            timetable.add_timetable_slot(department, course, semester, day_of_week, period, time_slot, subject, teacher_id, room)
        elif choice == "2":
            department = utilities.get_non_empty_input("Department: ")
            course = utilities.get_non_empty_input("Course: ")
            semester = utilities.get_non_empty_input("Semester: ")
            schedule = timetable.get_schedule_for_class(department, course, semester)
            headers = ["Day", "Period", "Time", "Subject", "Teacher", "Room"]
            rows = [[s["day_of_week"], s["period"], s["time_slot"], s["subject"], s["teacher_id"], s["room"]] for s in schedule]
            utilities.print_table(headers, rows)
        elif choice == "3":
            teacher_id = utilities.get_non_empty_input("Teacher ID: ")
            schedule = timetable.get_schedule_for_teacher(teacher_id)
            headers = ["Day", "Period", "Time", "Subject", "Department/Course", "Room"]
            rows = [[s["day_of_week"], s["period"], s["time_slot"], s["subject"], f"{s['department']}/{s['course']}", s["room"]] for s in schedule]
            utilities.print_table(headers, rows)
        elif choice == "4":
            timetable_id = utilities.get_non_empty_input("Timetable ID to delete: ")
            timetable.delete_timetable_slot(timetable_id)
        utilities.pause()


# =============================================================================
# REPORTS
# =============================================================================
def _reports_menu():
    while True:
        config.clear_screen()
        config.print_header("REPORTS")
        print(config.COLOR_PROMPT + """
  1. Student Report Card
  2. Class Attendance Report
  3. Fee Collection Report
  4. Library Report
  5. Teacher Schedule Report
  6. Back
""" + config.COLOR_RESET)
        choice = utilities.get_valid_choice("Enter your choice (1-6): ", [str(n) for n in range(1, 7)])

        if choice == "6":
            return
        elif choice == "1":
            student_id = utilities.get_non_empty_input("Student ID: ")
            report = reports.generate_student_report_card(student_id)
            if report:
                print(config.COLOR_INFO + report + config.COLOR_RESET)
        elif choice == "2":
            department = utilities.get_non_empty_input("Department: ")
            course = utilities.get_non_empty_input("Course: ")
            semester = utilities.get_non_empty_input("Semester: ")
            print(config.COLOR_INFO + reports.generate_class_attendance_report(department, course, semester) + config.COLOR_RESET)
        elif choice == "3":
            print(config.COLOR_INFO + reports.generate_fee_collection_report() + config.COLOR_RESET)
        elif choice == "4":
            print(config.COLOR_INFO + reports.generate_library_report() + config.COLOR_RESET)
        elif choice == "5":
            teacher_id = utilities.get_non_empty_input("Teacher ID: ")
            report = reports.generate_teacher_schedule_report(teacher_id)
            if report:
                print(config.COLOR_INFO + report + config.COLOR_RESET)
        utilities.pause()


# =============================================================================
# GRAPHS
# =============================================================================
def _graphs_menu():
    while True:
        config.clear_screen()
        config.print_header("GRAPHS")
        print(config.COLOR_PROMPT + """
  1. Attendance Distribution (one student)
  2. Class Attendance Comparison
  3. Marks by Subject (one student)
  4. Fee Status Overview
  5. Back
""" + config.COLOR_RESET)
        choice = utilities.get_valid_choice("Enter your choice (1-5): ", [str(n) for n in range(1, 6)])

        if choice == "5":
            return
        elif choice == "1":
            student_id = utilities.get_non_empty_input("Student ID: ")
            graphs.plot_attendance_distribution(student_id)
        elif choice == "2":
            department = utilities.get_non_empty_input("Department: ")
            course = utilities.get_non_empty_input("Course: ")
            semester = utilities.get_non_empty_input("Semester: ")
            graphs.plot_class_attendance_comparison(department, course, semester)
        elif choice == "3":
            student_id = utilities.get_non_empty_input("Student ID: ")
            graphs.plot_marks_by_subject(student_id)
        elif choice == "4":
            graphs.plot_fee_status_overview()
        utilities.pause()


# =============================================================================
# BACKUP & RESTORE
# =============================================================================
def _backup_menu():
    while True:
        config.clear_screen()
        config.print_header("BACKUP & RESTORE")
        print(config.COLOR_PROMPT + """
  1. Create Backup
  2. List Backups
  3. Restore Backup
  4. Back
""" + config.COLOR_RESET)
        choice = utilities.get_valid_choice("Enter your choice (1-4): ", [str(n) for n in range(1, 5)])

        if choice == "4":
            return
        elif choice == "1":
            backup.create_backup()
        elif choice == "2":
            names = backup.list_backups()
            if names:
                for name in names:
                    print(f"  {name}")
            else:
                print(config.COLOR_WARNING + "No backups yet." + config.COLOR_RESET)
        elif choice == "3":
            names = backup.list_backups()
            if not names:
                print(config.COLOR_WARNING + "No backups available to restore." + config.COLOR_RESET)
            else:
                for index, name in enumerate(names, start=1):
                    print(f"  {index}. {name}")
                pick = utilities.get_valid_number("Which backup (number): ", number_type=int, min_value=1, max_value=len(names))
                confirm = utilities.get_valid_choice(
                    f"This will overwrite ALL current data with {names[pick - 1]}. Proceed? (yes/no): ", ["yes", "no"]
                )
                if confirm == "yes":
                    backup.restore_backup(names[pick - 1], confirm=True)
                else:
                    print(config.COLOR_WARNING + "Cancelled." + config.COLOR_RESET)
        utilities.pause()


# =============================================================================
# SELF-TEST (runs only when this file is executed directly, not on import)
# =============================================================================
if __name__ == "__main__":
    fake_admin = {"full_name": "Test Admin", "user_id": "U0001", "role": config.ROLE_ADMIN}
    admin_menu(fake_admin)
