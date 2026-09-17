"""
modules/graphs.py

Matplotlib visualizations over the same data reports.py summarizes
as text: attendance, marks, and fees. Each function saves a PNG to
a local charts/ folder (so there's always a persistent file for a
project report) and also opens it interactively via plt.show() when
a display is available.
"""

import os
import sys

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_ROOT_DIR = os.path.dirname(_THIS_DIR)
for _path in (_ROOT_DIR, _THIS_DIR):
    if _path not in sys.path:
        sys.path.append(_path)

import matplotlib.pyplot as plt

import config
import utilities
import student
import attendance
import marks
import fee


CHARTS_DIR = os.path.join(_ROOT_DIR, "charts")


def _prepare_output_dir():
    """Make sure the charts/ folder exists before saving into it."""
    try:
        os.makedirs(CHARTS_DIR, exist_ok=True)
        return True
    except OSError as error:
        print(config.COLOR_ERROR + f"Could not create charts folder: {error}" + config.COLOR_RESET)
        return False


def _save_and_show(figure, filename):
    """
    Save a figure to charts/filename and display it if a screen is
    available. Saving comes first, since some backends clear the
    figure once shown; the figure is closed afterward either way, so
    repeated calls in one run don't accumulate open figures.

    Parameters:
        figure: The matplotlib Figure to save/show.
        filename (str): e.g. "attendance_STU0001.png".

    Returns:
        str | None: Full path to the saved file, or None if it
                     couldn't be saved.
    """
    if not _prepare_output_dir():
        return None

    output_path = os.path.join(CHARTS_DIR, filename)
    try:
        figure.savefig(output_path, bbox_inches="tight")
        print(config.COLOR_SUCCESS + f"Chart saved: {output_path}" + config.COLOR_RESET)
    except Exception as error:
        print(config.COLOR_ERROR + f"Could not save chart: {error}" + config.COLOR_RESET)
        return None

    try:
        plt.show()
    except Exception:
        # No display available (e.g. running headless) -- the saved
        # file above is still there, so this isn't a real failure.
        pass
    finally:
        plt.close(figure)

    return output_path


def plot_attendance_distribution(student_id):
    """
    Pie chart of one student's present/absent/leave counts.

    Parameters:
        student_id (str): e.g. "STU0001".

    Returns:
        str | None: Path to the saved chart, or None if there's no
                     attendance data.
    """
    records = attendance.get_attendance_by_student(student_id)
    if not records:
        print(config.COLOR_WARNING + f"No attendance records for {student_id}." + config.COLOR_RESET)
        return None

    counts = {"present": 0, "absent": 0, "leave": 0}
    for record in records:
        status = record.get("status", "")
        if status in counts:
            counts[status] += 1

    figure, axis = plt.subplots()
    labels = [label.capitalize() for label, value in counts.items() if value > 0]
    values = [value for value in counts.values() if value > 0]
    colors = {"Present": "#4CAF50", "Absent": "#F44336", "Leave": "#FFC107"}
    axis.pie(values, labels=labels, autopct="%1.1f%%", colors=[colors[label] for label in labels])
    axis.set_title(f"Attendance Distribution - {student_id}")

    return _save_and_show(figure, f"attendance_{student_id}.png")


def plot_class_attendance_comparison(department, course, semester):
    """
    Bar chart comparing attendance percentage across every student
    in a class.

    Parameters:
        department (str), course (str), semester (str | int)

    Returns:
        str | None: Path to the saved chart, or None if the class
                     has no students.
    """
    class_students = [
        s for s in student.get_all_students()
        if s.get("department") == department
        and s.get("course") == course
        and s.get("semester") == str(semester)
    ]
    if not class_students:
        print(config.COLOR_WARNING + "No students found for this class." + config.COLOR_RESET)
        return None

    names = [entry["full_name"] for entry in class_students]
    percentages = [attendance.calculate_attendance_percentage(entry["student_id"]) for entry in class_students]

    figure, axis = plt.subplots(figsize=(max(6, len(names) * 0.8), 5))
    axis.bar(names, percentages, color="#2196F3")
    axis.axhline(y=attendance.LOW_ATTENDANCE_THRESHOLD, color="#F44336", linestyle="--",
                 label=f"{attendance.LOW_ATTENDANCE_THRESHOLD}% threshold")
    axis.set_ylabel("Attendance %")
    axis.set_title(f"Attendance - {department} / {course} / Semester {semester}")
    axis.set_ylim(0, 100)
    axis.legend()
    plt.xticks(rotation=30, ha="right")
    figure.tight_layout()

    return _save_and_show(figure, f"class_attendance_{department}_{semester}.png".replace(" ", "_"))


def plot_marks_by_subject(student_id, exam_type="Final"):
    """
    Bar chart of one student's percentage in every subject recorded
    for a given exam_type.

    Parameters:
        student_id (str): e.g. "STU0001".
        exam_type (str): Default "Final".

    Returns:
        str | None: Path to the saved chart, or None if there's no
                     marks data.
    """
    records = marks.get_marks_by_student(student_id, exam_type)
    if not records:
        print(config.COLOR_WARNING + f"No '{exam_type}' marks for {student_id}." + config.COLOR_RESET)
        return None

    subjects, percentages = [], []
    for record in records:
        try:
            obtained = float(record.get("marks_obtained", 0))
            maximum = float(record.get("max_marks", 0))
            if maximum > 0:
                subjects.append(record["subject"])
                percentages.append(round((obtained / maximum) * 100, 2))
        except ValueError:
            continue

    figure, axis = plt.subplots()
    axis.bar(subjects, percentages, color="#673AB7")
    axis.set_ylabel("Percentage")
    axis.set_title(f"Marks by Subject - {student_id} ({exam_type})")
    axis.set_ylim(0, 100)
    plt.xticks(rotation=20, ha="right")
    figure.tight_layout()

    return _save_and_show(figure, f"marks_{student_id}_{exam_type}.png".replace(" ", "_"))


def plot_fee_status_overview():
    """
    Pie chart of total fee amounts by status (paid / pending / overdue)
    across every student.

    Returns:
        str | None: Path to the saved chart, or None if there's no
                     fee data.
    """
    all_fees = utilities.read_csv(config.FEES_CSV)
    if not all_fees:
        print(config.COLOR_WARNING + "No fee records found." + config.COLOR_RESET)
        return None

    totals = {"paid": 0.0, "pending": 0.0, "overdue": 0.0}
    for record in all_fees:
        status = fee.get_fee_status(record)
        try:
            due = float(record.get("amount_due", 0))
            paid = float(record.get("amount_paid", 0) or 0)
        except ValueError:
            continue
        totals[status] += paid if status == "paid" else (due - paid)

    figure, axis = plt.subplots()
    labels = [label.capitalize() for label, value in totals.items() if value > 0]
    values = [value for value in totals.values() if value > 0]
    colors = {"Paid": "#4CAF50", "Pending": "#FFC107", "Overdue": "#F44336"}
    axis.pie(values, labels=labels, autopct="%1.1f%%", colors=[colors[label] for label in labels])
    axis.set_title("Fee Status Overview")

    return _save_and_show(figure, "fee_status_overview.png")


# =============================================================================
# SELF-TEST (runs only when this file is executed directly, not on import)
# =============================================================================
if __name__ == "__main__":
    students = student.get_all_students()
    if not students:
        print(config.COLOR_WARNING + "No students found. Run signup.py first." + config.COLOR_RESET)
    else:
        test_student = students[0]
        plot_attendance_distribution(test_student["student_id"])
        plot_marks_by_subject(test_student["student_id"])
        plot_fee_status_overview()
