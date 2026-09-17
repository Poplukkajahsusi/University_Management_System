"""
modules/fee.py

Fee generation, payment recording, and status calculation.

get_fee_status() computes paid/pending/overdue live from
amount_due, amount_paid, and due_date -- exactly the reasoning laid
out when fees.csv was designed: storing status would let it go
stale the moment a due_date passes without anyone touching the row.
"""

import os
import sys

_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_ROOT_DIR = os.path.dirname(_THIS_DIR)
for _path in (_ROOT_DIR, _THIS_DIR):
    if _path not in sys.path:
        sys.path.append(_path)

from datetime import date

import config
import utilities


FEE_FIELDNAMES = [
    "fee_id", "student_id", "fee_type", "amount_due",
    "amount_paid", "due_date", "payment_date", "payment_mode",
]


def get_fee_status(fee_row):
    """
    Compute a fee record's current status live, rather than reading
    a stored value.

    Parameters:
        fee_row (dict): A row from fees.csv.

    Returns:
        str: "paid", "overdue", or "pending".
    """
    try:
        amount_due = float(fee_row.get("amount_due", 0))
        amount_paid = float(fee_row.get("amount_paid", 0) or 0)
    except ValueError:
        amount_due, amount_paid = 0, 0

    if amount_due > 0 and amount_paid >= amount_due:
        return "paid"

    due_date_str = fee_row.get("due_date", "")
    try:
        due_date = date.fromisoformat(due_date_str)
        if date.today() > due_date:
            return "overdue"
    except ValueError:
        pass

    return "pending"


def generate_semester_fee(student_id, due_date_str, fee_type="Tuition Fee"):
    """
    Create a new fee record for a student, using their enrolled
    course's fee_per_semester from courses.csv rather than asking
    for the amount manually.

    Parameters:
        student_id (str): e.g. "STU0001".
        due_date_str (str): YYYY-MM-DD.
        fee_type (str): Defaults to "Tuition Fee".

    Returns:
        dict | None: The new fee record, or None if the student or
                      their course's fee amount couldn't be found.
    """
    student_row = utilities.find_row(config.STUDENTS_CSV, "student_id", student_id)
    if student_row is None:
        print(config.COLOR_ERROR + f"No student found with ID {student_id}." + config.COLOR_RESET)
        return None

    course_row = utilities.find_row(config.COURSES_CSV, "course_name", student_row.get("course", ""))
    if course_row is None or not course_row.get("fee_per_semester"):
        print(config.COLOR_ERROR + f"Could not find a fee amount for course '{student_row.get('course')}'." + config.COLOR_RESET)
        return None

    amount_due = course_row["fee_per_semester"]
    new_fee_id = utilities.generate_next_id(config.FEES_CSV, "fee_id", "FEE", 5)

    fee_row = {
        "fee_id": new_fee_id,
        "student_id": student_id,
        "fee_type": fee_type,
        "amount_due": amount_due,
        "amount_paid": 0,
        "due_date": due_date_str,
        "payment_date": "",
        "payment_mode": "",
    }

    if utilities.append_csv_row(config.FEES_CSV, FEE_FIELDNAMES, fee_row):
        print(config.COLOR_SUCCESS + f"Fee generated for {student_id}: {fee_type}, due {due_date_str}." + config.COLOR_RESET)
        return fee_row

    print(config.COLOR_ERROR + f"Could not generate fee for {student_id}." + config.COLOR_RESET)
    return None


