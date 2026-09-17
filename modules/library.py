"""
modules/library.py

Book catalog search and issue/return logic, built on library.csv's
row-per-copy design: one row per physical copy, so a title with
multiple copies just has multiple rows, each tracking its own
status independently.

Note carried over from when library.csv was designed: this is
current-state tracking, not a borrow history log. A returned copy's
row resets to available with the issue fields cleared -- so
return_book() reports whether a return was late *at the moment it
happens*, since that fact would otherwise be lost the instant the
fields are cleared.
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


LIBRARY_FIELDNAMES = ["copy_id", "isbn", "title", "author", "category", "status", "issued_to", "issue_date", "due_date"]


def add_book(isbn, title, author, category):
    """
    Add a new physical copy to the catalog, available by default.

    Parameters:
        isbn (str): The book's ISBN.
        title (str), author (str), category (str)

    Returns:
        str | None: The new copy_id, or None if it couldn't be saved.
    """
    new_copy_id = utilities.generate_next_id(config.LIBRARY_CSV, "copy_id", "LIB", 5)
    new_row = {
        "copy_id": new_copy_id,
        "isbn": isbn,
        "title": title,
        "author": author,
        "category": category,
        "status": "available",
        "issued_to": "",
        "issue_date": "",
        "due_date": "",
    }
    if utilities.append_csv_row(config.LIBRARY_CSV, LIBRARY_FIELDNAMES, new_row):
        print(config.COLOR_SUCCESS + f"Added: {title} ({new_copy_id})." + config.COLOR_RESET)
        return new_copy_id

    print(config.COLOR_ERROR + f"Could not add '{title}'." + config.COLOR_RESET)
    return None


def search_books(query):
    """
    Search the catalog by title, author, category, or ISBN
    (case-insensitive, partial match).

    Parameters:
        query (str): Text to search for.

    Returns:
        list[dict]: Matching copies.
    """
    query = query.strip().lower()
    if not query:
        return []

    fields = ("title", "author", "category", "isbn")
    records = utilities.read_csv(config.LIBRARY_CSV)
    matches = []
    for record in records:
        for field in fields:
            if query in str(record.get(field, "")).lower():
                matches.append(record)
                break
    return matches


def get_available_copies(title):
    """
    Count how many copies of a title are currently available.
    Computed live, not stored -- see library.csv's design notes.

    Parameters:
        title (str): Exact title to match (case-insensitive).

    Returns:
        int: Number of available copies.
    """
    records = utilities.read_csv(config.LIBRARY_CSV)
    return sum(
        1 for record in records
        if record.get("title", "").strip().lower() == title.strip().lower()
        and record.get("status") == "available"
    )


def issue_book(copy_id, student_id, due_date_str):
    """
    Issue an available copy to a student.

    Parameters:
        copy_id (str): e.g. "LIB00001".
        student_id (str): e.g. "STU0001".
        due_date_str (str): YYYY-MM-DD.

    Returns:
        bool: True if issued successfully, False otherwise.
    """
    records = utilities.read_csv(config.LIBRARY_CSV)

    for record in records:
        if record.get("copy_id") == copy_id:
            if record.get("status") != "available":
                print(config.COLOR_ERROR + f"'{record.get('title')}' ({copy_id}) is not available -- "
                      f"already issued to {record.get('issued_to')}." + config.COLOR_RESET)
                return False

            record["status"] = "issued"
            record["issued_to"] = student_id
            record["issue_date"] = date.today().isoformat()
            record["due_date"] = due_date_str

            if utilities.write_csv(config.LIBRARY_CSV, LIBRARY_FIELDNAMES, records):
                print(config.COLOR_SUCCESS + f"'{record['title']}' issued to {student_id}, due {due_date_str}." + config.COLOR_RESET)
                return True
            return False

    print(config.COLOR_ERROR + f"No book copy found with ID {copy_id}." + config.COLOR_RESET)
    return False


def return_book(copy_id):
    """
    Return a copy: clears the issue fields and sets status back to
    available. Reports whether the return is late before clearing
    due_date, since that fact can't be recovered afterward -- this
    file doesn't keep a borrow history (see library.csv's design notes).

    Parameters:
        copy_id (str): e.g. "LIB00001".

    Returns:
        bool: True if returned successfully, False otherwise.
    """
    records = utilities.read_csv(config.LIBRARY_CSV)

    for record in records:
        if record.get("copy_id") == copy_id:
            if record.get("status") != "issued":
                print(config.COLOR_ERROR + f"'{record.get('title')}' ({copy_id}) isn't currently issued." + config.COLOR_RESET)
                return False

            is_late = False
            try:
                due_date = date.fromisoformat(record.get("due_date", ""))
                is_late = date.today() > due_date
            except ValueError:
                pass

            title = record["title"]
            record["status"] = "available"
            record["issued_to"] = ""
            record["issue_date"] = ""
            record["due_date"] = ""

            if utilities.write_csv(config.LIBRARY_CSV, LIBRARY_FIELDNAMES, records):
                if is_late:
                    print(config.COLOR_WARNING + f"'{title}' returned late." + config.COLOR_RESET)
                else:
                    print(config.COLOR_SUCCESS + f"'{title}' returned on time." + config.COLOR_RESET)
                return True
            return False

    print(config.COLOR_ERROR + f"No book copy found with ID {copy_id}." + config.COLOR_RESET)
    return False


def get_books_issued_to(student_id):
    """
    List every copy currently checked out by a given student.

    Parameters:
        student_id (str): e.g. "STU0001".

    Returns:
        list[dict]: Matching copies.
    """
    records = utilities.read_csv(config.LIBRARY_CSV)
    return [
        record for record in records
        if record.get("status") == "issued" and record.get("issued_to") == student_id
    ]


def get_overdue_books():
    """
    List every currently-issued copy whose due_date has passed.

    Returns:
        list[dict]: Overdue copies.
    """
    records = utilities.read_csv(config.LIBRARY_CSV)
    overdue = []
    for record in records:
        if record.get("status") != "issued":
            continue
        try:
            due_date = date.fromisoformat(record.get("due_date", ""))
            if date.today() > due_date:
                overdue.append(record)
        except ValueError:
            continue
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

        print(config.COLOR_INFO + "Searching catalog for 'Code'..." + config.COLOR_RESET)
        results = search_books("Code")
        headers = ["Copy ID", "Title", "Author", "Status"]
        rows = [[r["copy_id"], r["title"], r["author"], r["status"]] for r in results]
        utilities.print_table(headers, rows)

        if results:
            target = results[0]
            print(config.COLOR_INFO + f"\nIssuing '{target['title']}' to {test_student['full_name']}..." + config.COLOR_RESET)
            issue_book(target["copy_id"], test_student["student_id"], "2026-08-25")

            print(config.COLOR_INFO + f"\nBooks currently with {test_student['full_name']}:" + config.COLOR_RESET)
            issued = get_books_issued_to(test_student["student_id"])
            issued_rows = [[r["copy_id"], r["title"], r["due_date"]] for r in issued]
            utilities.print_table(["Copy ID", "Title", "Due"], issued_rows)

            print(config.COLOR_INFO + "\nReturning it..." + config.COLOR_RESET)
            return_book(target["copy_id"])
