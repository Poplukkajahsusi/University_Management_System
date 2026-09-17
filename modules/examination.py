"""
modules/examination.py

Exam-level views over marks.csv: what exams have been conducted,
how the whole class did on a given exam, and class-wide statistics.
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

# CBSE's standard per-subject passing mark.
PASS_PERCENTAGE = 33.0

def get_exam_list():
    """
    Return every distinct exam that has been conducted.
    """
    records = utilities.read_csv(config.MARKS_CSV)
    seen = set()
    exams = []

    for record in records:
        key = (record.get("subject"), record.get("exam_type"), record.get("exam_date"))
        if key not in seen:
            seen.add(key)
            exams.append({"subject": key[0], "exam_type": key[1], "exam_date": key[2]})

    return sorted(exams, key=lambda exam: exam["exam_date"], reverse=True)


def get_exam_results(subject, exam_type):
    """
    Return every student's mark for one specific exam (Case-Insensitive).
    """
    records = utilities.read_csv(config.MARKS_CSV)
    
    search_subject = str(subject).strip().lower()
    search_type = str(exam_type).strip().lower()

    return [
        record for record in records
        if record.get("subject", "").strip().lower() == search_subject 
        and record.get("exam_type", "").strip().lower() == search_type
    ]


def get_exam_statistics(subject, exam_type):
    """
    Compute class-wide statistics for one exam.
    """
    results = get_exam_results(subject, exam_type)
    if not results:
        return None

    percentages = []
    for record in results:
        try:
            obtained = float(record.get("marks_obtained", 0))
            maximum = float(record.get("max_marks", 0))
            if maximum > 0:
                percentages.append((obtained / maximum) * 100)
        except ValueError:
            continue

    if not percentages:
        return None

    passed = sum(1 for percentage in percentages if percentage >= PASS_PERCENTAGE)

    return {
        "subject": subject.title(), # Capitalizes the output nicely
        "exam_type": exam_type.title(),
        "students_appeared": len(percentages),
        "average_percentage": round(sum(percentages) / len(percentages), 2),
        "highest_percentage": round(max(percentages), 2),
        "lowest_percentage": round(min(percentages), 2),
        "passed": passed,
        "failed": len(percentages) - passed,
    }

# =============================================================================
# SELF-TEST 
# =============================================================================
if __name__ == "__main__":
    exams = get_exam_list()

    if not exams:
        print(config.COLOR_WARNING + "No exams found yet." + config.COLOR_RESET)
    else:
        print(config.COLOR_INFO + "Exams conducted so far:" + config.COLOR_RESET)
        headers = ["Subject", "Exam Type", "Date"]
        rows = [[exam["subject"], exam["exam_type"], exam["exam_date"]] for exam in exams]
        utilities.print_table(headers, rows)