def record_payment(fee_id, amount, payment_mode):
    """
    Record a payment against an existing fee record. Supports
    partial payments -- amount_paid accumulates rather than being
    overwritten. Rejects a payment that would push amount_paid past
    amount_due.

    Parameters:
        fee_id (str): e.g. "FEE00001".
        amount (float): Amount being paid now.
        payment_mode (str): e.g. "Cash", "Online", "Cheque".

    Returns:
        bool: True if the payment was recorded, False otherwise.
    """
    if amount <= 0:
        print(config.COLOR_ERROR + "Payment amount must be greater than zero." + config.COLOR_RESET)
        return False

    fees = utilities.read_csv(config.FEES_CSV)
    for fee_row in fees:
        if fee_row.get("fee_id") == fee_id:
            try:
                amount_due = float(fee_row.get("amount_due", 0))
                amount_paid = float(fee_row.get("amount_paid", 0) or 0)
            except ValueError:
                print(config.COLOR_ERROR + "This fee record has invalid amount data." + config.COLOR_RESET)
                return False

            if amount_paid + amount > amount_due:
                print(config.COLOR_ERROR + f"That payment would exceed the amount due "
                      f"(remaining balance: {amount_due - amount_paid})." + config.COLOR_RESET)
                return False

            fee_row["amount_paid"] = amount_paid + amount
            fee_row["payment_date"] = date.today().isoformat()
            fee_row["payment_mode"] = payment_mode

            if utilities.write_csv(config.FEES_CSV, FEE_FIELDNAMES, fees):
                print(config.COLOR_SUCCESS + f"Payment of {amount} recorded for {fee_id}." + config.COLOR_RESET)
                return True
            return False

    print(config.COLOR_ERROR + f"No fee record found with ID {fee_id}." + config.COLOR_RESET)
    return False


def get_fees_by_student(student_id):
    """
    Return a student's fee records, each with a live-computed
    "status" key added.

    Parameters:
        student_id (str): e.g. "STU0001".

    Returns:
        list[dict]: Fee records with status included.
    """
    records = utilities.read_csv(config.FEES_CSV)
    matches = [record for record in records if record.get("student_id") == student_id]
    for record in matches:
        record["status"] = get_fee_status(record)
    return matches


def get_total_due(student_id):
    """
    Sum how much a student still owes across all their fee records.
    """
    total = 0.0
    for record in get_fees_by_student(student_id):
        try:
            # Convert to string and remove commas before turning into a float
            due_str = str(record.get("amount_due", 0)).replace(",", "")
            paid_str = str(record.get("amount_paid", 0) or 0).replace(",", "")
            
            total += float(due_str) - float(paid_str)
        except ValueError:
            continue
    return round(total, 2)


def get_overdue_fees():
    """
    Return every fee record across all students that's currently
    overdue.

    Returns:
        list[dict]: Overdue fee records, each with "status" included.
    """
    records = utilities.read_csv(config.FEES_CSV)
    overdue = []
    for record in records:
        status = get_fee_status(record)
        if status == "overdue":
            record["status"] = status
            overdue.append(record)
    return overdue


# =============================================================================
# SELF-TEST (runs only when this file is executed directly, not on import)
# =============================================================================
if __name__ == "__main__":
    import student

    students = student.get_all_students()
    if not students:
        print(config.COLOR_WARNING + "No students found. Run signup.py first." + config.COLOR_RESET)
    else:
        test_student = students[0]
        print(config.COLOR_INFO + f"Generating a semester fee for {test_student['full_name']}..." + config.COLOR_RESET)
        generate_semester_fee(test_student["student_id"], "2026-09-01")

        print(config.COLOR_INFO + f"\nFees for {test_student['full_name']}:" + config.COLOR_RESET)
        fee_records = get_fees_by_student(test_student["student_id"])
        headers = ["Fee ID", "Type", "Due", "Paid", "Status"]
        rows = [[f["fee_id"], f["fee_type"], f["amount_due"], f["amount_paid"], f["status"]] for f in fee_records]
        utilities.print_table(headers, rows)

        if fee_records:
            print(config.COLOR_INFO + "\nRecording a partial payment..." + config.COLOR_RESET)
            record_payment(fee_records[0]["fee_id"], 5000, "Online")

        total_due = get_total_due(test_student["student_id"])
        print(config.COLOR_INFO + f"\nTotal outstanding for {test_student['full_name']}: {total_due}" + config.COLOR_RESET)
